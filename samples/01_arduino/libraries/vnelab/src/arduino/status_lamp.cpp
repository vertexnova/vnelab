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

#include "arduino/status_lamp.h"

namespace vne {
namespace lab {

namespace {

// Half of a period: on for this long, then off for this long.
constexpr unsigned long kHeartbeatHalfMs = 500;  // 1 Hz.
constexpr unsigned long kStopHalfMs = 100;       // 5 Hz.

unsigned long halfPeriodMs(StatusLamp::Pattern pattern) noexcept {
    return pattern == StatusLamp::Pattern::eStop ? kStopHalfMs : kHeartbeatHalfMs;
}

}  // namespace

StatusLamp::StatusLamp(uint8_t pin) noexcept
    : pin_{pin} {}

void StatusLamp::begin() noexcept {
    pinMode(pin_, OUTPUT);
    digitalWrite(pin_, LOW);
    is_on_ = false;
    is_started_ = false;
    pattern_ = Pattern::eHeartbeat;
}

void StatusLamp::setPattern(Pattern pattern) noexcept {
    if (pattern == pattern_ && is_started_) {
        return;
    }
    pattern_ = pattern;
    is_started_ = false;  // The next update() restarts the phase with the lamp on.
}

void StatusLamp::update(unsigned long now_ms) noexcept {
    if (!is_started_) {
        is_started_ = true;
        is_on_ = true;
        toggled_ms_ = now_ms;
        digitalWrite(pin_, HIGH);
        return;
    }
    if (now_ms - toggled_ms_ >= halfPeriodMs(pattern_)) {
        toggled_ms_ += halfPeriodMs(pattern_);  // Keeps the average rate exact, as in 05.
        is_on_ = !is_on_;
        digitalWrite(pin_, is_on_ ? HIGH : LOW);
    }
}

}  // namespace lab
}  // namespace vne
