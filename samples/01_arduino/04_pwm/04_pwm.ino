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

// 04_pwm: ramp a PWM pin up and down and measure what it really does, 4 times a second.
//
//   pwm:120,duty:0.471,freq_hz:489.9,high_us:961,low_us:1080
//
// pwm      the analogWrite value, 0 to 255
// duty     the fraction of each period the pin is high, measured by reading the pin back
// freq_hz  the PWM frequency, measured the same way
// high_us  how long one high pulse lasts, in microseconds
// low_us   how long one low gap lasts
// At pwm 0 and 255 the pin is held low or high: there are no edges, so freq_hz and both widths read 0 and
// duty is the level read back (0 or 1). Elsewhere, 0 would mean no pulse was seen.
//
// Circuit: D11 goes to the LED's long leg (the 00 lamp moved from A2 to D11, 1k to GND as before). A second
// jumper from the same column to A1 is the loopback that lets the Uno measure its own pin. Put a meter on DC
// volts between that column and GND to read the average voltage. Never put 5V or GND on that column.
//
// D11 is driven by Timer2. kPrescaler sets its clock: 1, 8, 32, 64 (the Arduino default), 128, 256 or 1024.
// The frequency is 16 MHz / (prescaler x 510). Do not use D5 or D6 for this: they run on Timer0, which also
// keeps millis(), so changing its clock would change every delay and timeout in the sketch.

#include <vnelab.h>

namespace pins = vne::lab::pins;  // The track pin map in ../README.md.

// D11 is motor B's IN2 from task 08. Until a bridge is wired it is free, and it is the one Timer2 PWM pin.
constexpr uint8_t kPwmPin = pins::kMotorBIn2;
constexpr uint8_t kLoopbackPin = pins::kProbe;  // A1.

constexpr int kPrescaler = 64;  // Try 1024 (30.6 Hz, a visible flicker) or 8 (3.9 kHz).
// -1 runs the staircase. 0 to 255 holds that one analogWrite value for as long as the board is powered, so a
// meter, which updates only a few times a second, can be read at leisure.
constexpr int kHoldValue = -1;
static_assert(kHoldValue >= -1 && kHoldValue <= 255, "kHoldValue must be -1 or 0 to 255");

// Timer2 clock-select bits (CS22:CS20) for each prescaler, or 0 for a value Timer2 does not have.
constexpr uint8_t prescalerBits(int prescaler) {
    return prescaler == 1      ? 1
           : prescaler == 8    ? 2
           : prescaler == 32   ? 3
           : prescaler == 64   ? 4
           : prescaler == 128  ? 5
           : prescaler == 256  ? 6
           : prescaler == 1024 ? 7
                               : 0;
}
static_assert(prescalerBits(kPrescaler) != 0, "kPrescaler must be 1, 8, 32, 64, 128, 256 or 1024");

// Phase-correct PWM counts up to 255 and back, 510 counts per period, at 16 MHz / prescaler.
constexpr unsigned long kPeriodUs = static_cast<unsigned long>(kPrescaler) * 510UL / 16UL;
// pulseIn waits for a pulse to end, then to start, then times it: up to 3 periods. Never under 1 ms.
constexpr unsigned long kTimeoutUs = (kPeriodUs * 3UL < 1000UL) ? 1000UL : kPeriodUs * 3UL;

// The slowest setting (1024) needs two pulseIn calls of up to 3 periods each, so about 200 ms.
constexpr unsigned long kPeriodMs = 250;
constexpr unsigned long kTicksPerLevel = 4;  // One level lasts 1 s.
constexpr int kStep = 15;                    // 0, 15, ... 255 is 17 levels. Back down to 15 is 17 more.
constexpr int kLevels = 34;

// The analogWrite value for each level: up the stairs and back down. Level 0 follows level 33.
int levelValue(int level) {
    return level <= 17 ? level * kStep : (kLevels - level) * kStep;
}

// Runs once after power-on or reset.
void setup() {
    // Outputs first, in a safe state, then the inputs.
    pinMode(kPwmPin, OUTPUT);
    digitalWrite(kPwmPin, LOW);
    pinMode(pins::kLamp, OUTPUT);  // The lamp moved to D11. A2 stays driven LOW.
    digitalWrite(pins::kLamp, LOW);
    pinMode(pins::kButton, INPUT_PULLUP);  // Unused here. Pulled up so a button left wired does not float.
    pinMode(kLoopbackPin, INPUT);          // No pull-up: the PWM pin drives it.

    // The Arduino startup code already put Timer2 in phase-correct PWM at prescaler 64. Change only the clock.
    TCCR2B = (TCCR2B & ~0x07) | prescalerBits(kPrescaler);

    if (kHoldValue >= 0) {
        analogWrite(kPwmPin, kHoldValue);
    }

    Serial.begin(115200);
}

// Runs forever after setup(). Printing is scheduled from the clock. The only blocking calls are the two
// pulseIn() reads, which end after a few PWM periods at most.
void loop() {
    static unsigned long s_last_tick_ms = 0;
    static unsigned long s_ticks = 0;

    const unsigned long now_ms = millis();
    // Unsigned subtraction stays correct when millis() wraps. Adding the period, not now_ms, keeps the
    // average rate exact even when one pass is late.
    if (now_ms - s_last_tick_ms < kPeriodMs) {
        return;
    }
    s_last_tick_ms += kPeriodMs;

    // The value for this tick was written at the end of the one before, so the pin has long settled.
    const int value =
        (kHoldValue >= 0) ? kHoldValue : levelValue(static_cast<int>((s_ticks / kTicksPerLevel) % kLevels));

    // analogWrite(0) and analogWrite(255) hold the pin low or high, so there is nothing to time.
    unsigned long high_us = 0;
    unsigned long low_us = 0;
    float duty = 0.0f;
    float freq_hz = 0.0f;
    if (value == 0 || value == 255) {
        duty = (digitalRead(kLoopbackPin) == HIGH) ? 1.0f : 0.0f;
    } else {
        high_us = pulseIn(kLoopbackPin, HIGH, kTimeoutUs);
        low_us = pulseIn(kLoopbackPin, LOW, kTimeoutUs);
        if (high_us != 0 && low_us != 0) {
            const float period_us = static_cast<float>(high_us + low_us);
            duty = static_cast<float>(high_us) / period_us;
            freq_hz = 1000000.0f / period_us;
        }
    }

    vne::lab::TelemetryLine line(Serial);
    line.add(F("pwm"), static_cast<long>(value)).add(F("duty"), duty, 3).add(F("freq_hz"), freq_hz, 1);
    line.add(F("high_us"), static_cast<long>(high_us)).add(F("low_us"), static_cast<long>(low_us));
    line.end();

    // Apply the next tick's value now, not just before measuring it: a new compare value only takes effect at
    // the next timer cycle, and a pulse measured across the change would mix the old duty with the new.
    ++s_ticks;
    if (kHoldValue < 0 && s_ticks % kTicksPerLevel == 0) {
        analogWrite(kPwmPin, levelValue(static_cast<int>((s_ticks / kTicksPerLevel) % kLevels)));
    }
}
