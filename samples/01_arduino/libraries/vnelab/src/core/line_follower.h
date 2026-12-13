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
 * @file line_follower.h
 * @brief Follow a dark line on a light floor with three reflectance sensors: the car's first hand-written policy.
 *
 * linePosition() turns the three on-line bits into one number, -1 for a line far to the left to +1 for far to the
 * right, 0 for centred. LineFollower runs a Pid on that number and gives a twist: it turns toward the line and slows in
 * a curve. When no sensor sees the line it keeps turning toward the side it was last seen on, and after `lost_ms` it
 * reports itself lost and holds still, so a car that has left the track stops instead of wandering off.
 *
 * Three sensors give five positions. That coarse signal is why a bang-bang follower weaves and why the derivative term
 * is small: a step of 0.5 in 20 ms is a large derivative.
 *
 * Plain C++11, no Arduino. Born in samples/01_arduino/10_smart_car.
 */

#include "core/diff_drive.h"
#include "core/pid.h"

namespace vne {
namespace lab {

/**
 * @brief The line's position from three sensors, -1 (left) to +1 (right).
 *
 * Left alone is -1, left and middle -0.5, middle alone 0, middle and right +0.5, right alone +1. All three, or left and
 * right with no middle, is a wide mark or a crossing: 0. No sensor on the line gives the extreme on the side of `last`
 * (0 if `last` was 0), which turns the car back toward where the line went.
 */
float linePosition(bool left, bool middle, bool right, float last) noexcept;

/** @brief The numbers of the follower. */
struct LineConfig {
    float cruise_v;  ///< Forward speed on a straight line.
    float slow;      ///< Share of cruise_v given up at |position| 1: v = cruise_v x (1 - slow x |position|).
    float kp;        ///< The Pid gains on the position.
    float ki;
    float kd;
    float turn_limit;       ///< The largest |w|.
    unsigned long lost_ms;  ///< No sensor on the line for this long is lost.
};

/**
 * @code
 * vne::lab::LineFollower g_follower({0.3f, 0.5f, 0.8f, 0.0f, 0.02f, 0.8f, 1000});
 * g_follower.reset(millis());                                          // when the mode starts
 * twist = g_follower.update(l, m, r, 0.02f, millis());                 // once per tick
 * if (g_follower.isLost()) { ... }                                     // stop
 * @endcode
 */
class LineFollower {
   public:
    explicit LineFollower(const LineConfig& config) noexcept;

    /** @brief Start a run: centred, the Pid forgotten, the lost timer from `now_ms`. */
    void reset(unsigned long now_ms) noexcept;

    /**
     * @param dt_s The time since the last update, in seconds.
     * @return The twist for this tick: still once the line is lost.
     */
    Twist update(bool left, bool middle, bool right, float dt_s, unsigned long now_ms) noexcept;

    /** @return true once no sensor has seen the line for `lost_ms`. */
    bool isLost() const noexcept;

    /** @return true while no sensor sees the line, before or after it counts as lost. */
    bool isSearching() const noexcept;

    /** @return The last position, -1 to +1. */
    float position() const noexcept;

   private:
    LineConfig config_;
    Pid pid_;
    float position_;
    unsigned long last_seen_ms_;
    bool is_lost_;
    bool is_searching_;
};

}  // namespace lab
}  // namespace vne
