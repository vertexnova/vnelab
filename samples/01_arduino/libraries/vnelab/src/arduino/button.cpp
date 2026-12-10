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

#include "arduino/button.h"

namespace vne {
namespace lab {

Button::Button(uint8_t pin, unsigned long debounce_ms) noexcept
    : pin_{pin}
    , debouncer_{debounce_ms} {}

void Button::begin() noexcept {
    pinMode(pin_, INPUT_PULLUP);
    debouncer_.reset(millis(), digitalRead(pin_) == LOW);
}

void Button::update(unsigned long now_ms) noexcept {
    debouncer_.update(now_ms, digitalRead(pin_) == LOW);
}

}  // namespace lab
}  // namespace vne
