#include "button.h"

namespace vne {
namespace lab {

Button::Button(uint8_t pin, unsigned long debounce_ms)
    : pin_(pin)
    , debounce_ms_(debounce_ms)
    , raw_pressed_(false)
    , stable_pressed_(false)
    , pressed_edge_(false)
    , released_edge_(false)
    , raw_changed_ms_(0)
    , stable_since_ms_(0) {}

void Button::begin() {
    pinMode(pin_, INPUT_PULLUP);
    // Start from the level the pin has now, so a button held at power-up is not reported as a press.
    raw_pressed_ = digitalRead(pin_) == LOW;
    stable_pressed_ = raw_pressed_;
    raw_changed_ms_ = millis();
    stable_since_ms_ = raw_changed_ms_;
    pressed_edge_ = false;
    released_edge_ = false;
}

void Button::update(unsigned long now_ms) {
    pressed_edge_ = false;
    released_edge_ = false;

    const bool pressed = digitalRead(pin_) == LOW;
    if (pressed != raw_pressed_) {
        raw_pressed_ = pressed;
        raw_changed_ms_ = now_ms;
    }

    // Unsigned subtraction stays correct when millis() wraps after about 50 days.
    if (raw_pressed_ != stable_pressed_ && now_ms - raw_changed_ms_ >= debounce_ms_) {
        stable_pressed_ = raw_pressed_;
        stable_since_ms_ = now_ms;
        if (stable_pressed_) {
            pressed_edge_ = true;
        } else {
            released_edge_ = true;
        }
    }
}

}  // namespace lab
}  // namespace vne
