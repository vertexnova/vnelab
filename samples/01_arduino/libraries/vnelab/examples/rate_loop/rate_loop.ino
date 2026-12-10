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

// rate_loop: the RateLoop module in its smallest form. A 20 Hz loop prints `gap_us:N,late_us:N` for every tick,
// from the board's own micros() clock.
//
// No wiring. Run `vnelab-log <port>` on the host, or open the Serial Plotter at 115200 baud.

#include <vnelab.h>

constexpr unsigned long kRateHz = 20;

vne::lab::RateLoop g_rate(kRateHz);

void setup() {
    Serial.begin(115200);
    g_rate.begin(micros());
}

void loop() {
    if (!g_rate.tryTick(micros())) {
        return;
    }
    vne::lab::TelemetryLine line(Serial);
    line.add(F("gap_us"), static_cast<long>(g_rate.gapUs())).add(F("late_us"), static_cast<long>(g_rate.lateUs()));
    line.end();
}
