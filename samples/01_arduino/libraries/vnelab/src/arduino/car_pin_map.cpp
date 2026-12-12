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

#include "arduino/car_pin_map.h"

namespace vne {
namespace lab {
namespace car_pins {

void motorPinsBegin() noexcept {
    // An index loop on purpose: avr-gcc folds it into six constant writes; a range-for keeps the
    // array in RAM (6 bytes on a 2 KB part).
    for (uint8_t i = 0; i < kMotorPinCount; ++i) {  // NOLINT(modernize-loop-convert)
        pinMode(kMotorPins[i], OUTPUT);
    }
    motorPinsLow();
}

void motorPinsLow() noexcept {
    // digitalWrite() on a PWM pin also disconnects the PWM from it. Index loop: see motorPinsBegin().
    for (uint8_t i = 0; i < kMotorPinCount; ++i) {  // NOLINT(modernize-loop-convert)
        digitalWrite(kMotorPins[i], LOW);
    }
}

}  // namespace car_pins
}  // namespace lab
}  // namespace vne
