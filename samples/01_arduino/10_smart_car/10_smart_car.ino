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

// 10_smart_car, step 2: drive. The car takes a twist, forward speed v and turn rate w (each -1 to 1, positive w to
// the left), mixes it into two wheel commands, lifts them over the deadband, ramps them and drives both sides.
// The twists come from scripted scenarios, tables of (v, w, ms) rows. Each one starts with a 3 s wait and ends
// with the car held still:
//
//   sc 1 square (runs after every reset): forward 1 s, pause, spin left kTurnMs, pause, four times
//      2 straight: forward 2 s at v 0.5, pause, reverse 2 s
//      3 spins: left 2 s at w 0.5, pause, right 2 s
//      4 arcs: v 0.8 and w 0.5 for 4 s, pause, the mirror arc (the mixer has to scale both of them)
//      5 steps: v 0.1, 0.2, 0.4, 0.7, 1.0, 1 s each
//
// In the Serial Monitor (115200 baud, any line ending) a scenario's digit releases both sides and starts it from its
// wait. x, or any other key, stops the car at once and holds it still, with no ramp. The battery switch is still the
// only hard stop.
//
//   t_ms:3400,sc:1,sg:1,v:0.50,w:0.00,l:158,r:158
//
// t_ms  the board's millis()
// sc    the scenario above, 0 when none runs (after the last row, or after a stop key)
// sg    the row of that scenario; row 0 is the wait
// v, w  the row's twist
// l, r  the signed duty on each side: + forward, - reverse, 0 released
//
// The car (wiring fixed by its shield, see samples/01_arduino/README.md, "Car pins"): the Bluetooth module
// unplugged; on a box with USB in, switch the battery on, then press RESET. Check each side's direction with the
// car_pin_map example first.

#include <vnelab.h>

namespace car_pins = vne::lab::car_pins;  // Never vne::lab::pins on the car: that map drives D10, a sensor here.
using Pattern = vne::lab::StatusLamp::Pattern;

constexpr unsigned long kRateHz = 50;
constexpr uint16_t kWaitMs = 3000;     // Time to step back after a start, motors released.
constexpr uint16_t kPauseMs = 500;     // Between moves, so each one starts from rest.
constexpr uint16_t kTurnMs = 600;      // A guess for 90 degrees at w 0.5: set it from the measured turn rate.
constexpr int kMinDuty = 60;           // The deadband: the smallest duty that turns a wheel. Measure it, box and floor.
constexpr int kMaxDuty = 255;          // Full duty at a command of 1.
constexpr int kRampStepPwm = 8;        // Per tick: 0 to 158 in about 0.4 s.
constexpr uint8_t kStartScenario = 1;  // The one that runs after a reset.
static_assert(kMinDuty >= 0 && kMinDuty <= kMaxDuty && kMaxDuty <= 255, "analogWrite takes 0 to 255");
static_assert(kRampStepPwm > 0, "the duty must be able to change");

// One row of a script: hold this twist for this long.
struct Segment {
    float v;
    float w;
    uint16_t ms;
};

struct Scenario {
    const Segment* rows;
    uint8_t count;
};

// The Uno copies these tables into its 2 KB of RAM at startup, 10 bytes a row.
const Segment kSquare[] = {
    {0.0f, 0.0f, kWaitMs},
    {0.5f, 0.0f, 1000},
    {0.0f, 0.0f, kPauseMs},
    {0.0f, 0.5f, kTurnMs},
    {0.0f, 0.0f, kPauseMs},
    {0.5f, 0.0f, 1000},
    {0.0f, 0.0f, kPauseMs},
    {0.0f, 0.5f, kTurnMs},
    {0.0f, 0.0f, kPauseMs},
    {0.5f, 0.0f, 1000},
    {0.0f, 0.0f, kPauseMs},
    {0.0f, 0.5f, kTurnMs},
    {0.0f, 0.0f, kPauseMs},
    {0.5f, 0.0f, 1000},
    {0.0f, 0.0f, kPauseMs},
    {0.0f, 0.5f, kTurnMs},
};
const Segment kStraight[] = {
    {0.0f, 0.0f, kWaitMs},
    {0.5f, 0.0f, 2000},
    {0.0f, 0.0f, kPauseMs},
    {-0.5f, 0.0f, 2000},
};
const Segment kSpins[] = {
    {0.0f, 0.0f, kWaitMs},
    {0.0f, 0.5f, 2000},
    {0.0f, 0.0f, kPauseMs},
    {0.0f, -0.5f, 2000},
};
const Segment kArcs[] = {
    {0.0f, 0.0f, kWaitMs},
    {0.8f, 0.5f, 4000},
    {0.0f, 0.0f, kPauseMs},
    {0.8f, -0.5f, 4000},
};
const Segment kSteps[] = {
    {0.0f, 0.0f, kWaitMs},
    {0.1f, 0.0f, 1000},
    {0.2f, 0.0f, 1000},
    {0.4f, 0.0f, 1000},
    {0.7f, 0.0f, 1000},
    {1.0f, 0.0f, 1000},
};

// Scenario sc is kScenarios[sc - 1].
const Scenario kScenarios[] = {
    {kSquare, sizeof(kSquare) / sizeof(kSquare[0])},
    {kStraight, sizeof(kStraight) / sizeof(kStraight[0])},
    {kSpins, sizeof(kSpins) / sizeof(kSpins[0])},
    {kArcs, sizeof(kArcs) / sizeof(kArcs[0])},
    {kSteps, sizeof(kSteps) / sizeof(kSteps[0])},
};
constexpr uint8_t kScenarioCount = sizeof(kScenarios) / sizeof(kScenarios[0]);
static_assert(kScenarioCount <= 9, "one digit picks a scenario");
static_assert(kStartScenario >= 1 && kStartScenario <= kScenarioCount, "the start scenario must exist");

const Segment kStill = {0.0f, 0.0f, 0};

// The left side: forward is IN1 high, IN2 low.
vne::lab::HBridgeMotor g_left(car_pins::kEna, car_pins::kIn1, car_pins::kIn2);
// The right motors are mounted mirrored, so their forward is IN3 low, IN4 high: IN4 goes in as the class's IN1.
// If the wheel check needed kIn4 and kIn3 swapped in the car_pin_map example, swap them here too.
vne::lab::HBridgeMotor g_right(car_pins::kEnb, car_pins::kIn4, car_pins::kIn3);
vne::lab::StatusLamp g_lamp(car_pins::kLamp);
vne::lab::RateLoop g_rate(kRateHz);

uint8_t g_scenario = 0;  // 1 to kScenarioCount while one runs, 0 when the car is held still.
uint8_t g_row = 0;
unsigned long g_row_start_ms = 0;
int g_left_pwm = 0;   // The signed duty written to the left side.
int g_right_pwm = 0;  // The signed duty written to the right side.

// A stop does not ramp: both sides are released on this tick.
void stopNow() {
    g_scenario = 0;
    g_row = 0;
    g_left_pwm = 0;
    g_right_pwm = 0;
}

// Every start begins released, as after a reset, so a key pressed mid-move does not ramp the old move down through
// the new scenario's wait.
void startScenario(uint8_t scenario, unsigned long now_ms) {
    stopNow();
    g_scenario = scenario;
    g_row_start_ms = now_ms;
}

// Read every waiting key. A scenario's digit starts it; the monitor's line ending is skipped; anything else stops.
void readKeys(unsigned long now_ms) {
    while (Serial.available() > 0) {
        const int key = Serial.read();
        if (key == '\r' || key == '\n') {
            continue;
        }
        if (key >= '1' && key < '1' + kScenarioCount) {
            startScenario(static_cast<uint8_t>(key - '0'), now_ms);
        } else {
            stopNow();
        }
    }
}

// Move to the next row when this one's time is up, and to no scenario after the last row. The start time steps by
// the row's length, not to now_ms, so the 20 ms tick does not add up over a script.
void advanceRow(unsigned long now_ms) {
    if (g_scenario == 0) {
        return;
    }
    const Scenario& scenario = kScenarios[g_scenario - 1];
    const uint16_t row_ms = scenario.rows[g_row].ms;
    if (now_ms - g_row_start_ms < row_ms) {
        return;
    }
    g_row_start_ms += row_ms;
    ++g_row;
    if (g_row >= scenario.count) {
        g_scenario = 0;
        g_row = 0;
    }
}

const Segment& currentRow() {
    return g_scenario == 0 ? kStill : kScenarios[g_scenario - 1].rows[g_row];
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
    startScenario(kStartScenario, millis());
}

void loop() {
    if (!g_rate.tryTick(micros())) {
        return;
    }
    const unsigned long now_ms = millis();

    readKeys(now_ms);
    advanceRow(now_ms);
    const Segment& row = currentRow();

    // Twist -> wheel commands -> signed duties over the deadband -> ramp -> bridge. A reversal ramps through 0,
    // where drive() releases the side for a tick.
    const vne::lab::WheelCommand wheels = vne::lab::mixDiffDrive(row.v, row.w);
    const int left_target = vne::lab::dutyFromCommand(wheels.left, kMinDuty, kMaxDuty);
    const int right_target = vne::lab::dutyFromCommand(wheels.right, kMinDuty, kMaxDuty);
    g_left_pwm = vne::lab::rampToward(g_left_pwm, left_target, kRampStepPwm);
    g_right_pwm = vne::lab::rampToward(g_right_pwm, right_target, kRampStepPwm);
    g_left.drive(g_left_pwm);
    g_right.drive(g_right_pwm);

    // 5 Hz while the wheels are commanded still (the wait, the pauses, the end), 1 Hz while they are told to move.
    const bool is_moving = left_target != 0 || right_target != 0;
    g_lamp.setPattern(is_moving ? Pattern::eHeartbeat : Pattern::eStop);
    g_lamp.update(now_ms);

    vne::lab::TelemetryLine line(Serial);
    line.add(F("t_ms"), static_cast<long>(now_ms)).add(F("sc"), static_cast<long>(g_scenario));
    line.add(F("sg"), static_cast<long>(g_row)).add(F("v"), row.v, 2).add(F("w"), row.w, 2);
    line.add(F("l"), static_cast<long>(g_left_pwm)).add(F("r"), static_cast<long>(g_right_pwm));
    line.end();
}
