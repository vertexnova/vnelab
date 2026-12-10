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

// hbridge_motor: the HBridgeMotor module in its smallest form, under the estop. Motor A ramps up forward, brakes,
// ramps up in reverse, brakes, 1.5 s each, and repeats. A stop frees the shaft; a held reset re-arms it.
//
//   ph:0,en:96,st:0
//
// Circuit: as in samples/01_arduino/08_dc_motor_hbridge (pack on the L298N 12V screw, grounds tied, ENA cap
// removed), estop D2 -> GND, reset A3 -> GND. Never feed the motor from the Uno 5V pin.

#include <vnelab.h>

namespace pins = vne::lab::pins;

constexpr unsigned long kRateHz = 50;
constexpr unsigned long kPhaseMs = 1500;
constexpr int kRunPwm = 120;
constexpr int kRampStepPwm = 8;

void makeSafe() {
    pins::motorPinsLow();
}

vne::lab::HBridgeMotor g_motor(pins::kMotorAEnable, pins::kMotorAIn1, pins::kMotorAIn2);
vne::lab::Estop g_estop(pins::kEstop, true, 1000, makeSafe);
vne::lab::Button g_reset(pins::kReset, 20);
vne::lab::RateLoop g_rate(kRateHz);

uint8_t g_phase = 0;  // 0 forward, 1 brake, 2 reverse, 3 brake.
unsigned long g_phase_start_ms = 0;
int g_duty = 0;

void setup() {
    pins::motorPinsBegin();
    g_motor.begin();
    g_reset.begin();
    g_estop.begin();
    Serial.begin(115200);
    g_rate.begin(micros());
}

void loop() {
    if (!g_rate.tryTick(micros())) {
        return;
    }
    const unsigned long now_ms = millis();
    g_reset.update(now_ms);
    g_estop.update(now_ms, g_reset.isPressed());

    if (now_ms - g_phase_start_ms >= kPhaseMs) {
        g_phase = (g_phase + 1) % 4;
        g_phase_start_ms = now_ms;
        g_duty = 0;
    }

    // Drive only after checking the latch with interrupts off, so a stop cannot be undone.
    noInterrupts();
    const bool is_latched = g_estop.isLatched();
    if (is_latched) {
        g_duty = 0;
    } else if (g_phase == 0 || g_phase == 2) {
        g_duty = vne::lab::rampToward(g_duty, kRunPwm, kRampStepPwm);
        if (g_phase == 0) {
            g_motor.forward(g_duty);
        } else {
            g_motor.reverse(g_duty);
        }
    } else {
        g_duty = 255;
        g_motor.brake();
    }
    interrupts();

    vne::lab::TelemetryLine line(Serial);
    line.add(F("ph"), static_cast<long>(g_phase)).add(F("en"), static_cast<long>(g_duty));
    line.add(F("st"), is_latched ? 1L : 0L);
    line.end();
}
