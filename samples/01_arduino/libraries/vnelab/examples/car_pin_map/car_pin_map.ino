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

// car_pin_map: the smart car's wheel check, step 1 of samples/01_arduino/10_smart_car. Each side runs alone,
// forward then reverse, then both sides together, then both brake, and the cycle repeats:
//
//   ph  0 wait 3 s, 1 left forward, 2 left reverse, 3 right forward, 4 right reverse,
//       5 both forward, 6 both reverse, 7 both brake 1 s, then back to 1. Each drive phase lasts 2 s.
//
//   t_ms:3400,ph:1,l:150,r:0
//
// t_ms the board's millis()
// ph   the phase above
// l, r the signed duty of the left and right side: + forward, - reverse, 0 released (and in ph 7, braked)
//
// It covers what ELEGOO's Lesson 1 sketches left_wheel_rotation, right_wheel_rotation and forward_back test, with
// the same pin levels. It differs in four ways: a fixed-rate loop instead of delay(), so the board is never stuck in
// a wait; a ramp instead of a step to full duty; a 3 s wait after reset with the motors released; and one telemetry
// line per tick, so a run can be logged and plotted.
//
// The car (wiring fixed by its shield, see samples/01_arduino/README.md, "Car pins"):
//   on a box, wheels off the ground or not yet mounted; the Bluetooth module unplugged (it shares D0, D1 with USB).
//   With USB in, switch the battery on, then press RESET: the 3 s wait starts again.
//
// Each L298N channel drives the two motors of one side in parallel: the kit's driver has four motor plugs but only
// two bridges, so both wheels of a side always turn together.

#include <vnelab.h>

namespace car_pins = vne::lab::car_pins;  // Never vne::lab::pins on the car: that map drives D10, a sensor here.
using Pattern = vne::lab::StatusLamp::Pattern;

constexpr unsigned long kRateHz = 50;
constexpr unsigned long kWaitMs = 3000;   // Time to step back after a reset, motors released.
constexpr unsigned long kDriveMs = 2000;  // Each drive phase.
constexpr unsigned long kBrakeMs = 1000;
constexpr int kTestPwm = 150;    // About 59 percent: gentle, but over the deadband of a free wheel.
constexpr int kRampStepPwm = 8;  // Per tick: 0 to 150 in about 0.4 s, no current spike at the start.
static_assert(kTestPwm > 0 && kTestPwm <= 255, "analogWrite takes 0 to 255");
static_assert(kRampStepPwm > 0, "the duty must be able to change");

// The phase numbers are the `ph` channel.
enum class Phase : uint8_t {
    eWait = 0,
    eLeftForward = 1,
    eLeftReverse = 2,
    eRightForward = 3,
    eRightReverse = 4,
    eBothForward = 5,
    eBothReverse = 6,
    eBrake = 7,
};

// The left side: forward is IN1 high, IN2 low.
vne::lab::HBridgeMotor g_left(car_pins::kEna, car_pins::kIn1, car_pins::kIn2);
// The right motors are mounted mirrored, so their forward is IN3 low, IN4 high: IN4 goes in as the class's IN1.
// If the right side turns backward in ph 3, swap kIn4 and kIn3 here, and nowhere else.
vne::lab::HBridgeMotor g_right(car_pins::kEnb, car_pins::kIn4, car_pins::kIn3);
vne::lab::StatusLamp g_lamp(car_pins::kLamp);
vne::lab::RateLoop g_rate(kRateHz);

Phase g_phase = Phase::eWait;
unsigned long g_phase_start_ms = 0;
int g_left_pwm = 0;   // The signed duty written to the left side.
int g_right_pwm = 0;  // The signed duty written to the right side.

unsigned long phaseMs(Phase phase) {
    switch (phase) {
        case Phase::eWait:
            return kWaitMs;
        case Phase::eBrake:
            return kBrakeMs;
        default:
            return kDriveMs;
    }
}

// After the brake the cycle starts again at the left side; the wait happens only once, after a reset.
Phase nextPhase(Phase phase) {
    return phase == Phase::eBrake ? Phase::eLeftForward : static_cast<Phase>(static_cast<uint8_t>(phase) + 1);
}

// Which way each side should turn in a phase: +1 forward, -1 reverse, 0 released.
int leftDirection(Phase phase) {
    switch (phase) {
        case Phase::eLeftForward:
        case Phase::eBothForward:
            return 1;
        case Phase::eLeftReverse:
        case Phase::eBothReverse:
            return -1;
        default:
            return 0;
    }
}

int rightDirection(Phase phase) {
    switch (phase) {
        case Phase::eRightForward:
        case Phase::eBothForward:
            return 1;
        case Phase::eRightReverse:
        case Phase::eBothReverse:
            return -1;
        default:
            return 0;
    }
}

// Runs once after power-on or reset.
void setup() {
    // The bridge pins first, low: a floating input can spin a motor.
    car_pins::motorPinsBegin();
    g_left.begin();
    g_right.begin();
    g_lamp.begin();
    Serial.begin(115200);
    g_rate.begin(micros());
    g_phase_start_ms = millis();
}

void loop() {
    if (!g_rate.tryTick(micros())) {
        return;
    }
    const unsigned long now_ms = millis();

    if (now_ms - g_phase_start_ms >= phaseMs(g_phase)) {
        g_phase = nextPhase(g_phase);
        g_phase_start_ms = now_ms;
    }

    if (g_phase == Phase::eBrake) {
        // Both inputs high with the enable on: the motors' terminals are shorted and the wheels stop fast. The next
        // phase ramps up from 0, never from the brake's full enable.
        g_left_pwm = 0;
        g_right_pwm = 0;
        g_left.brake();
        g_right.brake();
    } else {
        // Ramp the signed duty. A reversal crosses 0 inside one step (6 to -2), a duty too small to turn a wheel.
        g_left_pwm = vne::lab::rampToward(g_left_pwm, leftDirection(g_phase) * kTestPwm, kRampStepPwm);
        g_right_pwm = vne::lab::rampToward(g_right_pwm, rightDirection(g_phase) * kTestPwm, kRampStepPwm);
        g_left.drive(g_left_pwm);
        g_right.drive(g_right_pwm);
    }

    // 5 Hz while the motors are held (the wait), 1 Hz while the cycle runs.
    g_lamp.setPattern(g_phase == Phase::eWait ? Pattern::eStop : Pattern::eHeartbeat);
    g_lamp.update(now_ms);

    vne::lab::TelemetryLine line(Serial);
    line.add(F("t_ms"), static_cast<long>(now_ms)).add(F("ph"), static_cast<long>(g_phase));
    line.add(F("l"), static_cast<long>(g_left_pwm)).add(F("r"), static_cast<long>(g_right_pwm));
    line.end();
}
