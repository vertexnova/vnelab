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

// 03_analog_pot: read a potentiometer on A0 and print what it means, 50 times a second.
//
//   raw:512,avg:511.6,volts:2.50,deg:135.0,shown:135.0
//
// raw    one ADC sample, 0 to 1023 counts
// avg    the mean of 8 samples taken back to back: the same knob, less noise
// volts  avg as a voltage, assuming the ADC reference is a 5 V supply
// deg    avg as a knob angle, from a two-point calibration
// shown  deg held still until it moves by kHysteresisDeg
//
// Circuit: the 00 lamp (A2) and the 01 button (D4) can stay wired. The pot's two outer legs go to the 5V and
// GND rails and its middle leg (the wiper) goes to A0. Never put 5V or GND on the wiper: at the end of
// the travel that joins 5V to GND. The 02 probe wire on A1 can come out.

#include <vnelab.h>

namespace pins = vne::lab::pins;  // The track pin map in ../README.md.

constexpr unsigned long kPeriodMs = 20;  // 50 lines a second.
constexpr int kSamplesPerReading = 8;
constexpr float kAdcRefV = 5.0f;  // volts assumes this. 02_serial_plot's vcc_v shows how far off it is.

// Two-point calibration: the counts read at each end of the knob's travel, and the angle between them.
// 0 and 1023 are the ideal ends. A real pot rarely reaches them: turn it to each end, read avg, and put
// the numbers here. If the pot runs the other way round, swap the two counts and deg still rises.
constexpr float kCountsAtZeroDeg = 0.0f;
constexpr float kCountsAtFullDeg = 1023.0f;
constexpr float kFullDeg = 270.0f;  // A typical single-turn pot. Measure yours against a protractor.

constexpr float kHysteresisDeg = 2.0f;

// Runs once after power-on or reset.
void setup() {
    // Outputs first, in a safe state, then the inputs.
    pinMode(pins::kLamp, OUTPUT);
    digitalWrite(pins::kLamp, LOW);
    pinMode(pins::kButton, INPUT_PULLUP);  // Unused here. Pulled up so a button left wired does not float.
    pinMode(pins::kPot, INPUT);            // No pull-up: the pot drives the pin.

    Serial.begin(115200);
}

// Runs forever after setup(). Printing is scheduled from the clock, not from delay().
void loop() {
    static unsigned long s_last_print_ms = 0;
    static bool s_has_shown = false;
    static float s_shown_deg = 0.0f;

    const unsigned long now_ms = millis();
    // Unsigned subtraction stays correct when millis() wraps. Adding the period, not now_ms, keeps the
    // average rate exact even when one pass is late.
    if (now_ms - s_last_print_ms < kPeriodMs) {
        return;
    }
    s_last_print_ms += kPeriodMs;

    // Each analogRead takes about 0.1 ms, so 8 of them cost under 1 ms of the 20 ms period.
    const int raw = analogRead(pins::kPot);
    unsigned long sum = static_cast<unsigned long>(raw);
    for (int i = 1; i < kSamplesPerReading; ++i) {
        sum += static_cast<unsigned long>(analogRead(pins::kPot));
    }
    const float avg = static_cast<float>(sum) / static_cast<float>(kSamplesPerReading);
    const float volts = avg * kAdcRefV / 1023.0f;
    const float deg = (avg - kCountsAtZeroDeg) / (kCountsAtFullDeg - kCountsAtZeroDeg) * kFullDeg;

    float moved_deg = deg - s_shown_deg;
    if (moved_deg < 0.0f) {
        moved_deg = -moved_deg;
    }
    if (!s_has_shown || moved_deg >= kHysteresisDeg) {
        s_shown_deg = deg;
        s_has_shown = true;
    }

    vne::lab::TelemetryLine line(Serial);
    line.add(F("raw"), static_cast<long>(raw)).add(F("avg"), avg, 1).add(F("volts"), volts, 2);
    line.add(F("deg"), deg, 1).add(F("shown"), s_shown_deg, 1);
    line.end();
}
