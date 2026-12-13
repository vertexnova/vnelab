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
 * @file car_modes.h
 * @brief The car's top-level state machine: which mode is active, and when it starts and stops.
 *
 * The car is a hierarchical state machine. This is the top level, the only place a mode starts or stops. Each mode
 * runs its own small machine beside it (a script's rows, the avoid behaviour's look and turn steps).
 *
 *   IDLE     nothing moves. The state after reset and after every stop.
 *   GUARDED  manual driving by remote or keys with the obstacle guard on. An arrow enters it after reset.
 *   FREE     the same with no sensor limiting it, chosen with the toggle. The operator watches the car.
 *            The toggle's choice lasts until reset: a stop does not undo it.
 *   LINE, AVOID, SCRIPT  autonomous modes. Each arms for a time with the motors released before it runs.
 *
 * An event is a CarCommand. handle() takes the commands that come from keys and update() the one that comes from time
 * (arming over). They return true when the sketch must run its entry actions: release the motors, reset the new mode's
 * behaviour, point the servo ahead. The sketch runs them in one function for every transition, so none can skip the
 * release. A switch on an enum, rather than a class per state, keeps every transition in one place and costs no RAM.
 *
 * Plain C++11, no Arduino, and no idea what a key or a remote is. Born in samples/01_arduino/10_smart_car.
 */

#include <stdint.h>

namespace vne {
namespace lab {

/** @brief The active mode. The values are the `md` telemetry column. */
enum class CarMode : uint8_t {
    eIdle = 0,
    eLine = 1,
    eAvoid = 2,
    eScript = 3,
    eFree = 4,
    eGuarded = 5,
};

/** @brief What a key or a remote button asks for. */
enum class CarCommand : uint8_t {
    eNone = 0,
    eStop = 1,     // To IDLE from anywhere.
    eForward = 2,  // The four arrows take over as manual driving from any mode.
    eBack = 3,
    eLeft = 4,
    eRight = 5,
    eSlower = 6,  // The manual speed level, down and up.
    eFaster = 7,
    eToggleGuard = 8,  // Manual driving: free <-> guarded.
    eLine = 9,         // The autonomous modes, each after the arming time.
    eAvoid = 10,
    eScript = 11,  // With a script number from 1.
};

/**
 * @code
 * vne::lab::CarModeMachine g_modes(3000);
 * if (g_modes.handle(command, script, millis())) { enterMode(); }  // on every key
 * if (g_modes.update(millis())) { enterMode(); }                    // once per tick
 * @endcode
 */
class CarModeMachine {
   public:
    /** @param arm_ms The time an autonomous mode waits, motors released, before it runs. */
    explicit CarModeMachine(unsigned long arm_ms) noexcept;

    /**
     * @brief Apply a command from a key.
     * @param script The script number from 1 for eScript, else ignored.
     * @return true when the mode or the arming changed, or on a stop (always, so a stop always releases). A manual
     *         arrow in a manual mode, a speed change and a toggle outside manual driving return false.
     */
    bool handle(CarCommand command, uint8_t script, unsigned long now_ms) noexcept;

    /** @brief Advance time. @return true on the tick the arming time is over and the mode starts to run. */
    bool update(unsigned long now_ms) noexcept;

    /** @brief The running behaviour ended (a script's last row, a line lost). @return true if it went to IDLE. */
    bool finish() noexcept;

    CarMode mode() const noexcept;

    /** @return true from the start of an autonomous mode until its arming time is over. */
    bool isArming() const noexcept;

    /** @return The script number, from 1. */
    uint8_t script() const noexcept;

    /** @return false only in FREE mode: every other mode is limited by the obstacle guard. */
    bool isGuardOn() const noexcept;

    /** @return The manual speed level, 0.3 to 1.0 in steps of 0.1. */
    float speedLevel() const noexcept;

   private:
    unsigned long arm_ms_;
    unsigned long arm_start_ms_;
    CarMode mode_;
    uint8_t script_;
    uint8_t level_tenths_;  // The manual speed level in tenths: integers, so ten steps are exactly 1.0.
    bool is_arming_;
    bool is_manual_guarded_;  // Which manual mode the next arrow enters.
};

}  // namespace lab
}  // namespace vne
