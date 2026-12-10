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

// status_lamp: the StatusLamp module in its smallest form. The lamp on A2 blinks at 1 Hz (heartbeat) for 5 s, then
// at 5 Hz (stop) for 5 s, and repeats.
//
// Circuit: the 00_blink lamp. A2 -> LED long leg -> LED short leg -> 1k -> GND.

#include <vnelab.h>

constexpr unsigned long kPatternMs = 5000;

vne::lab::StatusLamp g_lamp(vne::lab::pins::kLamp);

void setup() {
    g_lamp.begin();
}

void loop() {
    // The pattern follows the clock, and update() is called every pass: nothing here ever waits.
    const unsigned long now_ms = millis();
    const bool is_stop = (now_ms / kPatternMs) % 2 == 1;
    g_lamp.setPattern(is_stop ? vne::lab::StatusLamp::Pattern::eStop : vne::lab::StatusLamp::Pattern::eHeartbeat);
    g_lamp.update(now_ms);
}
