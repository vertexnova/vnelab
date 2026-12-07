// RateLoop: run a loop at a fixed rate from micros(), without delay() and without drift.
//
//   vne::lab::RateLoop rate(50);
//   void loop() { if (!rate.due()) return; ...one tick of work... }
//
// The next tick is due one period after the last one was DUE, not one period after it ran (05_fixed_rate_loop
// calls this `next += period`). A late tick is followed by a short gap and the grid stays put, so the average rate
// is exact. The cost is a burst of catch-up ticks after a long stall: a loop that must not run twice in a row
// needs to resync instead.
//
// Call due() at least once every 35 minutes (2^31 microseconds). A tick that is overdue by more than that looks
// like one that is not due yet, because the comparison is signed. A loop() that runs does so many times a second.
//
// It also keeps the numbers 05 logged: the gap between ticks, how late each tick started, and the largest gap.
//
// Born in samples/01_arduino/05_fixed_rate_loop. It graduated here when 06_estop_lcd needed a 50 Hz loop.
#pragma once

#include <Arduino.h>

namespace vne {
namespace lab {

class RateLoop {
   public:
    // `rate_hz` of 1 to 1000000. 0 is treated as 1 Hz. The period is the whole number of microseconds below it,
    // so a rate that does not divide 1e6 runs very slightly fast.
    explicit RateLoop(unsigned long rate_hz);

    // Start the clock. The first tick is due at once.
    void begin();

    // True when a tick should run now. It books the next one, so call it once per pass and run the tick if true.
    bool due();

    // For the tick that just began: microseconds since the previous tick began (0 for the first), and how long
    // after its due time this one began.
    unsigned long gapUs() const { return gap_us_; }
    unsigned long lateUs() const { return late_us_; }

    // The largest gap since begin() or resetStats(), and the number of ticks run.
    unsigned long maxGapUs() const { return max_gap_us_; }
    unsigned long ticks() const { return ticks_; }
    void resetStats();

    unsigned long periodUs() const { return period_us_; }

   private:
    unsigned long period_us_;
    unsigned long next_us_;
    unsigned long last_us_;
    unsigned long gap_us_;
    unsigned long late_us_;
    unsigned long max_gap_us_;
    unsigned long ticks_;
};

}  // namespace lab
}  // namespace vne
