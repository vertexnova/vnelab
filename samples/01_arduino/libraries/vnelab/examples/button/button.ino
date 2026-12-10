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

// button: the Button module in its smallest form. A press on D4 prints one telemetry line, and so does the release,
// with how long it was held. Holding the button does not repeat.
//
//   button:1,held_ms:0      pressed
//   button:0,held_ms:812    released after 812 ms
//
// Circuit: a button from D4 to GND. No resistor: the pull-up is inside the chip.

#include <vnelab.h>

constexpr uint8_t kButtonPin = vne::lab::pins::kButton;
constexpr unsigned long kDebounceMs = 20;

vne::lab::Button g_button(kButtonPin, kDebounceMs);

void setup() {
    Serial.begin(115200);
    g_button.begin();
}

void loop() {
    static unsigned long pressed_at_ms = 0;

    const unsigned long now_ms = millis();
    g_button.update(now_ms);
    if (g_button.hasPressEdge()) {
        pressed_at_ms = now_ms;
        vne::lab::TelemetryLine line(Serial);
        line.add(F("button"), 1L).add(F("held_ms"), 0L);
        line.end();
    }
    if (g_button.hasReleaseEdge()) {
        vne::lab::TelemetryLine line(Serial);
        line.add(F("button"), 0L).add(F("held_ms"), static_cast<long>(now_ms - pressed_at_ms));
        line.end();
    }
}
