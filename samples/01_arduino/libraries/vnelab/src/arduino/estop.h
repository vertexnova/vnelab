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
 * @file estop.h
 * @brief A latched stop on an interrupt pin, cleared only by a deliberate reset.
 *
 * The rule:
 * - An activation latches the stop. make_safe() runs first, from the interrupt.
 * - Releasing the estop does not clear it.
 * - Clearing needs the estop released and reset held for the hold time. A new activation restarts the hold, even
 *   one too short for loop() to see: the interrupt counts every activation.
 *
 * Born in samples/01_arduino/06_estop_lcd. It graduated here when 07_servo needed the same stop.
 */

#include <Arduino.h>

namespace vne {
namespace lab {

/**
 * @brief Latched emergency stop on D2 or D3.
 *
 * @code
 * void makeSafe() { ...drive every output to its safe state... }
 * vne::lab::Estop g_estop(2, true, 1000, makeSafe);  // D2, normally closed, 1000 ms reset hold
 * g_estop.begin();                                   // in setup(), after the outputs are outputs
 * g_estop.update(millis(), g_reset.isPressed());     // once per tick in loop()
 * @endcode
 *
 * One Estop per sketch: attachInterrupt() takes a plain function, so the object is found through a static pointer.
 * The pin is never made an OUTPUT.
 *
 * @warning make_safe() runs inside an interrupt: keep it short, with no delay(), I2C or Serial. Code that drives an
 * actuator from loop() checks isLatched() with interrupts off, or a stop that lands between the check and the
 * write is undone.
 */
class Estop {
   public:
    /** @brief Drives every output to its safe state. Called from the interrupt. */
    using SafeFunction = void (*)();

    /** @brief One consistent look at the stop, taken with interrupts off. */
    struct Snapshot {
        bool is_latched;      ///< The stop is latched.
        bool is_active;       ///< The estop as update() last saw it.
        unsigned long stops;  ///< Changes from armed into stopped since begin().
        unsigned long edges;  ///< Activations seen, including ones that arrived while already stopped.
    };

    /**
     * @brief Create the stop. Nothing is touched until begin().
     * @param pin An interrupt pin: D2 or D3 on the Uno.
     * @param is_normally_closed true for a contact closed to GND while armed (a broken wire then reads as a stop),
     *        false for a normally-open button to GND.
     * @param reset_hold_ms How long reset must be held, with the estop released, to clear the stop.
     * @param make_safe The function that makes every output safe.
     */
    Estop(uint8_t pin, bool is_normally_closed, unsigned long reset_hold_ms, SafeFunction make_safe) noexcept;

    /** @brief Set the pull-up, attach the interrupt, and latch at once if the estop is already active. */
    void begin() noexcept;

    /**
     * @brief The loop half: catch a level the interrupt missed, and clear the stop after a held reset.
     * @param now_ms millis() for this tick.
     * @param is_reset_pressed The debounced reset level. Call update() once per tick.
     */
    void update(unsigned long now_ms, bool is_reset_pressed) noexcept;

    /** @brief True while the stop is latched. */
    bool isLatched() const noexcept { return is_latched_; }

    /** @return The state, read with interrupts off. */
    Snapshot snapshot() const noexcept;

   private:
    static void onInterrupt() noexcept;
    bool readActive() const noexcept;
    void trip() noexcept;  // Interrupts must be off.

    static Estop* s_instance_;

    uint8_t pin_{0};
    bool is_normally_closed_{true};
    unsigned long reset_hold_ms_{0};
    SafeFunction make_safe_{nullptr};
    volatile bool is_latched_{false};
    volatile unsigned long stops_{0};
    volatile unsigned long edges_{0};
    bool is_active_{false};
    bool is_holding_{false};
    unsigned long hold_start_ms_{0};
    unsigned long seen_edges_{0};
};

}  // namespace lab
}  // namespace vne
