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
//   mode (md)  0 idle, 1 line, 2 avoid, 3 script (5 guarded and 4 free are the two ways to drive by hand)
//   IDLE      after reset and after every stop: the motors are released, nothing moves.
//   GUARDED   hold an arrow and the car drives; let go and it stops within 0.3 s. Forward stops short of anything
//             ahead; turning and reversing still work. The arrows start in this mode.
//   FREE      the same with no sensor limiting it, chosen with key 9 (9 again goes back): you watch it.
//   LINE      after a 3 s wait the car follows a dark line on a light floor with its three sensors (LineFollower),
//             and goes back to idle if it has been off the line for 1 s.
//   AVOID     after a 3 s wait the car drives ahead; blocked, it stops, looks right and left with the pan servo and
//             turns toward the side with more room (AvoidBehavior).
//   SCRIPT    a scenario (square, straight, spins, arcs, speed steps) after a 3 s wait, then it ends still.
//
// Remote and keys: see remote_keys.h. OK, 0 or x stop the car from every mode and win over any held arrow.
//
//   t_ms:90210,md:5,arm:0,st:0,v:0.40,w:0.00,mm:1210,ln:2,ir:70,l:138,r:138
//
// t_ms  the board's millis()
// md    the mode above; arm is 1 while an autonomous mode waits to start
// st    in LINE 1 while no sensor sees the line, else 0; in AVOID the behaviour's step (0 cruise, 1 halt, 2 look right,
// 3 look left, 4 decide, 5 back up, 6 turn,
//       7 settle), in SCRIPT the script's row, else 1 while the guard holds forward and 0 when it does not
// v, w  the twist after the guard
// mm    the range ahead in millimetres from a median of the last pings, 0 for no reading
// ln    the line sensors as a number: left 4, middle 2, right 1 (a sensor over the line adds its bit)
// ir    the last remote command byte received, -1 for none
// l, r  the signed duty on each side: + forward, - reverse, 0 released
//
// The car (wiring fixed by its shield, see samples/01_arduino/README.md, "Car pins"): the Bluetooth module
// unplugged (it shares D0, D1 with USB). Check each side's direction with the car_pin_map example first. With USB in,
// switch the battery on, then press RESET: the car starts idle. The battery switch is the only hard stop besides the
// stop keys, so keep fingers and cables clear, and leave the wheels off or the car on a box for a first run.

#include <Servo.h>
#include <vnelab.h>

#include "remote_keys.h"
#include "scripts.h"

namespace car_pins = vne::lab::car_pins;  // Never vne::lab::pins on the car: that map drives D10, a sensor here.
using vne::lab::CarCommand;
using vne::lab::CarMode;
using vne::lab::Look;
using Pattern = vne::lab::StatusLamp::Pattern;

constexpr unsigned long kRateHz = 50;
constexpr float kTickS = 1.0f / static_cast<float>(kRateHz);  // The Pid's time step.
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
constexpr uint8_t kGuardReleaseTicks = 25;       // 0.5 s of no echo releases a block to the creep (open room).
// Our first SG90 jammed and buzzed in place; the new one swings freely. Set kHasPanServo to false for a servo that
// is jammed or missing: it then gets no pulses at all, so it cannot stall, heat or put noise on the IR receiver's
// supply, and avoid mode reads ahead at both looks (blocked, it backs up and turns right).
// TODO(servo): calibrate kPanAheadUs by eye with the remote (it is still the 1500 default); keep the sides 600 us
// either side of it.
constexpr bool kHasPanServo = true;
// The pan servo's pulses, as in 07_servo: writeMicroseconds(), never write(). Ahead is the middle; the sides are
// about 60 degrees. Calibrate ahead by eye so the sensor looks along the car.
constexpr int kPanAheadUs = 1500;
constexpr int kPanRightUs = 900;
constexpr int kPanLeftUs = 2100;
static_assert(kPanRightUs >= 700 && kPanLeftUs <= 2300, "SG90 pulses 700 to 2300 us stay off the end stops");
// After a sideways look the range median still holds readings from the side, and an empty window would read as no
// echo, which the guard lets creep. So under the guard forward waits for this many pings taken with the servo told
// ahead: two while it swings back (about 0.1 s for 60 degrees) and then the whole window.
constexpr uint8_t kFreshAheadPings = vne::lab::MedianWindow::kWindow + 2;
// Avoid: cruise v, trigger range, halt, settle (after each servo move and each turn), turn w and time, back v and time.
// The trigger is above the guard's stop range so a blocked car looks before the guard has to catch it.
const vne::lab::AvoidConfig kAvoidConfig = {0.4f, 350, 400, 700, 0.5f, 600, 0.4f, 600};
// Line: cruise v, share of it given up at the edge of the line, Pid kp, ki, kd on the position (-1 to 1), the largest
// turn rate, and how long off the line counts as lost. With three sensors the position has only five values, so the
// derivative stays small: a step of 0.5 in one 20 ms tick is 25 per second. Tune kp first, then kd.
const vne::lab::LineConfig kLineConfig = {0.3f, 0.5f, 0.3f, 0.0f, 0.01f, 0.6f, 1000};
static_assert(kGuardStopMm < 350, "avoid must start to look before the guard blocks");
static_assert(kMinDuty >= 0 && kMinDuty <= kMaxDuty && kMaxDuty <= 255, "analogWrite takes 0 to 255");
static_assert(kRampStepPwm > 0, "the duty must be able to change");
static_assert(kEchoTimeoutUs < 1000000UL / kRateHz, "a ping must fit in a tick");
static_assert(kPingEveryTicks * (1000000UL / kRateHz) >= 60000UL, "pings need about 60 ms between them");

// Measured on this car with the remote: channel B (ENB, IN3, IN4) drives the left wheels and channel A (ENA, IN1,
// IN2) the right, the other way round from ELEGOO's docs, and forward is IN3 high on the left and IN2 high on the
// right. The pin given as the class's IN1 is the one high for forward. If up drives backward, swap the IN pins of
// both lines; if up is right but left and right turn the wrong way, swap the two lines' pins as a whole.
vne::lab::HBridgeMotor g_left(car_pins::kEnb, car_pins::kIn3, car_pins::kIn4);
vne::lab::HBridgeMotor g_right(car_pins::kEna, car_pins::kIn2, car_pins::kIn1);
vne::lab::StatusLamp g_lamp(car_pins::kLamp);
vne::lab::RateLoop g_rate(kRateHz);
vne::lab::RangeSensor g_range(car_pins::kTrigger, car_pins::kEcho, kEchoTimeoutUs);
vne::lab::IrReceiver g_ir(car_pins::kIrReceiver);
vne::lab::CarModeMachine g_modes(kArmMs);
vne::lab::Deadman g_deadman(kDeadmanMs);
vne::lab::ScriptPlayer g_player;
vne::lab::ObstacleGuard g_guard(kGuardStopMm, kGuardClearMm, kGuardCreepV, kGuardReleaseTicks);
vne::lab::DiffDrive g_drive(kMinDuty, kMaxDuty, kRampStepPwm);
vne::lab::AvoidBehavior g_avoid(kAvoidConfig);
vne::lab::LineFollower g_follower(kLineConfig);
// The ELEGOO line module pulls an output LOW over a dark line.
vne::lab::LineSensors g_line(car_pins::kLineLeft, car_pins::kLineMiddle, car_pins::kLineRight, false);
Servo g_pan;

uint8_t g_ticks_since_ping = 0;
bool g_is_pan_ahead = true;  // What the servo was last told: the next ping looks where it points.
uint8_t g_pings_ahead = 0;   // Pings since the servo last looked sideways, up to kFreshAheadPings.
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
    if (g_modes.mode() == CarMode::eAvoid && !g_modes.isArming()) {
        g_avoid.start(now_ms);
    }
    if (g_modes.mode() == CarMode::eLine && !g_modes.isArming()) {
        g_follower.reset(now_ms);
    }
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
    g_line.begin();
    if (kHasPanServo) {
        g_pan.attach(car_pins::kPanServo);
        g_pan.writeMicroseconds(kPanAheadUs);
    }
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
        if (g_is_pan_ahead && g_pings_ahead < kFreshAheadPings) {
            ++g_pings_ahead;
        }
    }
    const long range_mm = vne::lab::echoUsToMm(g_range.medianUs());
    const vne::lab::LineBits line_bits = g_line.read();
    const long line_code = (line_bits.left ? 4 : 0) + (line_bits.middle ? 2 : 0) + (line_bits.right ? 1 : 0);

    // The mode decides the twist. Idle, and an autonomous mode that is still arming, hold still.
    vne::lab::Twist twist = {0.0f, 0.0f};
    switch (g_modes.mode()) {
        case CarMode::eFree:
        case CarMode::eGuarded:
            twist = g_deadman.update(now_ms);
            break;
        case CarMode::eLine:
            if (!g_modes.isArming()) {
                twist = g_follower.update(line_bits.left, line_bits.middle, line_bits.right, kTickS, now_ms);
                if (g_follower.isLost() && g_modes.finish()) {
                    enterMode(now_ms);  // Off the line for too long: back to idle, released.
                }
            }
            break;
        case CarMode::eAvoid:
            if (!g_modes.isArming()) {
                twist = g_avoid.update(range_mm, now_ms);
            }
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

    // The pan servo looks where the avoid behaviour says, and straight ahead in every other mode.
    const bool is_avoiding = g_modes.mode() == CarMode::eAvoid && !g_modes.isArming();
    const Look look = is_avoiding ? g_avoid.look() : Look::eAhead;
    if (kHasPanServo) {
        g_pan.writeMicroseconds(look == Look::eRight ? kPanRightUs : (look == Look::eLeft ? kPanLeftUs : kPanAheadUs));
    }
    g_is_pan_ahead = !kHasPanServo || look == Look::eAhead;
    if (!g_is_pan_ahead) {
        g_pings_ahead = 0;
    }

    // The guard sits below every mode but FREE, so no source of motion can skip it. Until the range is fresh from
    // ahead (after reset, or an arrow that takes over from a sideways look), forward is held; turns and reverse pass.
    const bool is_range_fresh = g_pings_ahead >= kFreshAheadPings;
    if (g_modes.isGuardOn()) {
        twist = g_guard.limit(twist, range_mm);
        if (!is_range_fresh && twist.v > 0.0f) {
            twist.v = 0.0f;
        }
    }

    // Twist -> wheel commands -> signed duties over the deadband -> ramp -> bridge.
    const vne::lab::WheelDuty duty = g_drive.update(twist);
    g_left.drive(duty.left);
    g_right.drive(duty.right);

    // 5 Hz while the wheels are commanded still (idle, arming, blocked), 1 Hz while they are told to move.
    const bool is_moving = twist.v != 0.0f || twist.w != 0.0f;
    g_lamp.setPattern(is_moving ? Pattern::eHeartbeat : Pattern::eStop);
    g_lamp.update(now_ms);

    // 1 only where the guard runs: in FREE nothing holds forward, so a stale range is not a hold there.
    long state = (g_modes.isGuardOn() && (g_guard.isBlocked() || !is_range_fresh)) ? 1 : 0;
    if (g_modes.mode() == CarMode::eScript) {
        state = g_player.row();
    } else if (is_avoiding) {
        state = static_cast<long>(g_avoid.state());
    } else if (g_modes.mode() == CarMode::eLine && !g_modes.isArming()) {
        state = g_follower.isSearching() ? 1 : 0;
    }
    vne::lab::TelemetryLine line(Serial);
    line.add(F("t_ms"), static_cast<long>(now_ms)).add(F("md"), static_cast<long>(g_modes.mode()));
    line.add(F("arm"), static_cast<long>(g_modes.isArming() ? 1 : 0)).add(F("st"), state);
    line.add(F("v"), twist.v, 2).add(F("w"), twist.w, 2).add(F("mm"), range_mm).add(F("ln"), line_code);
    line.add(F("ir"), g_last_ir_command);
    line.add(F("l"), static_cast<long>(duty.left)).add(F("r"), static_cast<long>(duty.right));
    line.end();
}
