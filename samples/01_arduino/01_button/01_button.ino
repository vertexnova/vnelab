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

// 01_button: one button, two lamps. The breadboard lamp toggles once per press (debounced). The onboard
// LED toggles on every raw press edge (no debounce), so contact bounce shows up as a disagreement.
//
// Circuit: the 00_blink lamp (A2 -> LED long leg -> LED short leg -> 1k -> GND), plus a button from
// D4 to GND. No resistor: INPUT_PULLUP ties D4 to 5 V inside the chip, so idle reads HIGH and a press
// reads LOW. D4 is never set to OUTPUT: a pressed button would then short a driven pin to GND.
//
// vne::lab::Button does the debounce: a level counts only after it holds for kDebounceMs
// (libraries/vnelab/src/core/debouncer.h). The raw edge is three lines below, so the two can be compared.

#include <vnelab.h>

namespace pins = vne::lab::pins;  // The track pin map in ../README.md.

// A level must hold this long before it counts. Tactile buttons bounce for about 1 to 5 ms.
// Set it to 0 to switch debouncing off and watch the breadboard lamp start to misbehave.
constexpr unsigned long kDebounceMs = 20;

vne::lab::Button g_button(pins::kButton, kDebounceMs);
bool g_was_raw_pressed = false;  // The raw level on the last pass, for the raw edge.
bool g_is_lamp_on = false;
bool g_is_builtin_on = false;

// Runs once after power-on or reset.
void setup() {
    // Outputs first, in a safe state, then the input.
    pinMode(pins::kLamp, OUTPUT);
    pinMode(LED_BUILTIN, OUTPUT);
    digitalWrite(pins::kLamp, LOW);
    digitalWrite(LED_BUILTIN, LOW);

    g_button.begin();  // INPUT_PULLUP. A button held at power-up is not a press.
    g_was_raw_pressed = digitalRead(pins::kButton) == LOW;
}

// Runs forever after setup(). No delay(): the loop spins freely and reads the clock, so later sketches
// can add an estop check to this same loop.
void loop() {
    // Raw: every press edge counts, bounce included. Active-low pin: pressed reads LOW.
    const bool is_raw_pressed = digitalRead(pins::kButton) == LOW;
    if (is_raw_pressed && !g_was_raw_pressed) {
        g_is_builtin_on = !g_is_builtin_on;
        digitalWrite(LED_BUILTIN, g_is_builtin_on ? HIGH : LOW);
    }
    g_was_raw_pressed = is_raw_pressed;

    // Debounced: one accepted press edge is one press. Holding the button changes nothing more.
    g_button.update(millis());
    if (g_button.hasPressEdge()) {
        g_is_lamp_on = !g_is_lamp_on;
        digitalWrite(pins::kLamp, g_is_lamp_on ? HIGH : LOW);
    }
}
