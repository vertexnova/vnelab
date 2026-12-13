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
 * @file script_player.h
 * @brief Play a table of (v, w, ms) rows: an open-loop policy indexed by time.
 *
 * Each row holds its twist for its time, then the next row starts. After the last row the player stops and gives a
 * still twist. A row's start steps by the row's length, not to the tick that noticed the end, so a 20 ms tick does not
 * add up over a script.
 *
 * Plain C++11, no Arduino. Born in samples/01_arduino/10_smart_car, step 2.
 */

#include <stdint.h>

#include "core/diff_drive.h"

namespace vne {
namespace lab {

/** @brief One row of a script: hold this twist for `ms` milliseconds. */
struct Segment {
    float v;
    float w;
    uint16_t ms;
};

/**
 * @brief Steps through a `const` table of Segment rows.
 *
 * @code
 * const vne::lab::Segment kSquare[] = {{0.5f, 0.0f, 1000}, {0.0f, 0.5f, 600}};
 * g_player.start(kSquare, 2, millis());
 * const vne::lab::Twist twist = g_player.update(millis());  // once per tick
 * @endcode
 */
class ScriptPlayer {
   public:
    ScriptPlayer() noexcept;

    /** @brief Start at row 0 now. The table must outlive the run. No rows or a null table plays nothing. */
    void start(const Segment* rows, uint8_t count, unsigned long now_ms) noexcept;

    /** @brief Stop now. update() gives a still twist until the next start(). */
    void stop() noexcept;

    /** @return The twist of the row that holds at `now_ms`, or a still twist when nothing plays. */
    Twist update(unsigned long now_ms) noexcept;

    /** @return true from start() until the last row ends or stop(). */
    bool isRunning() const noexcept;

    /** @return The row playing now, from 0. */
    uint8_t row() const noexcept;

   private:
    const Segment* rows_;
    uint8_t count_;
    uint8_t row_;
    unsigned long row_start_ms_;
};

}  // namespace lab
}  // namespace vne
