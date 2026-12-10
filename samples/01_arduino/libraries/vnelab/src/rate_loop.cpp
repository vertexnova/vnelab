#include "rate_loop.h"

namespace vne {
namespace lab {

RateLoop::RateLoop(unsigned long rate_hz)
    : period_us_(1000000UL / (rate_hz == 0 ? 1 : rate_hz))
    , next_us_(0)
    , last_us_(0)
    , gap_us_(0)
    , late_us_(0)
    , max_gap_us_(0)
    , ticks_(0) {
    if (period_us_ == 0) {
        period_us_ = 1;  // A rate above 1 MHz cannot be kept by micros(), which counts in 4 us steps.
    }
}

void RateLoop::begin() {
    next_us_ = micros();
    resetStats();
}

void RateLoop::resetStats() {
    gap_us_ = 0;
    late_us_ = 0;
    max_gap_us_ = 0;
    ticks_ = 0;
}

bool RateLoop::due() {
    const unsigned long now_us = micros();
    // Unsigned subtraction stays correct when micros() wraps after about 71 minutes; the long cast reads
    // "not due yet" as negative. That holds only while the tick is overdue by less than 2^31 us (about 35.8
    // minutes), so due() must be called more often than that.
    if (static_cast<long>(now_us - next_us_) < 0) {
        return false;
    }
    late_us_ = now_us - next_us_;
    gap_us_ = (ticks_ == 0) ? 0 : now_us - last_us_;
    if (gap_us_ > max_gap_us_) {
        max_gap_us_ = gap_us_;
    }
    last_us_ = now_us;
    next_us_ += period_us_;  // The grid does not move.
    ++ticks_;
    return true;
}

}  // namespace lab
}  // namespace vne
