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
 * @file rate_loop.h
 * @brief Run a loop at a fixed rate, without delay() and without drift.
 *
 * The next tick is due one period after the last one was DUE, not one period after it ran (05_fixed_rate_loop
 * calls this `next += period`). A late tick is followed by a short gap and the grid stays put, so the average rate
 * is exact. The cost is a burst of catch-up ticks after a long stall.
 *
 * Plain C++11, no Arduino: the caller passes the time, micros() on a board.
 *
 * Born in samples/01_arduino/05_fixed_rate_loop. It graduated here when 06_estop_lcd needed a 50 Hz loop.
 */

#include <stdint.h>

namespace vne {
namespace lab {

/**
 * @brief A fixed-rate tick with the timing numbers 05 logged.
 *
 * @code
 * vne::lab::RateLoop g_rate(50);
 * g_rate.begin(micros());                                   // in setup()
 * void loop() { if (!g_rate.tryTick(micros())) return; ...one tick of work... }
 * @endcode
 *
 * @warning Call tryTick() at least once every 35 minutes (2^31 us). A tick overdue by more than that looks like one
 * that is not due yet, because the comparison is signed.
 */
class RateLoop {
   public:
    /**
     * @param rate_hz 1 to 1000000. 0 is treated as 1 Hz. The period is the whole number of microseconds below
     *        1e6 / rate_hz, so a rate that does not divide 1e6 runs very slightly fast.
     */
    explicit RateLoop(unsigned long rate_hz) noexcept;

    /** @brief Start the clock at `now_us`. The first tick is due at once. */
    void begin(unsigned long now_us) noexcept;

    /**
     * @brief Check the clock, and book the next tick when this one is due.
     * @return true when a tick should run now. Call it once per pass and run the tick when it returns true.
     */
    bool tryTick(unsigned long now_us) noexcept;

    /** @return Microseconds since the previous tick began, for the tick that just began (0 for the first). */
    unsigned long gapUs() const noexcept { return gap_us_; }

    /** @return How long after its due time the tick that just began started. */
    unsigned long lateUs() const noexcept { return late_us_; }

    /** @return The largest gap since begin() or resetStats(). */
    unsigned long maxGapUs() const noexcept { return max_gap_us_; }

    /** @return The number of ticks run since begin() or resetStats(). */
    unsigned long ticks() const noexcept { return ticks_; }

    /** @brief Zero the gap, late, largest gap and tick count. The grid is not moved. */
    void resetStats() noexcept;

    /** @return The period in microseconds. */
    unsigned long periodUs() const noexcept { return period_us_; }

   private:
    unsigned long period_us_{1};
    unsigned long next_us_{0};
    unsigned long last_us_{0};
    unsigned long gap_us_{0};
    unsigned long late_us_{0};
    unsigned long max_gap_us_{0};
    unsigned long ticks_{0};
};

}  // namespace lab
}  // namespace vne
