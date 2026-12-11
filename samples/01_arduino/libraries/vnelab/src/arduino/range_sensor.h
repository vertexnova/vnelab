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
 * @file range_sensor.h
 * @brief An HC-SR04 ultrasonic range sensor with a median over the last 5 echoes.
 *
 * A 10 us pulse on Trig sends a burst of 40 kHz sound; Echo stays high for the round trip. The filter is
 * vne::lab::MedianWindow and the distance is vne::lab::echoUsToMm(), both in core/.
 *
 * Born in samples/01_arduino/09_ultrasonic. It graduated here for 10_smart_car's obstacle stop.
 */

#include "core/median_window.h"
#include "core/time_of_flight.h"

#include <Arduino.h>

namespace vne {
namespace lab {

/**
 * @brief Ping, filter, convert.
 *
 * @code
 * vne::lab::RangeSensor g_range(12, 13, 30000);  // Trig, Echo, 30 ms timeout
 * g_range.begin();
 * g_range.ping();                                // once per tick, 60 ms or more apart
 * const long mm = vne::lab::echoUsToMm(g_range.medianUs());
 * @endcode
 *
 * @warning ping() waits for the echo with pulseIn(), up to the timeout. That is harmless with nothing to move. With
 * motors, the estop interrupt still acts, but loop() stalls for the wait.
 */
class RangeSensor {
   public:
    /**
     * @brief Create the sensor. The pins are not touched until begin().
     * @param trigger_pin Trig, an output.
     * @param echo_pin Echo, an input.
     * @param echo_timeout_us The longest wait for an echo. 30000 us is about 5 m of round trip.
     */
    RangeSensor(uint8_t trigger_pin, uint8_t echo_pin, unsigned long echo_timeout_us) noexcept;

    /** @brief Trig an output, held low; Echo an input. */
    void begin() noexcept;

    /**
     * @brief Send one ping and wait for its echo.
     * @return The round trip in microseconds, 0 when nothing came back in time. It also goes into the window.
     */
    unsigned int ping() noexcept;

    /** @return The median of the valid echoes among the last 5, or 0 when fewer than 3 are valid. */
    unsigned int medianUs() const noexcept { return window_.median(); }

   private:
    uint8_t trigger_pin_{0};
    uint8_t echo_pin_{0};
    unsigned long echo_timeout_us_{0};
    MedianWindow window_;
};

}  // namespace lab
}  // namespace vne
