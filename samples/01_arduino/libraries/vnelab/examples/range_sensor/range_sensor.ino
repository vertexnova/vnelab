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

// range_sensor: the RangeSensor module in its smallest form. 16 pings a second; each prints the raw echo, the median
// of the last 5, and that median in millimetres.
//
//   us:2917,md:2915,mm:499
//
// Circuit: HC-SR04 VCC -> 5V, GND -> GND, Trig <- D12, Echo -> D13.

#include <vnelab.h>

constexpr unsigned long kRateHz = 16;  // The HC-SR04 needs about 60 ms between pings.
constexpr unsigned long kEchoTimeoutUs = 30000;

vne::lab::RangeSensor g_range(vne::lab::pins::kTrigger, vne::lab::pins::kEcho, kEchoTimeoutUs);
vne::lab::RateLoop g_rate(kRateHz);

void setup() {
    vne::lab::pins::motorPinsBegin();
    g_range.begin();
    Serial.begin(115200);
    g_rate.begin(micros());
}

void loop() {
    if (!g_rate.tryTick(micros())) {
        return;
    }
    const unsigned int raw_us = g_range.ping();
    const unsigned int median_us = g_range.medianUs();
    vne::lab::TelemetryLine line(Serial);
    line.add(F("us"), static_cast<long>(raw_us)).add(F("md"), static_cast<long>(median_us));
    line.add(F("mm"), vne::lab::echoUsToMm(median_us));
    line.end();
}
