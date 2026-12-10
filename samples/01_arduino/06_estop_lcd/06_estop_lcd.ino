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

#include <LiquidCrystal_I2C.h>
#include <vnelab.h>
#include <Wire.h>

// Pins come from the track pin map in ../README.md.
constexpr int kEstopPin = 2;  // Interrupt 0.
constexpr int kResetPin = A3;
constexpr int kLampPin = A2;
// Motor pins from the pin map (task 08). Nothing is wired to them yet, but a driver plugged in early must not spin.
constexpr int kMotorPins[] = {5, 6, 7, 8, 10, 11};
constexpr int kMotorPinCount = sizeof(kMotorPins) / sizeof(kMotorPins[0]);

// true: a normally-closed contact, closed to GND while armed. A broken wire reads as a stop. false: a normally-open
// button to GND, which reads "armed" if its wire falls out.
constexpr bool kEstopNormallyClosed = true;
constexpr int kEstopActiveLevel = kEstopNormallyClosed ? HIGH : LOW;
constexpr int kEstopInterruptMode = kEstopNormallyClosed ? RISING : FALLING;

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

enum State : uint8_t { kArmed = 0, kStop = 1 };
// What the screen shows: the state plus, in STOP, whether the estop is still open.
enum Screen : uint8_t { kScreenNone, kScreenArmed, kScreenStopOpen, kScreenStopClosed };

// Two display objects, one per possible address, because the address is fixed when the object is made. The one
// that answers is used. If neither answers the sketch runs with no display.
LiquidCrystal_I2C gLcdA(kLcdAddressA, kLcdColumns, kLcdRows);
LiquidCrystal_I2C gLcdB(kLcdAddressB, kLcdColumns, kLcdRows);
LiquidCrystal_I2C* gLcd = nullptr;
uint8_t gLcdAddress = 0;

vne::lab::RateLoop gRate(kRateHz);
vne::lab::StatusLamp gLamp(kLampPin);
vne::lab::Button gReset(kResetPin, kDebounceMs);

// Shared with the interrupt. A long is read in four steps on an 8-bit chip, so loop() copies them with interrupts
// off.
volatile bool gLatched = false;
volatile unsigned long gStops = 0;

void driveMotorPinsLow() {
    for (int i = 0; i < kMotorPinCount; ++i) {
        digitalWrite(kMotorPins[i], LOW);
    }
}

// Latch the stop. It is the interrupt handler, and loop() calls it as a backstop with interrupts off. The outputs go
// low first, then the flag, and nothing here touches I2C or Serial: an interrupt does the minimum.
void latchStop() {
    driveMotorPinsLow();
    if (!gLatched) {
        ++gStops;  // Counts latches, not contact bounces: the bounce re-enters with the latch already set.
        gLatched = true;
    }
}

bool estopActive() {
    return digitalRead(kEstopPin) == kEstopActiveLevel;
}

// A wire either answers its address or it does not. endTransmission() returns 0 when something ACKed.
bool answers(uint8_t address) {
    Wire.beginTransmission(address);
    return Wire.endTransmission() == 0;
}

void drawScreen(Screen screen) {
    if (gLcd == nullptr) {
        return;
    }
    // Both lines are padded to 16 characters, so no clear() is needed (clear() alone costs about 2 ms).
    gLcd->setCursor(0, 0);
    gLcd->print(screen == kScreenArmed ? F("ARMED           ") : F("STOP            "));
    gLcd->setCursor(0, 1);
    if (screen == kScreenArmed) {
        gLcd->print(F("ESTOP OK        "));
    } else if (screen == kScreenStopOpen) {
        gLcd->print(F("RELEASE ESTOP   "));
    } else {
        gLcd->print(F("HOLD RESET 1s   "));
    }
}

// Runs once after power-on or reset.
void setup() {
    // Outputs first, in a safe state, then the inputs.
    for (int i = 0; i < kMotorPinCount; ++i) {
        pinMode(kMotorPins[i], OUTPUT);
    }
    driveMotorPinsLow();
    gLamp.begin();

    // The pull-up ties the estop pin to 5 V inside the chip. The pin is never an OUTPUT.
    pinMode(kEstopPin, INPUT_PULLUP);
    gReset.begin();
    attachInterrupt(digitalPinToInterrupt(kEstopPin), latchStop, kEstopInterruptMode);
    // An estop that is already open at power-up gives no edge, so look at the level too.
    if (estopActive()) {
        noInterrupts();
        latchStop();
        interrupts();
    }

    Serial.begin(115200);

    Wire.begin();
    // A stuck I2C bus must not freeze the loop for ever. Needs the arduino:avr core 1.8.3 or newer.
    Wire.setWireTimeout(kWireTimeoutUs, true);
    if (answers(kLcdAddressA)) {
        gLcd = &gLcdA;
        gLcdAddress = kLcdAddressA;
    } else if (answers(kLcdAddressB)) {
        gLcd = &gLcdB;
        gLcdAddress = kLcdAddressB;
    }
    if (gLcd != nullptr) {
        gLcd->init();
        gLcd->backlight();
    }

    gRate.begin(micros());
}

// Runs forever after setup(). The stop does not depend on anything below: the interrupt has already latched it.
void loop() {
    static Screen shown = kScreenNone;
    static unsigned long lcd_us = 0;
    static bool holding = false;
    static unsigned long hold_start_ms = 0;

    if (!gRate.tryTick(micros())) {
        return;
    }
    const unsigned long now_ms = millis();
    gReset.update(now_ms);

    // One consistent look at the inputs and the latch. The interrupt cannot run in the middle of it.
    noInterrupts();
    bool estop_active = estopActive();
    bool latched = gLatched;
    interrupts();

    if (estop_active && !latched) {
        // Backstop: the interrupt missed it, or the contact opened while interrupts were off.
        noInterrupts();
        latchStop();
        interrupts();
        latched = true;
    }

    // Clearing: estop closed, then reset held kResetHoldMs. The hold counts only while both are true, so a reset
    // held down before the estop was released does not count.
    const bool want_clear = latched && !estop_active && gReset.isPressed();
    if (want_clear) {
        if (!holding) {
            holding = true;
            hold_start_ms = now_ms;
        }
        if (now_ms - hold_start_ms >= kResetHoldMs) {
            noInterrupts();
            // The estop may have been pressed again since the check above. Look once more with interrupts off:
            // a press now gives no new edge if the pin is already at its active level.
            if (estopActive()) {
                estop_active = true;  // Report what the guard saw, so the log and the screen agree with the refusal.
            } else {
                gLatched = false;
            }
            interrupts();
            holding = false;
        }
    } else {
        holding = false;
    }

    // The state and the trip count the telemetry reports come from one look, so a trip that lands between two
    // separate reads cannot make a line disagree with itself.
    noInterrupts();
    latched = gLatched;
    const unsigned long stops = gStops;
    interrupts();

    gLamp.setPattern(latched ? vne::lab::StatusLamp::Pattern::eStop : vne::lab::StatusLamp::Pattern::eHeartbeat);
    gLamp.update(now_ms);

    // Redraw only when the screen changes.
    Screen wanted = kScreenArmed;
    if (latched) {
        wanted = estop_active ? kScreenStopOpen : kScreenStopClosed;
    }
    if (wanted != shown) {
        const unsigned long started_us = micros();
        drawScreen(wanted);
        lcd_us = micros() - started_us;
        shown = wanted;
    }

    vne::lab::TelemetryLine line(Serial);
    line.add(F("t_ms"), static_cast<long>(now_ms)).add(F("state"), latched ? 1L : 0L);
    line.add(F("estop"), estop_active ? 1L : 0L).add(F("reset"), gReset.isPressed() ? 1L : 0L);
    line.add(F("stops"), static_cast<long>(stops)).add(F("lcd_us"), static_cast<long>(lcd_us));
    line.add(F("lcd_addr"), static_cast<long>(gLcdAddress));
    line.end();
}
