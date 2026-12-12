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

}  // namespace lab
}  // namespace vne
