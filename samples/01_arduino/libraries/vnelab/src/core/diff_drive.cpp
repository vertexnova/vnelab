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

#include "core/diff_drive.h"

#include "core/ramp.h"

namespace vne {
namespace lab {

namespace {

// Clamp to -1..1. A value that is not a number fails every comparison and becomes 0, so a bad command stops.
float clampUnit(float x) noexcept {
    if (x >= -1.0f && x <= 1.0f) {
        return x;
    }
    if (x > 1.0f) {
        return 1.0f;
    }
    if (x < -1.0f) {
        return -1.0f;
    }
    return 0.0f;
}

float magnitude(float x) noexcept {
    return x < 0.0f ? -x : x;
}

// A magnitude above 0 to a duty from min_duty to max_duty, rounded.
int liftedDuty(float size, int min_duty, int max_duty) noexcept {
    const float clamped = size > 1.0f ? 1.0f : size;
    const float duty = static_cast<float>(min_duty) + clamped * static_cast<float>(max_duty - min_duty);
    return static_cast<int>(duty + 0.5f);
}

// One ramp step that stops at 0 when the direction changes: from +6 toward -158 the next duty is 0, not -2. So the
// side is released for one tick and its direction pins never flip under a duty.
int rampThroughZero(int current, int target, int max_step) noexcept {
    const bool is_reversal = (current > 0 && target < 0) || (current < 0 && target > 0);
    return rampToward(current, is_reversal ? 0 : target, max_step);
}

}  // namespace

WheelCommand mixDiffDrive(float v, float w) noexcept {
    const float v_clamped = clampUnit(v);
    const float w_clamped = clampUnit(w);
    float left = v_clamped - w_clamped;
    float right = v_clamped + w_clamped;

    const float larger = magnitude(left) > magnitude(right) ? magnitude(left) : magnitude(right);
    if (larger > 1.0f) {
        left /= larger;
        right /= larger;
    }
    return {left, right};
}

int dutyFromCommand(float u, int min_duty, int max_duty) noexcept {
    // Two comparisons rather than u == 0: a command that is not a number fails both and gives 0.
    if (u > 0.0f) {
        return liftedDuty(u, min_duty, max_duty);
    }
    if (u < 0.0f) {
        return -liftedDuty(-u, min_duty, max_duty);
    }
    return 0;
}

DiffDrive::DiffDrive(int min_duty, int max_duty, int ramp_step) noexcept
    : min_duty_(min_duty)
    , max_duty_(max_duty)
    , ramp_step_(ramp_step)
    , duty_{0, 0} {}

WheelDuty DiffDrive::update(const Twist& target) noexcept {
    const WheelCommand wheels = mixDiffDrive(target.v, target.w);
    const int left_target = dutyFromCommand(wheels.left, min_duty_, max_duty_);
    const int right_target = dutyFromCommand(wheels.right, min_duty_, max_duty_);
    duty_.left = rampThroughZero(duty_.left, left_target, ramp_step_);
    duty_.right = rampThroughZero(duty_.right, right_target, ramp_step_);
    return duty_;
}

void DiffDrive::release() noexcept {
    duty_.left = 0;
    duty_.right = 0;
}

WheelDuty DiffDrive::duty() const noexcept {
    return duty_;
}

}  // namespace lab
}  // namespace vne
