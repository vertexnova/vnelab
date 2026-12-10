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
 * @file supply_monitor.h
 * @brief Watch an actuator supply through a divider: the lowest and the mean ADC count over one tick.
 *
 * A servo or a motor pulls current in short bursts, and the supply dips for a few milliseconds. One analogRead() per
 * tick would miss most dips, so the sketch samples between ticks as fast as the ADC allows and takes the window at
 * the tick. The arithmetic is vne::lab::MinMeanWindow.
 *
 * Born in samples/01_arduino/07_servo. It graduated here when 08_dc_motor_hbridge watched the motor pack the same way.
 */

#include "core/min_mean_window.h"

#include <Arduino.h>

namespace vne {
namespace lab {

/**
 * @brief Lowest and mean ADC count of one pin since the last take().
 *
 * @code
 * vne::lab::SupplyMonitor g_supply(A1);
 * void loop() {
 *     if (!g_rate.tryTick(micros())) { g_supply.sample(); return; }  // between ticks
 *     const vne::lab::MinMeanWindow::Window window = g_supply.take();
 * }
 * @endcode
 */
class SupplyMonitor {
   public:
    /** @brief Watch `pin`. analogRead() needs no pinMode(). */
    explicit SupplyMonitor(uint8_t pin) noexcept;

    /** @brief Take one sample into the window. Call it between ticks. */
    void sample() noexcept;

    /**
     * @brief Close the window and start the next one.
     * @return The lowest and mean count since the last take(). An empty window samples once first.
     */
    MinMeanWindow::Window take() noexcept;

   private:
    uint8_t pin_{0};
    MinMeanWindow window_;
};

}  // namespace lab
}  // namespace vne
