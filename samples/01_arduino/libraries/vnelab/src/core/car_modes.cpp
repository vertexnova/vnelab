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

#include "core/car_modes.h"

namespace vne {
namespace lab {

namespace {

constexpr uint8_t kLevelMinTenths = 3;
constexpr uint8_t kLevelMaxTenths = 10;
constexpr uint8_t kLevelStartTenths = 4;

bool isManual(CarMode mode) noexcept {
    return mode == CarMode::eFree || mode == CarMode::eGuarded;
}

}  // namespace

CarModeMachine::CarModeMachine(unsigned long arm_ms) noexcept
    : arm_ms_(arm_ms)
    , arm_start_ms_(0)
    , mode_(CarMode::eIdle)
    , script_(0)
    , level_tenths_(kLevelStartTenths)
    , is_arming_(false)
    , is_manual_guarded_(true) {}  // Manual driving starts with the guard on.

bool CarModeMachine::handle(CarCommand command, uint8_t script, unsigned long now_ms) noexcept {
    switch (command) {
        case CarCommand::eStop:
            mode_ = CarMode::eIdle;
            is_arming_ = false;
            return true;

        case CarCommand::eForward:
        case CarCommand::eBack:
        case CarCommand::eLeft:
        case CarCommand::eRight: {
            // Manual always wins, from any mode and during arming.
            const CarMode target = is_manual_guarded_ ? CarMode::eGuarded : CarMode::eFree;
            if (mode_ == target && !is_arming_) {
                return false;
            }
            mode_ = target;
            is_arming_ = false;
            return true;
        }

        case CarCommand::eToggleGuard:
            is_manual_guarded_ = !is_manual_guarded_;
            if (isManual(mode_)) {
                mode_ = is_manual_guarded_ ? CarMode::eGuarded : CarMode::eFree;
                return true;
            }
            return false;  // Only the choice for the next arrow changes.

        case CarCommand::eSlower:
            if (level_tenths_ > kLevelMinTenths) {
                --level_tenths_;
            }
            return false;

        case CarCommand::eFaster:
            if (level_tenths_ < kLevelMaxTenths) {
                ++level_tenths_;
            }
            return false;

        case CarCommand::eLine:
        case CarCommand::eAvoid:
        case CarCommand::eScript:
            mode_ = command == CarCommand::eLine    ? CarMode::eLine
                    : command == CarCommand::eAvoid ? CarMode::eAvoid
                                                    : CarMode::eScript;
            script_ = command == CarCommand::eScript ? script : 0;
            is_arming_ = true;
            arm_start_ms_ = now_ms;
            return true;

        case CarCommand::eNone:
        default:
            return false;
    }
}

bool CarModeMachine::update(unsigned long now_ms) noexcept {
    if (is_arming_ && now_ms - arm_start_ms_ >= arm_ms_) {
        is_arming_ = false;
        return true;
    }
    return false;
}

bool CarModeMachine::finish() noexcept {
    if (mode_ == CarMode::eIdle) {
        return false;
    }
    mode_ = CarMode::eIdle;
    is_arming_ = false;
    return true;
}

CarMode CarModeMachine::mode() const noexcept {
    return mode_;
}

bool CarModeMachine::isArming() const noexcept {
    return is_arming_;
}

uint8_t CarModeMachine::script() const noexcept {
    return script_;
}

bool CarModeMachine::isGuardOn() const noexcept {
    return mode_ != CarMode::eFree;
}

float CarModeMachine::speedLevel() const noexcept {
    return static_cast<float>(level_tenths_) / 10.0f;
}

}  // namespace lab
}  // namespace vne
