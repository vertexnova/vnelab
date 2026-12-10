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
 * @file min_mean_window.h
 * @brief The lowest and the mean of the samples since the last take(): how deep a supply dipped, and where it sat.
 *
 * Plain C++11, no Arduino. vne::lab::SupplyMonitor feeds it from analogRead().
 *
 * Born in samples/01_arduino/07_servo.
 */

#include <stdint.h>

namespace vne {
namespace lab {

/** @brief Accumulates samples (ADC counts, 0 to 1023) and hands back their lowest and mean. */
class MinMeanWindow {
   public:
    /** @brief One closed window. */
    struct Window {
        int low;   ///< The lowest sample: the deepest dip.
        int mean;  ///< The mean of the samples, rounded down.
    };

    /** @brief Add one sample. */
    void add(int counts) noexcept;

    /** @brief True when no sample has been added since the last take(). */
    bool isEmpty() const noexcept { return count_ == 0; }

    /**
     * @brief Close the window and start the next one.
     * @return The lowest and mean sample. An empty window gives {1023, 0}: add a sample first.
     */
    Window take() noexcept;

   private:
    int low_{1023};
    unsigned long sum_{0};
    unsigned int count_{0};
};

}  // namespace lab
}  // namespace vne
