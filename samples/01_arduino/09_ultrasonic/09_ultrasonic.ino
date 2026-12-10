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

// 09_ultrasonic: an HC-SR04 range sensor read 16 times a second, a median filter over the last 5 readings, and two
// LEDs that say near (red) or clear (green), with a band between them so the LEDs never flicker at an edge.
//
//   t_ms:12340,us:2917,md:2915,mm:499,rd:0,gn:1
//
// t_ms the board's millis(): the clock vnelab-plot and vnelab-diagnose time the run by
// us   the raw echo in microseconds: the round trip of one ping. 0 means no echo came back before the timeout
// md   the median of the valid readings among the last 5, in microseconds. 0 while fewer than 3 of the 5 are valid
// mm   md as millimetres, with sound at 343 m/s (dry air at about 20 C): md * 343 / 2000
// rd   level of the red LED (A1) as read back from the pin: near, or no reading
// gn   level of the green LED (A0): clear
//
// Circuit (Uno unplugged while wiring):
//   HC-SR04   VCC -> 5V, GND -> GND, Trig <- D12, Echo -> D13 (the Uno's L LED flickers with each echo)
//   LEDs      A0 -> 1k -> green LED -> GND, A1 -> 1k -> red LED -> GND. Nothing else on the breadboard
//   motors    nothing moves here, but every motor pin of the track map is driven low (the track rule)
//
// The LED rule: red below kNearMm, green above kFarMm, and between them the LED keeps what it showed. No reading
// lights red: the sensor cannot tell open space from a soft target or a loose wire, so the answer is "stop".
//
// pulseIn() waits for the echo, so the loop stops for up to kEchoTimeoutUs on each tick. With nothing to move that
// is harmless. With motors and an estop it is not: vne::lab::RangeSensor uses pulseIn() too for now, and has to time
// the echo with an interrupt before a motor shares the loop with it.
//
// The ping and the median filter are vne::lab::RangeSensor (libraries/vnelab/src/arduino/range_sensor.h, through
// core/median_window.h); millimetres come from vne::lab::echoUsToMm (core/time_of_flight.h).

#include <vnelab.h>

namespace pins = vne::lab::pins;  // The track pin map in ../README.md.

// The map gives A0 to the pot and A1 to the analog probe. Neither is wired in 09, so they drive the LEDs here.
// The LEDs can stay for 11, where the same band stops the car.
constexpr uint8_t kGreenPin = pins::kPot;
constexpr uint8_t kRedPin = pins::kProbe;

// 16 Hz is 62500 us, a whole number. The HC-SR04 needs about 60 ms between pings: a late echo of the last ping would
// otherwise come back during this one and read as a close target.
constexpr unsigned long kRateHz = 16;
constexpr unsigned long kEchoTimeoutUs = 30000;  // About 5 m of round trip. The module is rated to about 4 m.
static_assert(kEchoTimeoutUs < 1000000UL / kRateHz, "the wait for an echo must fit inside one tick");

// The LED band, in millimetres.
constexpr long kNearMm = 200;
constexpr long kFarMm = 300;
static_assert(kNearMm > 0 && kNearMm <= kFarMm, "the band needs near <= far");

vne::lab::RateLoop g_rate(kRateHz);
vne::lab::RangeSensor g_sensor(pins::kTrigger, pins::kEcho, kEchoTimeoutUs);
bool g_is_near = true;  // The LED state: red until a reading says the way is clear.

// Runs once after power-on or reset.
void setup() {
    // Outputs first, in a safe state, then the inputs.
    pins::motorPinsBegin();  // Nothing moves here, but every motor pin of the track map is driven low.
    pinMode(kRedPin, OUTPUT);
    digitalWrite(kRedPin, HIGH);  // No reading yet: red.
    pinMode(kGreenPin, OUTPUT);
    digitalWrite(kGreenPin, LOW);
    g_sensor.begin();  // Trig an output held low, Echo an input.
    Serial.begin(115200);
    g_rate.begin(micros());
}

// Runs forever after setup(): one ping, the filter, the LEDs and one telemetry line per tick.
void loop() {
    if (!g_rate.tryTick(micros())) {
        return;
    }
    const unsigned long now_ms = millis();

    // One ping: a 10 us pulse on Trig starts a burst of 40 kHz sound, and Echo stays high for the round trip. 0 is no
    // echo. The median takes the valid readings among the last 5, or 0 while fewer than 3 are valid.
    const unsigned int raw_us = g_sensor.ping();
    const unsigned int median_us = g_sensor.medianUs();
    const long mm = vne::lab::echoUsToMm(median_us);

    if (median_us == 0 || mm < kNearMm) {
        g_is_near = true;
    } else if (mm > kFarMm) {
        g_is_near = false;
    }  // Between kNearMm and kFarMm: keep what the LEDs show.
    digitalWrite(kRedPin, g_is_near ? HIGH : LOW);
    digitalWrite(kGreenPin, g_is_near ? LOW : HIGH);

    vne::lab::TelemetryLine line(Serial);
    line.add(F("t_ms"), static_cast<long>(now_ms)).add(F("us"), static_cast<long>(raw_us));
    line.add(F("md"), static_cast<long>(median_us)).add(F("mm"), mm);
    line.add(F("rd"), digitalRead(kRedPin) == HIGH ? 1L : 0L);
    line.add(F("gn"), digitalRead(kGreenPin) == HIGH ? 1L : 0L);
    line.end();
}
