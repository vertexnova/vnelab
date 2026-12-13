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
 * @file avoid_behavior.h
 * @brief Drive ahead, and when something is in the way: stop, look right and left, turn toward the side with more room.
 *
 * A small state machine that runs inside the car's AVOID mode. It owns no hardware: it reads the range ahead, gives a
 * twist, and says where the pan servo should point (look()). The sensor sees only where the servo points, and the
 * median of its last pings takes a few hundred milliseconds to refill after the servo moves, so every look waits
 * `settle_ms` before its reading is taken, and the car never drives forward until it has looked ahead and settled.
 *
 *   SETTLE   (start, and after a turn) stand still, servo ahead, until the range is fresh.
 *   CRUISE   drive forward. Range ahead under `trigger_mm` goes to HALT.
 *   HALT     stand still so the car stops before the servo moves.
 *   LOOK_R   servo right, wait, take the range.      LOOK_L  servo left, wait, take the range.
 *   DECIDE   servo ahead. Both sides under `trigger_mm`: BACK_UP, else TURN toward the larger range.
 *   BACK_UP  reverse for a while (the car has no sensor behind it), then TURN.
 *   TURN     spin toward the larger side for a fixed time, then SETTLE.
 *
 * No echo at a side counts as far: it means nothing within the sensor's reach, not a wall.
 *
 * Plain C++11, no Arduino. Born in samples/01_arduino/10_smart_car.
 */

#include <stdint.h>

#include "core/diff_drive.h"

namespace vne {
namespace lab {

/** @brief Where the pan servo should point. */
enum class Look : uint8_t {
    eAhead = 0,
    eRight = 1,
    eLeft = 2,
};

/** @brief The numbers of the behaviour: speeds, the trigger range and every wait. */
struct AvoidConfig {
    float cruise_v;           ///< Forward speed while nothing is in the way.
    long trigger_mm;          ///< A range ahead under this starts the look.
    unsigned long halt_ms;    ///< Stand still before the servo moves, so the car has stopped.
    unsigned long settle_ms;  ///< After the servo moves, or a turn ends, before a reading counts.
    float turn_w;             ///< Spin rate of a turn, positive to the left.
    unsigned long turn_ms;    ///< How long a turn lasts.
    float back_v;             ///< Reverse speed when both sides are blocked.
    unsigned long back_ms;    ///< How long the reverse lasts.
};

/**
 * @code
 * vne::lab::AvoidBehavior g_avoid({0.4f, 350, 400, 700, 0.5f, 600, 0.4f, 600});
 * g_avoid.start(millis());                                    // when the mode starts
 * twist = g_avoid.update(range_mm, millis());                 // once per tick
 * pointServo(g_avoid.look());
 * @endcode
 */
class AvoidBehavior {
   public:
    /** @brief The steps of the behaviour. The values are the `st` telemetry column in AVOID mode. */
    enum class State : uint8_t {
        eCruise = 0,
        eHalt = 1,
        eLookRight = 2,
        eLookLeft = 3,
        eDecide = 4,
        eBackUp = 5,
        eTurn = 6,
        eSettle = 7,
    };

    explicit AvoidBehavior(const AvoidConfig& config) noexcept;

    /** @brief Begin at SETTLE, so the first reading is fresh. */
    void start(unsigned long now_ms) noexcept;

    /**
     * @brief One tick.
     * @param range_mm The range ahead of the servo, 0 for no echo.
     * @return The twist for this tick. Forward only in CRUISE.
     */
    Twist update(long range_mm, unsigned long now_ms) noexcept;

    /** @return Where the pan servo should point now. */
    Look look() const noexcept;

    State state() const noexcept;

   private:
    void enter(State next, unsigned long now_ms) noexcept;

    AvoidConfig config_;
    State state_;
    unsigned long state_start_ms_;
    long right_mm_;
    long left_mm_;
    int turn_sign_;  // +1 to the left, -1 to the right.
};

}  // namespace lab
}  // namespace vne
