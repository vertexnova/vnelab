/* ---------------------------------------------------------------------
 * Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
 * Licensed under the Apache License, Version 2.0 (the "License")
 *
 * Author:    Ajeet Singh Yadav
 * Created:   December 2026
 *
 * Autodoc:   yes
 * ----------------------------------------------------------------------
 */

// 06_estop_lcd: a latched stop on an interrupt, shown on a 16x2 LCD and on the status lamp. No motor moves.
//
//   t_ms:12340,state:0,estop:0,reset:0,stops:0,lcd_us:31200,lcd_addr:39
//
// t_ms      the board's millis()
// state     0 ARMED, 1 STOP (latched)
// estop     1 while the estop contact is open (active), 0 while it is closed
// reset     1 while the reset button is held (debounced)
// stops     how many times the stop latched since power-up
// lcd_us    microseconds the last LCD redraw took (an I2C write is slow)
// lcd_addr  the I2C address that answered, in decimal (39 is 0x27, 63 is 0x3F), or 0 for no display
// One line per 20 ms tick, so a recording shows every input the state machine saw.
//
// Circuit (all new connections, on top of the 00 lamp on A2):
//   LCD backpack  GND -> GND rail, VCC -> 5V rail, SDA -> A4, SCL -> A5
//   estop switch  COM -> GND rail, NC -> D2. Closed (armed) holds D2 LOW. Open, or a broken wire, lets the internal
//                 pull-up lift it HIGH: that is the stop. A normally-open button works too: set
//                 kEstopNormallyClosed to false and wire it D2 -> button -> GND.
//   reset button  A3 -> button -> GND (diagonal legs)
//
// The stop never waits for the display. The interrupt latches the stop and drives the motor pins low; the LCD is
// drawn later, from loop(), and only when the screen changes. Pull the SDA wire: the stop still works.
//
// The latch, the interrupt and the reset hold are vne::lab::Estop (libraries/vnelab/src/arduino/estop.h), which was
// lifted out of this sketch. Any new estop edge, however short, starts the reset hold again.

#include <LiquidCrystal_I2C.h>
#include <vnelab.h>
#include <Wire.h>

namespace pins = vne::lab::pins;  // The track pin map in ../README.md.

// true: a normally-closed contact, closed to GND while armed. A broken wire reads as a stop. false: a normally-open
// button to GND, which reads "armed" if its wire falls out.
constexpr bool kEstopNormallyClosed = true;

constexpr unsigned long kRateHz = 50;  // Loop rate: the lamp, the buttons and the telemetry run on it.
constexpr unsigned long kDebounceMs = 20;
// Clearing a stop takes a deliberate hold, with the estop closed, so a bump of the button cannot re-arm the robot.
constexpr unsigned long kResetHoldMs = 1000;
static_assert(kResetHoldMs >= 100, "kResetHoldMs must be at least 100 ms so a tap cannot clear a stop");

constexpr uint8_t kLcdAddressA = 0x27;  // PCF8574 backpacks.
constexpr uint8_t kLcdAddressB = 0x3F;  // PCF8574A backpacks.
constexpr uint8_t kLcdColumns = 16;
constexpr uint8_t kLcdRows = 2;
constexpr unsigned long kWireTimeoutUs = 3000;

// What the screen shows: the state plus, in STOP, whether the estop is still open.
enum class Screen : uint8_t { eNone = 0, eArmed = 1, eStopOpen = 2, eStopClosed = 3 };

// Two display objects, one per possible address, because the address is fixed when the object is made. The one
// that answers is used. If neither answers the sketch runs with no display.
LiquidCrystal_I2C g_lcd_a(kLcdAddressA, kLcdColumns, kLcdRows);
LiquidCrystal_I2C g_lcd_b(kLcdAddressB, kLcdColumns, kLcdRows);
LiquidCrystal_I2C* g_lcd = nullptr;
uint8_t g_lcd_address = 0;

// The interrupt calls pins::motorPinsLow() first, then latches. Nothing wired to the motor pins yet, but a driver
// plugged in early must not spin. Nothing in it touches I2C or Serial: an interrupt does the minimum.
vne::lab::Estop g_estop(pins::kEstop, kEstopNormallyClosed, kResetHoldMs, pins::motorPinsLow);
vne::lab::Button g_reset(pins::kReset, kDebounceMs);
vne::lab::StatusLamp g_lamp(pins::kLamp);
vne::lab::RateLoop g_rate(kRateHz);

// A wire either answers its address or it does not. endTransmission() returns 0 when something ACKed.
bool answers(uint8_t address) {
    Wire.beginTransmission(address);
    return Wire.endTransmission() == 0;
}

void drawScreen(Screen screen) {
    if (g_lcd == nullptr) {
        return;
    }
    // Both lines are padded to 16 characters, so no clear() is needed (clear() alone costs about 2 ms).
    g_lcd->setCursor(0, 0);
    g_lcd->print(screen == Screen::eArmed ? F("ARMED           ") : F("STOP            "));
    g_lcd->setCursor(0, 1);
    if (screen == Screen::eArmed) {
        g_lcd->print(F("ESTOP OK        "));
    } else if (screen == Screen::eStopOpen) {
        g_lcd->print(F("RELEASE ESTOP   "));
    } else {
        g_lcd->print(F("HOLD RESET 1s   "));
    }
}

// Runs once after power-on or reset.
void setup() {
    // Outputs first, in a safe state, then the inputs.
    pins::motorPinsBegin();
    g_lamp.begin();
    g_reset.begin();
    // The pull-up on D2 and the interrupt. An estop already open at power-up gives no edge, so begin() looks at the
    // level too.
    g_estop.begin();

    Serial.begin(115200);

    Wire.begin();
    // A stuck I2C bus must not freeze the loop for ever. Needs the arduino:avr core 1.8.3 or newer.
    Wire.setWireTimeout(kWireTimeoutUs, true);
    if (answers(kLcdAddressA)) {
        g_lcd = &g_lcd_a;
        g_lcd_address = kLcdAddressA;
    } else if (answers(kLcdAddressB)) {
        g_lcd = &g_lcd_b;
        g_lcd_address = kLcdAddressB;
    }
    if (g_lcd != nullptr) {
        g_lcd->init();
        g_lcd->backlight();
    }

    g_rate.begin(micros());
}

// Runs forever after setup(). The stop does not depend on anything below: the interrupt has already latched it.
void loop() {
    static Screen s_shown = Screen::eNone;
    static unsigned long s_lcd_us = 0;

    if (!g_rate.tryTick(micros())) {
        return;
    }
    const unsigned long now_ms = millis();
    g_reset.update(now_ms);

    // A backstop latch if the interrupt missed an activation, then the clear: the estop closed and reset held
    // kResetHoldMs. The hold counts only while both are true, so a reset held before the estop was released does not
    // count.
    g_estop.update(now_ms, g_reset.isPressed());

    // The state, the estop level and the trip count come from one look, so a trip that lands between two separate
    // reads cannot make a line disagree with itself.
    const vne::lab::Estop::Snapshot stop = g_estop.snapshot();

    g_lamp.setPattern(stop.is_latched ? vne::lab::StatusLamp::Pattern::eStop
                                      : vne::lab::StatusLamp::Pattern::eHeartbeat);
    g_lamp.update(now_ms);

    // Redraw only when the screen changes.
    Screen wanted = Screen::eArmed;
    if (stop.is_latched) {
        wanted = stop.is_active ? Screen::eStopOpen : Screen::eStopClosed;
    }
    if (wanted != s_shown) {
        const unsigned long started_us = micros();
        drawScreen(wanted);
        s_lcd_us = micros() - started_us;
        s_shown = wanted;
    }

    vne::lab::TelemetryLine line(Serial);
    line.add(F("t_ms"), static_cast<long>(now_ms)).add(F("state"), stop.is_latched ? 1L : 0L);
    line.add(F("estop"), stop.is_active ? 1L : 0L).add(F("reset"), g_reset.isPressed() ? 1L : 0L);
    line.add(F("stops"), static_cast<long>(stop.stops)).add(F("lcd_us"), static_cast<long>(s_lcd_us));
    line.add(F("lcd_addr"), static_cast<long>(g_lcd_address));
    line.end();
}
