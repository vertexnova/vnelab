// StatusLamp: the lamp on A2 as a status display. A pattern is a blink rate, and update() is called every pass of
// loop() so the lamp never needs delay().
//
// The contract (see firmware/README.md): 1 Hz means the loop is alive and armed, 5 Hz means STOP is latched. A lamp
// stuck on or off means the loop is hung or the board has no power, because only a running loop can toggle it.
//
// Born in samples/01_arduino/00_blink (a blink with delay) and 05_fixed_rate_loop (a heartbeat counted in ticks).
// It graduated here when 06_estop_lcd needed a second pattern.
#pragma once

#include <Arduino.h>

namespace vne {
namespace lab {

class StatusLamp {
   public:
    enum Pattern : uint8_t {
        kHeartbeat,  // 1 Hz: loop alive, armed.
        kStop,       // 5 Hz: STOP latched.
    };

    // The pin is not touched until begin().
    explicit StatusLamp(uint8_t pin);

    // Make the pin an output, driven low, and start the heartbeat.
    void begin();

    // Change the pattern. A new pattern starts with the lamp on, so a change shows at once. Setting the pattern
    // that is already running changes nothing.
    void setPattern(Pattern pattern);

    // Toggle the lamp when half a period has passed. Call it every pass. Unsigned subtraction keeps it correct
    // when millis() wraps.
    void update(unsigned long now_ms);

    Pattern pattern() const { return pattern_; }

   private:
    uint8_t pin_;
    Pattern pattern_;
    bool on_;
    unsigned long toggled_ms_;
    bool started_;
};

}  // namespace lab
}  // namespace vne
