#include "estop.h"

namespace vne {
namespace lab {

Estop* Estop::instance_ = nullptr;

Estop::Estop(uint8_t pin, bool normally_closed, unsigned long reset_hold_ms, SafeFunction make_safe)
    : pin_(pin)
    , normally_closed_(normally_closed)
    , reset_hold_ms_(reset_hold_ms)
    , make_safe_(make_safe)
    , latched_(false)
    , stops_(0)
    , edges_(0)
    , active_(false)
    , holding_(false)
    , hold_start_ms_(0)
    , seen_edges_(0) {}

void Estop::begin() {
    instance_ = this;
    pinMode(pin_, INPUT_PULLUP);
    attachInterrupt(digitalPinToInterrupt(pin_), onInterrupt, normally_closed_ ? RISING : FALLING);
    // An estop that is already active at power-up gives no edge, so look at the level too.
    const uint8_t sreg = SREG;
    cli();
    active_ = read();
    if (active_) {
        trip();
    }
    SREG = sreg;
}

void Estop::update(unsigned long now_ms, bool reset_pressed) {
    uint8_t sreg = SREG;
    cli();
    active_ = read();
    if (active_ && !latched_) {
        trip();  // Backstop: the interrupt missed it, or the contact opened while interrupts were off.
    }
    const bool latched = latched_;
    const unsigned long edges = edges_;
    SREG = sreg;

    if (edges != seen_edges_) {
        seen_edges_ = edges;
        holding_ = false;  // A new activation, however short, starts the hold again.
    }

    // The hold counts only while the stop is latched, the estop is released and reset is down.
    if (!(latched && !active_ && reset_pressed)) {
        holding_ = false;
        return;
    }
    if (!holding_) {
        holding_ = true;
        hold_start_ms_ = now_ms;
    }
    if (now_ms - hold_start_ms_ < reset_hold_ms_) {
        return;
    }
    sreg = SREG;
    cli();
    // The estop may have acted since the look above. Check once more with interrupts off.
    if (read()) {
        active_ = true;
    } else if (edges_ == edges) {
        latched_ = false;
    }
    SREG = sreg;
    holding_ = false;
}

Estop::Snapshot Estop::snapshot() const {
    const uint8_t sreg = SREG;
    cli();
    const Snapshot now = {latched_, active_, stops_, edges_};
    SREG = sreg;
    return now;
}

void Estop::onInterrupt() {
    instance_->trip();
}

bool Estop::read() const {
    return digitalRead(pin_) == (normally_closed_ ? HIGH : LOW);
}

void Estop::trip() {
    make_safe_();  // The outputs first, then the bookkeeping.
    ++edges_;
    if (!latched_) {
        ++stops_;
        latched_ = true;
    }
}

}  // namespace lab
}  // namespace vne
