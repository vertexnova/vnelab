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

// 08_dc_motor_hbridge: one DC motor on an L298N, run forward, brake, reverse, brake, under the latched estop of 06.
// The Uno also samples the motor pack's voltage, to catch the sag when the motor pulls current.
//
//   t_ms:12340,st:0,es:0,rs:0,ed:0,ph:0,d1:1,d2:0,en:160,bt:0,lo:610,av:612
//
// t_ms the board's millis(): the clock vnelab-plot and vnelab-diagnose time the run by
// st   0 ARMED, 1 STOP (latched)
// es   1 while the estop contact is open (active)
// rs   1 while reset is held (debounced)
// ed   how many estop activations the interrupt counted, bounces included
// ph   0 forward, 1 brake, 2 reverse, 3 brake, 4 idle (armed, motor released, waiting for D4), 5 stopped
// d1   level of IN1 (D7) as read back from the pin
// d2   level of IN2 (D8) as read back from the pin
// en   the duty written to ENA (D5), 0 to 255
// bt   1 while the start button D4 is held (debounced)
// lo   lowest ADC count of the pack divider on A1 in this 20 ms window
// av   mean ADC count of the same samples. Volts at the pack = count * 2 * (Uno 5 V) / 1023
//
// Circuit (Uno unplugged and pack disconnected while wiring):
//   motor pack   + -> L298N 12V terminal, - -> L298N GND terminal. The Uno 5V pin never feeds the motor.
//   common       L298N GND -> Uno GND
//   motor        L298N OUT1 and OUT2
//   bridge       ENA <- D5 (the jumper cap on ENA removed), IN1 <- D7, IN2 <- D8, ENB <- D6 (held low, cap removed)
//   capacitor    100 uF across the 12V and GND terminals, long leg to +
//   divider      10k from the pack + to a node, 10k from the node to GND, node -> A1 (the pack must stay under 9 V)
//   estop        COM -> GND, NC -> D2 (as in 06). reset A3 -> GND. start button D4 -> GND (as in 01). lamp on A2.
//
// Release and brake are different. Release is the enable off: nothing drives and the shaft turns freely. Brake is
// both inputs high with the enable on: the motor's own terminals are shorted and it stops fast.
// A reset only re-arms. The motor stays released until the D4 button starts the cycle.
// There is no command timeout: the cycle runs on this board, so there is no host to go quiet.
// The timeout arrives with a host, in 02_raspberry_pi/04.

#include <vnelab.h>

namespace pins = vne::lab::pins;  // The track pin map in ../README.md.

constexpr bool kEstopNormallyClosed = true;
constexpr unsigned long kRateHz = 50;
constexpr unsigned long kDebounceMs = 20;
constexpr unsigned long kResetHoldMs = 1000;

// The cycle, in whole numbers.
constexpr unsigned long kPhaseMs = 1500;
constexpr int kRunPwm = 160;     // About 63 percent duty. Not 255: the first run should be gentle.
constexpr int kRampStepPwm = 8;  // Per tick: 0 to 160 in 0.4 s, so the start does not slam the supply.
constexpr int kBrakePwm = 255;   // A brake needs the enable fully on.
static_assert(kRampStepPwm > 0, "the speed must be able to change");
static_assert(kRunPwm > 0 && kRunPwm <= 255, "analogWrite takes 0 to 255");

// What the `ph` channel means. The four run phases go in order and wrap; forward and reverse never touch.
enum class Phase : uint8_t {
    eForward = 0,
    eBrakeAfterForward = 1,
    eReverse = 2,
    eBrakeAfterReverse = 3,
    eIdle = 4,
    eStopped = 5,
};
constexpr uint8_t kRunPhaseCount = 4;

// The estop interrupt calls pins::motorPinsLow(): the enables go first, so the bridge stops driving before anything
// else changes. digitalWrite() on D5 also disconnects the PWM from the pin.
vne::lab::Estop g_estop(pins::kEstop, kEstopNormallyClosed, kResetHoldMs, pins::motorPinsLow);
vne::lab::Button g_reset(pins::kReset, kDebounceMs);
vne::lab::Button g_start(pins::kButton, kDebounceMs);
vne::lab::StatusLamp g_lamp(pins::kLamp);
vne::lab::RateLoop g_rate(kRateHz);
vne::lab::SupplyMonitor g_supply(pins::kProbe);  // The pack divider on A1.
// Motor A. ENA on D5 is PWM on Timer0: it shares the timer with millis(), so its rate stays as it is. Release and
// brake, and the enable off before a change of direction, are in libraries/vnelab/src/arduino/hbridge_motor.h.
vne::lab::HBridgeMotor g_motor(pins::kMotorAEnable, pins::kMotorAIn1, pins::kMotorAIn2);

Phase g_phase = Phase::eIdle;
unsigned long g_phase_start_ms = 0;
int g_pwm = 0;               // The duty written to ENA.
bool g_was_latched = false;  // The stop was latched on the previous tick.

Phase nextRunPhase(Phase phase) {
    return static_cast<Phase>((static_cast<uint8_t>(phase) + 1) % kRunPhaseCount);
}

// One tick of the cycle, with interrupts off and the stop not latched.
void stepCycle(unsigned long now_ms, bool has_start_press) {
    if (g_phase == Phase::eIdle) {
        // A start counts only on the tick after the re-arm: a reset alone never moves the motor.
        if (has_start_press && !g_was_latched) {
            g_phase = Phase::eForward;
            g_phase_start_ms = now_ms;
            g_pwm = 0;
        }
    } else if (now_ms - g_phase_start_ms >= kPhaseMs) {
        g_phase = nextRunPhase(g_phase);
        g_phase_start_ms = now_ms;
        g_pwm = 0;  // A fresh run phase starts from zero: never from the brake's 255.
    }

    switch (g_phase) {
        case Phase::eForward:
            g_pwm = vne::lab::rampToward(g_pwm, kRunPwm, kRampStepPwm);
            g_motor.forward(g_pwm);
            break;
        case Phase::eReverse:
            g_pwm = vne::lab::rampToward(g_pwm, kRunPwm, kRampStepPwm);
            g_motor.reverse(g_pwm);
            break;
        case Phase::eBrakeAfterForward:
        case Phase::eBrakeAfterReverse:
            g_pwm = kBrakePwm;
            g_motor.brake();
            break;
        default:
            g_pwm = 0;
            g_motor.release();
            break;
    }
}

// Runs once after power-on or reset.
void setup() {
    // Outputs first, in a safe state, then the inputs.
    pins::motorPinsBegin();
    g_motor.begin();
    g_lamp.begin();
    g_reset.begin();
    g_start.begin();
    g_estop.begin();
    Serial.begin(115200);
    g_rate.begin(micros());
}

// Runs forever after setup(). The stop does not depend on anything below: the interrupt has already acted.
void loop() {
    if (!g_rate.tryTick(micros())) {
        g_supply.sample();  // Between ticks, watch the pack as fast as the ADC allows.
        return;
    }
    const unsigned long now_ms = millis();
    const vne::lab::MinMeanWindow::Window supply = g_supply.take();

    g_reset.update(now_ms);
    g_start.update(now_ms);
    g_estop.update(now_ms, g_reset.isPressed());

    // Check the latch and drive the bridge with interrupts off: a stop that lands in between would be undone.
    noInterrupts();
    const vne::lab::Estop::Snapshot stop = g_estop.snapshot();
    if (stop.is_latched) {
        g_phase = Phase::eIdle;  // After a re-arm the motor waits for D4.
        g_pwm = 0;
    } else {
        stepCycle(now_ms, g_start.hasPressEdge());
    }
    g_was_latched = stop.is_latched;
    const Phase phase = stop.is_latched ? Phase::eStopped : g_phase;
    const bool is_in1_high = g_motor.isIn1High();
    const bool is_in2_high = g_motor.isIn2High();
    const int duty = g_pwm;
    interrupts();

    g_lamp.setPattern(stop.is_latched ? vne::lab::StatusLamp::Pattern::eStop
                                      : vne::lab::StatusLamp::Pattern::eHeartbeat);
    g_lamp.update(now_ms);

    vne::lab::TelemetryLine line(Serial);
    line.add(F("t_ms"), static_cast<long>(now_ms)).add(F("st"), stop.is_latched ? 1L : 0L);
    line.add(F("es"), stop.is_active ? 1L : 0L).add(F("rs"), g_reset.isPressed() ? 1L : 0L);
    line.add(F("ed"), static_cast<long>(stop.edges)).add(F("ph"), static_cast<long>(phase));
    line.add(F("d1"), is_in1_high ? 1L : 0L).add(F("d2"), is_in2_high ? 1L : 0L).add(F("en"), static_cast<long>(duty));
    line.add(F("bt"), g_start.isPressed() ? 1L : 0L).add(F("lo"), static_cast<long>(supply.low));
    line.add(F("av"), static_cast<long>(supply.mean));
    line.end();
}
