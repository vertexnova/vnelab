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

#include "arduino/hbridge_motor.h"

namespace vne {
namespace lab {

namespace {

constexpr int kMaxPwm = 255;  // analogWrite() takes 0 to 255.

}  // namespace

HBridgeMotor::HBridgeMotor(uint8_t enable_pin, uint8_t in1_pin, uint8_t in2_pin) noexcept
    : enable_pin_{enable_pin}
    , in1_pin_{in1_pin}
    , in2_pin_{in2_pin} {}

void HBridgeMotor::begin() noexcept {
    pinMode(enable_pin_, OUTPUT);
    pinMode(in1_pin_, OUTPUT);
    pinMode(in2_pin_, OUTPUT);
    release();
}

void HBridgeMotor::release() noexcept {
    digitalWrite(enable_pin_, LOW);  // The enable first, so the bridge lets go before the inputs change.
    digitalWrite(in1_pin_, LOW);
    digitalWrite(in2_pin_, LOW);
}

// A change of direction happens with the enable off: after a brake the enable is fully on, and the new direction
// would otherwise get full duty until the ramped duty is written.
void HBridgeMotor::setDirection(uint8_t in1, uint8_t in2) noexcept {
    if (digitalRead(in1_pin_) != in1 || digitalRead(in2_pin_) != in2) {
        digitalWrite(enable_pin_, LOW);
    }
    digitalWrite(in1_pin_, in1);
    digitalWrite(in2_pin_, in2);
}

void HBridgeMotor::forward(int pwm) noexcept {
    setDirection(HIGH, LOW);
    analogWrite(enable_pin_, pwm);
}

void HBridgeMotor::reverse(int pwm) noexcept {
    setDirection(LOW, HIGH);
    analogWrite(enable_pin_, pwm);
}

void HBridgeMotor::drive(int signed_pwm) noexcept {
    // Clamp before the sign split: analogWrite() keeps only the low 8 bits, so 300 would come out as 44.
    if (signed_pwm > kMaxPwm) {
        signed_pwm = kMaxPwm;
    } else if (signed_pwm < -kMaxPwm) {
        signed_pwm = -kMaxPwm;
    }

    if (signed_pwm > 0) {
        forward(signed_pwm);
    } else if (signed_pwm < 0) {
        reverse(-signed_pwm);
    } else {
        release();
    }
}

void HBridgeMotor::brake() noexcept {
    digitalWrite(in1_pin_, HIGH);
    digitalWrite(in2_pin_, HIGH);
    digitalWrite(enable_pin_, HIGH);
}

bool HBridgeMotor::isIn1High() const noexcept {
    return digitalRead(in1_pin_) == HIGH;
}

bool HBridgeMotor::isIn2High() const noexcept {
    return digitalRead(in2_pin_) == HIGH;
}

}  // namespace lab
}  // namespace vne
