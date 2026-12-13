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

#include "core/line_follower.h"

namespace vne {
namespace lab {

namespace {

// The integral may build up to a quarter of a turn limit: a line that stays to one side is a curve, not a drift.
constexpr float kIntegralShare = 0.25f;

float magnitude(float x) noexcept {
    return x < 0.0f ? -x : x;
}

}  // namespace

float linePosition(bool left, bool middle, bool right, float last) noexcept {
    if (left && right) {
        return 0.0f;  // All three, or the middle missing: a wide mark or a crossing.
    }
    if (left) {
        return middle ? -0.5f : -1.0f;
    }
    if (right) {
        return middle ? 0.5f : 1.0f;
    }
    if (middle) {
        return 0.0f;
    }
    if (last < 0.0f) {
        return -1.0f;
    }
    return last > 0.0f ? 1.0f : 0.0f;
}

LineFollower::LineFollower(const LineConfig& config) noexcept
    : config_(config)
    , pid_(config.kp, config.ki, config.kd, config.turn_limit, config.turn_limit * kIntegralShare)
    , position_(0.0f)
    , last_seen_ms_(0)
    , is_lost_(false)
    , is_searching_(false) {}

void LineFollower::reset(unsigned long now_ms) noexcept {
    pid_.reset();
    position_ = 0.0f;
    last_seen_ms_ = now_ms;
    is_lost_ = false;
    is_searching_ = false;
}

Twist LineFollower::update(bool left, bool middle, bool right, float dt_s, unsigned long now_ms) noexcept {
    const bool is_on_line = left || middle || right;
    position_ = linePosition(left, middle, right, position_);
    is_searching_ = !is_on_line;
    if (is_on_line) {
        last_seen_ms_ = now_ms;
    }
    is_lost_ = !is_on_line && now_ms - last_seen_ms_ >= config_.lost_ms;
    if (is_lost_) {
        pid_.reset();
        return {0.0f, 0.0f};
    }

    // Position -1 is a line on the left, where the car should turn left (w positive), so w is minus the Pid output.
    const float w = -pid_.update(position_, dt_s);
    const float v = config_.cruise_v * (1.0f - config_.slow * magnitude(position_));
    return {v, w};
}

bool LineFollower::isLost() const noexcept {
    return is_lost_;
}

bool LineFollower::isSearching() const noexcept {
    return is_searching_;
}

float LineFollower::position() const noexcept {
    return position_;
}

}  // namespace lab
}  // namespace vne
