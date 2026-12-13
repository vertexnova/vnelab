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

// 10_smart_car: the ELEGOO car, driven by its IR remote or by keys in the Serial Monitor.
//
// Every 20 ms tick runs the same pipeline. A key becomes a command; the mode machine (CarModeMachine) decides the
// mode; the mode produces a twist, a forward speed v and a turn rate w, each -1 to 1; the obstacle guard limits it
// (in every mode but FREE); DiffDrive turns it into two ramped duties; and the two H-bridge channels drive them.
//
//   mode (md)  0 idle, 3 script (4 free and 5 guarded are the two ways to drive by hand)
//   IDLE      after reset and after every stop: the motors are released, nothing moves.
//   FREE      hold an arrow and the car drives; let go and it stops within 0.3 s. No sensor limits it: you watch it.
//   GUARDED   the same, but forward stops short of anything ahead; turning and reversing still work.
//   SCRIPT    a scenario (square, straight, spins, arcs, speed steps) after a 3 s wait, then it ends still.
//
// Remote and keys: see remote_keys.h. OK, 0 or x stop the car from every mode and win over any held arrow.
//
//   t_ms:90210,md:4,arm:0,st:0,v:0.40,w:0.00,mm:1210,ir:70,l:138,r:138
//
// t_ms  the board's millis()
// md    the mode above; arm is 1 while an autonomous mode waits to start
// st    the script's row, or 1 while the guard blocks forward, else 0
// v, w  the twist after the guard
// mm    the range ahead in millimetres from a median of the last pings, 0 for no reading
// ir    the last remote command byte received, -1 for none
// l, r  the signed duty on each side: + forward, - reverse, 0 released
//
// The car (wiring fixed by its shield, see samples/01_arduino/README.md, "Car pins"): the Bluetooth module
// unplugged (it shares D0, D1 with USB). Check each side's direction with the car_pin_map example first. With USB in,
// switch the battery on, then press RESET: the car starts idle. The battery switch is the only hard stop besides the
// stop keys, so keep fingers and cables clear, and leave the wheels off or the car on a box for a first run.

#include <vnelab.h>

#include "remote_keys.h"
#include "scripts.h"

namespace car_pins = vne::lab::car_pins;  // Never vne::lab::pins on the car: that map drives D10, a sensor here.
using vne::lab::CarCommand;
using vne::lab::CarMode;
using Pattern = vne::lab::StatusLamp::Pattern;

constexpr unsigned long kRateHz = 50;
constexpr unsigned long kArmMs = 3000;     // Time to step back after choosing an autonomous mode, motors released.
constexpr unsigned long kDeadmanMs = 300;  // A held key repeats about every 108 ms: two repeats may be lost.
constexpr int kMinDuty = 60;               // The deadband: the smallest duty that turns a wheel. Measure it.
constexpr int kMaxDuty = 255;              // Full duty at a command of 1.
constexpr int kRampStepPwm = 8;            // Per tick: 0 to 158 in about 0.4 s.
constexpr uint8_t kPingEveryTicks = 3;     // 60 ms: the HC-SR04 wants about 60 ms between pings.
constexpr unsigned long kEchoTimeoutUs = 12000;  // About 2 m out and back, and short enough for the 20 ms tick.
constexpr long kGuardStopMm = 200;               // Forward is blocked below this range.
constexpr long kGuardClearMm = 300;              // And allowed again above this one.
constexpr float kGuardCreepV = 0.25f;            // The most forward speed when no echo comes back.
static_assert(kMinDuty >= 0 && kMinDuty <= kMaxDuty && kMaxDuty <= 255, "analogWrite takes 0 to 255");
static_assert(kRampStepPwm > 0, "the duty must be able to change");
static_assert(kEchoTimeoutUs < 1000000UL / kRateHz, "a ping must fit in a tick");
static_assert(kPingEveryTicks * (1000000UL / kRateHz) >= 60000UL, "pings need about 60 ms between them");

// The left side: forward is IN1 high, IN2 low.
vne::lab::HBridgeMotor g_left(car_pins::kEna, car_pins::kIn1, car_pins::kIn2);
// The right motors are mounted mirrored, so their forward is IN3 low, IN4 high: IN4 goes in as the class's IN1.
// If the wheel check needed kIn4 and kIn3 swapped in the car_pin_map example, swap them here too.
vne::lab::HBridgeMotor g_right(car_pins::kEnb, car_pins::kIn4, car_pins::kIn3);
vne::lab::StatusLamp g_lamp(car_pins::kLamp);
vne::lab::RateLoop g_rate(kRateHz);
vne::lab::RangeSensor g_range(car_pins::kTrigger, car_pins::kEcho, kEchoTimeoutUs);
vne::lab::IrReceiver g_ir(car_pins::kIrReceiver);
vne::lab::CarModeMachine g_modes(kArmMs);
vne::lab::Deadman g_deadman(kDeadmanMs);
vne::lab::ScriptPlayer g_player;
vne::lab::ObstacleGuard g_guard(kGuardStopMm, kGuardClearMm, kGuardCreepV);
vne::lab::DiffDrive g_drive(kMinDuty, kMaxDuty, kRampStepPwm);

uint8_t g_ticks_since_ping = 0;
long g_last_ir_command = -1;
bool g_is_repeat_allowed = true;  // False after a stop until a fresh press: a held key must not undo a stop.

// The sketch owns the interrupt vector: D8 to D13 are the PCINT0 group, and only D12 is enabled in it.
ISR(PCINT0_vect) {
    g_ir.onPinChange();
}

// The entry actions of every mode. Run on each transition, so no mode inherits the last one's motion: both sides are
// released first, then the new mode's own state starts over.
void enterMode(unsigned long now_ms) {
    g_drive.release();
    g_deadman.clear();
    g_player.stop();
    g_guard.reset();
    const bool is_running_script = g_modes.mode() == CarMode::eScript && !g_modes.isArming();
    if (is_running_script && g_modes.script() >= 1 && g_modes.script() <= scripts::kScenarioCount) {
        const scripts::Scenario& scenario = scripts::kScenarios[g_modes.script() - 1];
        g_player.start(scenario.rows, scenario.count, now_ms);
    }
}

bool isArrow(CarCommand command) {
    return command == CarCommand::eForward || command == CarCommand::eBack || command == CarCommand::eLeft
           || command == CarCommand::eRight;
}

// The twist of a held arrow at the manual speed level: a turn spins in place at the same level.
vne::lab::Twist arrowTwist(CarCommand command) {
    const float level = g_modes.speedLevel();
    switch (command) {
        case CarCommand::eForward:
            return {level, 0.0f};
        case CarCommand::eBack:
            return {-level, 0.0f};
        case CarCommand::eLeft:
            return {0.0f, level};
        default:
            return {0.0f, -level};
    }
}

void handleKey(const remote_keys::Key& key, bool is_repeat, unsigned long now_ms) {
    const bool is_arrow = isArrow(key.command);
    if (is_repeat && (!is_arrow || !g_is_repeat_allowed)) {
        return;  // Only a held arrow repeats, and never after a stop.
    }
    if (key.command == CarCommand::eStop) {
        g_is_repeat_allowed = false;
    }
    if (g_modes.handle(key.command, key.script, now_ms)) {
        enterMode(now_ms);
    }
    if (is_arrow) {
        g_deadman.refresh(arrowTwist(key.command), now_ms);
    }
}

void readKeys(unsigned long now_ms) {
    while (Serial.available() > 0) {
        handleKey(remote_keys::fromSerial(Serial.read()), false, now_ms);
    }

    vne::lab::NecCode code{0, 0, false};
    if (g_ir.take(code) && code.address == remote_keys::kIrAddress) {
        g_last_ir_command = code.command;
        if (!code.is_repeat) {
            g_is_repeat_allowed = true;
        }
        handleKey(remote_keys::fromIr(code.command), code.is_repeat, now_ms);
    }
}

// Runs once after power-on or reset.
void setup() {
    // The bridge pins first, low: a floating input can spin a motor.
    car_pins::motorPinsBegin();
    g_left.begin();
    g_right.begin();
    g_lamp.begin();
    g_range.begin();
    Serial.begin(115200);
    g_ir.begin();
    g_rate.begin(micros());
}

void loop() {
    if (!g_rate.tryTick(micros())) {
        return;
    }
    const unsigned long now_ms = millis();

    readKeys(now_ms);
    if (g_modes.update(now_ms)) {
        enterMode(now_ms);  // The arming time is over: the mode starts to run.
    }

    // A ping waits for its echo, so it runs every third tick; the median of the last five is the range.
    if (++g_ticks_since_ping >= kPingEveryTicks) {
        g_ticks_since_ping = 0;
        g_range.ping();
    }
    const long range_mm = vne::lab::echoUsToMm(g_range.medianUs());

    // The mode decides the twist. Idle, and an autonomous mode that is still arming, hold still.
    vne::lab::Twist twist = {0.0f, 0.0f};
    switch (g_modes.mode()) {
        case CarMode::eFree:
        case CarMode::eGuarded:
            twist = g_deadman.update(now_ms);
            break;
        case CarMode::eScript:
            if (!g_modes.isArming()) {
                twist = g_player.update(now_ms);
                if (!g_player.isRunning() && g_modes.finish()) {
                    enterMode(now_ms);  // The last row ended: back to idle, released.
                }
            }
            break;
        default:
            break;
    }

    // The guard sits below every mode but FREE, so no source of motion can skip it.
    if (g_modes.isGuardOn()) {
        twist = g_guard.limit(twist, range_mm);
    }

    // Twist -> wheel commands -> signed duties over the deadband -> ramp -> bridge.
    const vne::lab::WheelDuty duty = g_drive.update(twist);
    g_left.drive(duty.left);
    g_right.drive(duty.right);

    // 5 Hz while the wheels are commanded still (idle, arming, blocked), 1 Hz while they are told to move.
    const bool is_moving = twist.v != 0.0f || twist.w != 0.0f;
    g_lamp.setPattern(is_moving ? Pattern::eHeartbeat : Pattern::eStop);
    g_lamp.update(now_ms);

    const long state = g_modes.mode() == CarMode::eScript ? g_player.row() : (g_guard.isBlocked() ? 1 : 0);
    vne::lab::TelemetryLine line(Serial);
    line.add(F("t_ms"), static_cast<long>(now_ms)).add(F("md"), static_cast<long>(g_modes.mode()));
    line.add(F("arm"), static_cast<long>(g_modes.isArming() ? 1 : 0)).add(F("st"), state);
    line.add(F("v"), twist.v, 2).add(F("w"), twist.w, 2).add(F("mm"), range_mm).add(F("ir"), g_last_ir_command);
    line.add(F("l"), static_cast<long>(duty.left)).add(F("r"), static_cast<long>(duty.right));
    line.end();
}
