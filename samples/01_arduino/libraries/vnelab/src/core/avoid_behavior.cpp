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

#include "core/avoid_behavior.h"

namespace vne {
namespace lab {

namespace {

constexpr long kFarMm = 100000;  // A side with no echo: far enough to win any comparison.
constexpr Twist kStill = {0.0f, 0.0f};

}  // namespace

AvoidBehavior::AvoidBehavior(const AvoidConfig& config) noexcept
    : config_(config)
    , state_(State::eSettle)
    , state_start_ms_(0)
    , right_mm_(0)
    , left_mm_(0)
    , turn_sign_(-1) {}

void AvoidBehavior::start(unsigned long now_ms) noexcept {
    right_mm_ = 0;
    left_mm_ = 0;
    turn_sign_ = -1;
    enter(State::eSettle, now_ms);
}

void AvoidBehavior::enter(State next, unsigned long now_ms) noexcept {
    state_ = next;
    state_start_ms_ = now_ms;
}

Twist AvoidBehavior::update(long range_mm, unsigned long now_ms) noexcept {
    const unsigned long elapsed_ms = now_ms - state_start_ms_;
    switch (state_) {
        case State::eCruise:
            if (range_mm > 0 && range_mm < config_.trigger_mm) {
                enter(State::eHalt, now_ms);
                return kStill;
            }
            return {config_.cruise_v, 0.0f};

        case State::eHalt:
            if (elapsed_ms >= config_.halt_ms) {
                enter(State::eLookRight, now_ms);
            }
            return kStill;

        case State::eLookRight:
            if (elapsed_ms >= config_.settle_ms) {
                right_mm_ = range_mm;
                enter(State::eLookLeft, now_ms);
            }
            return kStill;

        case State::eLookLeft:
            if (elapsed_ms >= config_.settle_ms) {
                left_mm_ = range_mm;
                enter(State::eDecide, now_ms);
            }
            return kStill;

        case State::eDecide: {
            const long right = right_mm_ > 0 ? right_mm_ : kFarMm;
            const long left = left_mm_ > 0 ? left_mm_ : kFarMm;
            turn_sign_ = left > right ? 1 : -1;  // A tie turns right.
            const bool is_boxed_in = right < config_.trigger_mm && left < config_.trigger_mm;
            enter(is_boxed_in ? State::eBackUp : State::eTurn, now_ms);
            return kStill;
        }

        case State::eBackUp:
            if (elapsed_ms >= config_.back_ms) {
                enter(State::eTurn, now_ms);
                return kStill;
            }
            return {-config_.back_v, 0.0f};

        case State::eTurn:
            if (elapsed_ms >= config_.turn_ms) {
                enter(State::eSettle, now_ms);
                return kStill;
            }
            return {0.0f, static_cast<float>(turn_sign_) * config_.turn_w};

        case State::eSettle:
        default:
            if (elapsed_ms >= config_.settle_ms) {
                enter(State::eCruise, now_ms);
            }
            return kStill;
    }
}

Look AvoidBehavior::look() const noexcept {
    if (state_ == State::eLookRight) {
        return Look::eRight;
    }
    if (state_ == State::eLookLeft) {
        return Look::eLeft;
    }
    return Look::eAhead;
}

AvoidBehavior::State AvoidBehavior::state() const noexcept {
    return state_;
}

}  // namespace lab
}  // namespace vne
