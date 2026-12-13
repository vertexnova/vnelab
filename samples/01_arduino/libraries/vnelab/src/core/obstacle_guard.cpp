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

#include "core/obstacle_guard.h"

namespace vne {
namespace lab {

ObstacleGuard::ObstacleGuard(long stop_mm, long clear_mm, float creep_v) noexcept
    : stop_mm_(stop_mm)
    , clear_mm_(clear_mm < stop_mm ? stop_mm : clear_mm)
    , creep_v_(creep_v)
    , is_blocked_(false) {}

Twist ObstacleGuard::limit(const Twist& command, long range_mm) noexcept {
    const bool has_echo = range_mm > 0;
    if (has_echo) {
        if (range_mm < stop_mm_) {
            is_blocked_ = true;
        } else if (range_mm > clear_mm_) {
            is_blocked_ = false;
        }
    }

    Twist limited = command;
    // `command.v > 0.0f` is false for a value that is not a number, which the mixer then treats as still.
    if (command.v > 0.0f) {
        if (is_blocked_) {
            limited.v = 0.0f;
        } else if (!has_echo && command.v > creep_v_) {
            limited.v = creep_v_;
        }
    }
    return limited;
}

bool ObstacleGuard::isBlocked() const noexcept {
    return is_blocked_;
}

void ObstacleGuard::reset() noexcept {
    is_blocked_ = false;
}

}  // namespace lab
}  // namespace vne
