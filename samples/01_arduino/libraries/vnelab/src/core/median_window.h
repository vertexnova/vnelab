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
 * @file median_window.h
 * @brief The median of the valid readings among the last 5, where 0 means "no reading".
 *
 * A median throws away a single wild reading that a mean would smear into the answer. The price is lag: a real step
 * shows only after 3 of the 5 readings agree.
 *
 * Plain C++11, no Arduino. vne::lab::RangeSensor feeds it echo times.
 *
 * Born in samples/01_arduino/09_ultrasonic.
 */

#include <stdint.h>

namespace vne {
namespace lab {

/** @brief A ring of the last kWindow readings and their median. */
class MedianWindow {
   public:
    static constexpr uint8_t kWindow = 5;    ///< Readings kept.
    static constexpr uint8_t kMinValid = 3;  ///< Fewer valid readings than this give no median.

    /** @brief Add one reading, replacing the oldest. 0 means no reading. */
    void push(unsigned int value) noexcept;

    /**
     * @return The median of the valid readings, or 0 when fewer than kMinValid are valid. With an even count it is
     *         the lower middle one, so the answer is always a reading that was pushed.
     */
    unsigned int median() const noexcept;

   private:
    unsigned int ring_[kWindow]{};  // All 0 at the start: no readings.
    uint8_t next_{0};               // Where the next reading goes.
};

}  // namespace lab
}  // namespace vne
