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
 * @file line_sensors.h
 * @brief Three digital line sensors (left, middle, right) read as "on the line" bits.
 *
 * The ELEGOO line module compares each reflectance sensor against a trimmer and pulls its output LOW over a dark line
 * (the red LED on the module lights), so on the car `is_line_high` is false. Turn the trimmer until each LED lights
 * over the tape and goes out over the floor.
 */

#include <stdint.h>

namespace vne {
namespace lab {

/** @brief Which sensors see the line. */
struct LineBits {
    bool left;
    bool middle;
    bool right;
};

class LineSensors {
   public:
    /** @param is_line_high true if a sensor's pin reads HIGH over the line, false (the ELEGOO module) for LOW. */
    LineSensors(uint8_t left_pin, uint8_t middle_pin, uint8_t right_pin, bool is_line_high) noexcept;

    /** @brief Make the three pins inputs. The module drives them, so no pull-up. */
    void begin() noexcept;

    LineBits read() const noexcept;

   private:
    uint8_t left_pin_;
    uint8_t middle_pin_;
    uint8_t right_pin_;
    bool is_line_high_;
};

}  // namespace lab
}  // namespace vne
