#pragma once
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

/**
 * @file ramp.h
 * @brief One tick of a ramp: move a command toward its target by a limited step.
 *
 * A step to full duty is a current spike that the supply, the wires and the driver all feel. A servo pulse that
 * jumps makes the horn slam. A ramp spreads the change over a few ticks.
 *
 * Plain C++11, no Arduino. Born in samples/01_arduino/07_servo (slew) and 08_dc_motor_hbridge (duty ramp).
 */

#include <stdint.h>

namespace vne {
namespace lab {

/**
 * @brief Move `current` toward `target` by at most `max_step`.
 * @param max_step A positive step per tick.
 * @return `target` when it is within `max_step`, else `current` plus or minus `max_step`.
 */
int rampToward(int current, int target, int max_step) noexcept;

}  // namespace lab
}  // namespace vne
