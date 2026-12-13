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
 * @file obstacle_guard.h
 * @brief The layer no source of motion can override: forward speed is limited by the range ahead.
 *
 * Only the forward part of a twist is limited. A turn or a reverse always passes, so a car that is blocked can still be
 * backed away or turned. The car has no sensor behind it, so a reverse is never checked.
 *
 * The block has hysteresis: it sets below `stop_mm` and clears only above `clear_mm`, so a reading that wobbles around
 * one distance does not make the car stutter. A reading of 0 means no echo: out of range, or an object that absorbs or
 * deflects the sound. That is not proof of a clear path, so forward speed is capped at a creep, and a block survives a
 * short loss of echo. A block that sees no echo for `release_calls` calls in a row is released to the creep: in an open
 * room the sensor reads no echo once a hand is taken away, and without the release forward would stay blocked until
 * something came back into range. The next echo below `stop_mm` blocks again.
 *
 * Plain C++11, no Arduino. Born in samples/01_arduino/10_smart_car.
 */

#include <stdint.h>

#include "core/diff_drive.h"

namespace vne {
namespace lab {

/**
 * @code
 * vne::lab::ObstacleGuard g_guard(200, 300, 0.25f);
 * twist = g_guard.limit(twist, range_mm);  // between the source of motion and DiffDrive
 * @endcode
 */
class ObstacleGuard {
   public:
    /**
     * @param stop_mm Forward is blocked below this range.
     * @param clear_mm Forward is allowed again above this range, at least `stop_mm`.
     * @param creep_v The most forward speed with no echo, 0 to 1.
     * @param release_calls Calls of limit() in a row with no echo that release a block to the creep: 25 at 50 Hz is
     *        0.5 s.
     */
    ObstacleGuard(long stop_mm, long clear_mm, float creep_v, uint8_t release_calls) noexcept;

    /**
     * @brief Limit `command` by the range ahead.
     * @param range_mm The distance ahead, or 0 for no echo.
     * @return `command` with v cut to 0 when blocked, or to the creep with no echo; w and a reverse v unchanged.
     */
    Twist limit(const Twist& command, long range_mm) noexcept;

    /** @return true while forward is blocked. */
    bool isBlocked() const noexcept;

    /** @brief Forget a block, for a new mode that starts released. */
    void reset() noexcept;

   private:
    long stop_mm_;
    long clear_mm_;
    float creep_v_;
    uint8_t release_calls_;
    uint8_t no_echo_calls_;  // Calls in a row with no echo while blocked.
    bool is_blocked_;
};

}  // namespace lab
}  // namespace vne
