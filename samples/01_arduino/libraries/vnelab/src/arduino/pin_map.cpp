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

#include "arduino/pin_map.h"

namespace vne {
namespace lab {
namespace pins {

void motorPinsBegin() noexcept {
    for (uint8_t i = 0; i < kMotorPinCount; ++i) {
        pinMode(kMotorPins[i], OUTPUT);
    }
    motorPinsLow();
}

void motorPinsLow() noexcept {
    // digitalWrite() on a PWM pin also disconnects the PWM from it.
    for (uint8_t i = 0; i < kMotorPinCount; ++i) {
        digitalWrite(kMotorPins[i], LOW);
    }
}

}  // namespace pins
}  // namespace lab
}  // namespace vne
