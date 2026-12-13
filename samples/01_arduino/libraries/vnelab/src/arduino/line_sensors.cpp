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

#include "arduino/line_sensors.h"

#include <Arduino.h>

namespace vne {
namespace lab {

LineSensors::LineSensors(uint8_t left_pin, uint8_t middle_pin, uint8_t right_pin, bool is_line_high) noexcept
    : left_pin_(left_pin)
    , middle_pin_(middle_pin)
    , right_pin_(right_pin)
    , is_line_high_(is_line_high) {}

void LineSensors::begin() noexcept {
    pinMode(left_pin_, INPUT);
    pinMode(middle_pin_, INPUT);
    pinMode(right_pin_, INPUT);
}

LineBits LineSensors::read() const noexcept {
    const int line_level = is_line_high_ ? HIGH : LOW;
    return {digitalRead(left_pin_) == line_level,
            digitalRead(middle_pin_) == line_level,
            digitalRead(right_pin_) == line_level};
}

}  // namespace lab
}  // namespace vne
