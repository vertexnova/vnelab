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

// line_sensors: the LineSensors module in its smallest form. The three sensors of the ELEGOO line module are printed
// ten times a second:
//
//   t_ms:4200,l:0,m:1,r:0
//
// t_ms the board's millis()
// l, m, r 1 when that sensor sees the line (the module's output is LOW and its red LED is on), else 0
//
// Use it to set up the module: hold the car over black tape and floor, and turn each sensor's trimmer until l, m and r
// read 1 over the tape and 0 over the floor. The module sits under the front of the car and works best 1 to 2 cm above
// the floor.
//
// The motors stay off. Open the Serial Monitor at 115200 baud, or run `vnelab-log <port>`.

#include <vnelab.h>

namespace car_pins = vne::lab::car_pins;

constexpr unsigned long kRateHz = 10;

vne::lab::LineSensors g_line(car_pins::kLineLeft, car_pins::kLineMiddle, car_pins::kLineRight, false);
vne::lab::RateLoop g_rate(kRateHz);

void setup() {
    // The bridge pins first, low: this sketch does not mean to move a motor.
    car_pins::motorPinsBegin();
    g_line.begin();
    Serial.begin(115200);
    g_rate.begin(micros());
}

void loop() {
    if (!g_rate.tryTick(micros())) {
        return;
    }
    const vne::lab::LineBits bits = g_line.read();
    vne::lab::TelemetryLine line(Serial);
    line.add(F("t_ms"), static_cast<long>(millis())).add(F("l"), static_cast<long>(bits.left ? 1 : 0));
    line.add(F("m"), static_cast<long>(bits.middle ? 1 : 0)).add(F("r"), static_cast<long>(bits.right ? 1 : 0));
    line.end();
}
