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

// supply_monitor: the SupplyMonitor module in its smallest form. A1 is sampled as fast as the ADC allows between
// 50 Hz ticks; each tick prints the lowest and the mean count of its window.
//
//   lo:1019,av:1021
//
// Circuit: a jumper from A1 to the 5V rail (about 1023 counts), or to 3V3 (about 675). Touch it to GND and back to
// watch `lo` catch the dip that `av` smooths over.

#include <vnelab.h>

constexpr unsigned long kRateHz = 50;

vne::lab::SupplyMonitor g_supply(vne::lab::pins::kProbe);
vne::lab::RateLoop g_rate(kRateHz);

void setup() {
    vne::lab::pins::motorPinsBegin();
    Serial.begin(115200);
    g_rate.begin(micros());
}

void loop() {
    if (!g_rate.tryTick(micros())) {
        g_supply.sample();  // Between ticks: as many samples as the ADC allows.
        return;
    }
    const vne::lab::MinMeanWindow::Window window = g_supply.take();
    vne::lab::TelemetryLine line(Serial);
    line.add(F("lo"), static_cast<long>(window.low)).add(F("av"), static_cast<long>(window.mean));
    line.end();
}
