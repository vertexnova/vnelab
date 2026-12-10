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

#include "arduino/estop.h"

namespace vne {
namespace lab {

Estop* Estop::s_instance_ = nullptr;

Estop::Estop(uint8_t pin, bool is_normally_closed, unsigned long reset_hold_ms, SafeFunction make_safe) noexcept
    : pin_{pin}
    , is_normally_closed_{is_normally_closed}
    , reset_hold_ms_{reset_hold_ms}
    , make_safe_{make_safe} {}

void Estop::begin() noexcept {
    s_instance_ = this;
    pinMode(pin_, INPUT_PULLUP);
    attachInterrupt(digitalPinToInterrupt(pin_), onInterrupt, is_normally_closed_ ? RISING : FALLING);
    // An estop that is already active at power-up gives no edge, so look at the level too.
    const uint8_t sreg = SREG;
    cli();
    is_active_ = readActive();
    if (is_active_) {
        trip();
    }
    SREG = sreg;
}

void Estop::update(unsigned long now_ms, bool is_reset_pressed) noexcept {
    uint8_t sreg = SREG;
    cli();
    is_active_ = readActive();
    if (is_active_ && !is_latched_) {
        trip();  // Backstop: the interrupt missed it, or the contact opened while interrupts were off.
    }
    const bool is_latched = is_latched_;
    const unsigned long edges = edges_;
    SREG = sreg;

    if (edges != seen_edges_) {
        seen_edges_ = edges;
        is_holding_ = false;  // A new activation, however short, starts the hold again.
    }

    // The hold counts only while the stop is latched, the estop is released and reset is down.
    if (!(is_latched && !is_active_ && is_reset_pressed)) {
        is_holding_ = false;
        return;
    }
    if (!is_holding_) {
        is_holding_ = true;
        hold_start_ms_ = now_ms;
    }
    if (now_ms - hold_start_ms_ < reset_hold_ms_) {
        return;
    }
    sreg = SREG;
    cli();
    // The estop may have acted since the look above. Check once more with interrupts off.
    if (readActive()) {
        is_active_ = true;
    } else if (edges_ == edges) {
        is_latched_ = false;
    }
    SREG = sreg;
    is_holding_ = false;
}

Estop::Snapshot Estop::snapshot() const noexcept {
    const uint8_t sreg = SREG;
    cli();
    const Snapshot now = {is_latched_, is_active_, stops_, edges_};
    SREG = sreg;
    return now;
}

void Estop::onInterrupt() noexcept {
    if (s_instance_ != nullptr) {
        s_instance_->trip();
    }
}

bool Estop::readActive() const noexcept {
    return digitalRead(pin_) == (is_normally_closed_ ? HIGH : LOW);
}

void Estop::trip() noexcept {
    if (make_safe_ != nullptr) {
        make_safe_();  // The outputs first, then the bookkeeping.
    }
    ++edges_;
    if (!is_latched_) {
        ++stops_;
        is_latched_ = true;
    }
}

}  // namespace lab
}  // namespace vne
