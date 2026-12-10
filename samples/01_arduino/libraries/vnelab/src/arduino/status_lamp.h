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
 * @file status_lamp.h
 * @brief The lamp on A2 as a status display: a pattern is a blink rate, and update() never waits.
 *
 * The contract (the library README): 1 Hz means the loop is alive and armed, 5 Hz means STOP is latched. A lamp
 * stuck on or off means the loop is hung or the board has no power, because only a running loop can toggle it.
 *
 * Born in samples/01_arduino/00_blink and 05_fixed_rate_loop. It graduated here when 06_estop_lcd needed a second
 * pattern.
 */

#include <Arduino.h>

namespace vne {
namespace lab {

/** @brief A heartbeat lamp with a stop pattern. */
class StatusLamp {
   public:
    /** @brief The blink patterns of the lamp contract. */
    enum class Pattern : uint8_t {
        eHeartbeat = 0,  ///< 1 Hz: loop alive, armed.
        eStop = 1,       ///< 5 Hz: STOP latched.
    };

    /** @brief Create the lamp. The pin is not touched until begin(). */
    explicit StatusLamp(uint8_t pin) noexcept;

    /** @brief Make the pin an output, driven low, and start the heartbeat. */
    void begin() noexcept;

    /**
     * @brief Change the pattern. A new pattern starts with the lamp on, so a change shows at once. Setting the
     * pattern that is already running changes nothing.
     */
    void setPattern(Pattern pattern) noexcept;

    /** @brief Toggle the lamp when half a period has passed. Call it every pass of loop(). */
    void update(unsigned long now_ms) noexcept;

    /** @return The pattern that is running. */
    Pattern pattern() const noexcept { return pattern_; }

   private:
    uint8_t pin_{0};
    Pattern pattern_{Pattern::eHeartbeat};
    bool is_on_{false};
    bool is_started_{false};
    unsigned long toggled_ms_{0};
};

}  // namespace lab
}  // namespace vne
