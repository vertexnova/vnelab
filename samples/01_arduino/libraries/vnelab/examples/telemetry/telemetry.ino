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

// telemetry: the TelemetryLine module in its smallest form. Prints `count:N,half:X` 5 times a second.
//
// No wiring. Open the Arduino Serial Plotter at 115200 baud, or run `vnelab-log <port>` on the host.

#include <vnelab.h>

constexpr unsigned long kPeriodMs = 200;

void setup() {
    Serial.begin(115200);
}

void loop() {
    static unsigned long last_ms = 0;
    static long count = 0;

    const unsigned long now_ms = millis();
    if (now_ms - last_ms < kPeriodMs) {
        return;
    }
    last_ms += kPeriodMs;

    vne::lab::TelemetryLine line(Serial);
    line.add(F("count"), count).add(F("half"), static_cast<float>(count) / 2.0f, 1);
    line.end();
    ++count;
}
