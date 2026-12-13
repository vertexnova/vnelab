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

#include "core/pid.h"

namespace vne {
namespace lab {

namespace {

float clampTo(float x, float limit) noexcept {
    if (x > limit) {
        return limit;
    }
    if (x < -limit) {
        return -limit;
    }
    return x;
}

}  // namespace

Pid::Pid(float kp, float ki, float kd, float output_limit, float integral_limit) noexcept
    : kp_(kp)
    , ki_(ki)
    , kd_(kd)
    , output_limit_(output_limit)
    , integral_limit_(integral_limit)
    , integral_(0.0f)
    , last_error_(0.0f)
    , has_last_(false) {}

float Pid::update(float error, float dt_s) noexcept {
    if (error != error) {
        error = 0.0f;  // Not a number: no error rather than a poisoned integral.
    }
    float output = kp_ * error;
    if (dt_s > 0.0f) {
        integral_ = clampTo(integral_ + error * dt_s, integral_limit_);
        output += ki_ * integral_;
        if (has_last_) {
            output += kd_ * (error - last_error_) / dt_s;
        }
        last_error_ = error;
        has_last_ = true;
    }
    return clampTo(output, output_limit_);
}

void Pid::reset() noexcept {
    integral_ = 0.0f;
    last_error_ = 0.0f;
    has_last_ = false;
}

}  // namespace lab
}  // namespace vne
