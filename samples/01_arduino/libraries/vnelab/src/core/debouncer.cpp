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

#include "core/debouncer.h"

namespace vne {
namespace lab {

Debouncer::Debouncer(unsigned long debounce_ms) noexcept
    : debounce_ms_{debounce_ms} {}

void Debouncer::reset(unsigned long now_ms, bool is_pressed) noexcept {
    is_raw_pressed_ = is_pressed;
    is_stable_pressed_ = is_pressed;
    raw_changed_ms_ = now_ms;
    stable_since_ms_ = now_ms;
    has_press_edge_ = false;
    has_release_edge_ = false;
}

void Debouncer::update(unsigned long now_ms, bool is_pressed) noexcept {
    has_press_edge_ = false;
    has_release_edge_ = false;

    if (is_pressed != is_raw_pressed_) {
        is_raw_pressed_ = is_pressed;
        raw_changed_ms_ = now_ms;
    }

    if (is_raw_pressed_ != is_stable_pressed_ && now_ms - raw_changed_ms_ >= debounce_ms_) {
        is_stable_pressed_ = is_raw_pressed_;
        stable_since_ms_ = now_ms;
        if (is_stable_pressed_) {
            has_press_edge_ = true;
        } else {
            has_release_edge_ = true;
        }
    }
}

}  // namespace lab
}  // namespace vne
