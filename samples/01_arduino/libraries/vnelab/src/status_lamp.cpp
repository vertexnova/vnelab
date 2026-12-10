#include "status_lamp.h"

namespace vne {
namespace lab {

namespace {

// Half of a period: on for this long, then off for this long.
constexpr unsigned long kHeartbeatHalfMs = 500;  // 1 Hz.
constexpr unsigned long kStopHalfMs = 100;       // 5 Hz.

unsigned long halfPeriodMs(StatusLamp::Pattern pattern) {
    return pattern == StatusLamp::kStop ? kStopHalfMs : kHeartbeatHalfMs;
}

}  // namespace

StatusLamp::StatusLamp(uint8_t pin)
    : pin_(pin)
    , pattern_(kHeartbeat)
    , on_(false)
    , toggled_ms_(0)
    , started_(false) {}

void StatusLamp::begin() {
    pinMode(pin_, OUTPUT);
    digitalWrite(pin_, LOW);
    on_ = false;
    started_ = false;
    pattern_ = kHeartbeat;
}

void StatusLamp::setPattern(Pattern pattern) {
    if (pattern == pattern_ && started_) {
        return;
    }
    pattern_ = pattern;
    started_ = false;  // The next update() restarts the phase with the lamp on.
}

void StatusLamp::update(unsigned long now_ms) {
    if (!started_) {
        started_ = true;
        on_ = true;
        toggled_ms_ = now_ms;
        digitalWrite(pin_, HIGH);
        return;
    }
    if (now_ms - toggled_ms_ >= halfPeriodMs(pattern_)) {
        toggled_ms_ += halfPeriodMs(pattern_);  // Keeps the average rate exact, as in 05.
        on_ = !on_;
        digitalWrite(pin_, on_ ? HIGH : LOW);
    }
}

}  // namespace lab
}  // namespace vne
