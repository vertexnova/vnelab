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

// pin_map: the track pin map in its smallest form. Every H-bridge pin is driven low in setup(), and once a second the
// sketch reads them back and prints how many are low.
//
//   motor_pins:6,low:6
//
// No wiring needed. This is the first thing every vnelab sketch does: a floating bridge input can spin a motor.

#include <vnelab.h>

namespace pins = vne::lab::pins;

constexpr unsigned long kPeriodMs = 1000;

void setup() {
    pins::motorPinsBegin();
    Serial.begin(115200);
}

void loop() {
    static unsigned long last_ms = 0;

    const unsigned long now_ms = millis();
    if (now_ms - last_ms < kPeriodMs) {
        return;
    }
    last_ms += kPeriodMs;

    long low = 0;
    for (uint8_t i = 0; i < pins::kMotorPinCount; ++i) {
        if (digitalRead(pins::kMotorPins[i]) == LOW) {
            ++low;
        }
    }
    vne::lab::TelemetryLine line(Serial);
    line.add(F("motor_pins"), static_cast<long>(pins::kMotorPinCount)).add(F("low"), low);
    line.end();
}
