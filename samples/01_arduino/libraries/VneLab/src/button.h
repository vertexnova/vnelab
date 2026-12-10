// Button: a push button wired from a pin to GND, read with the internal pull-up and debounced.
//
// Released reads HIGH, pressed reads LOW. A level must hold for the debounce time before it counts, and each
// accepted press or release is reported once. The pin is never made an OUTPUT: a pressed button would then short a
// driven pin to GND.
//
// Born in samples/01_arduino/01_button as the Debouncer class. It graduated here when 06_estop_lcd needed a
// second button (reset). The rule is the one in vertexnova.lab.debounce.
#pragma once

#include <Arduino.h>

namespace vne {
namespace lab {

class Button {
   public:
    // `debounce_ms` is how long a level must hold. Tactile buttons bounce for about 1 to 5 ms; 20 is safe.
    Button(uint8_t pin, unsigned long debounce_ms);

    // Make the pin an input with the pull-up, and take the level as it is now.
    void begin();

    // Read the pin. Call it every pass of loop().
    void update(unsigned long now_ms);

    // The debounced level: true while the button is held down, after the debounce time.
    bool pressed() const { return stable_pressed_; }

    // True only on the pass where a press, or a release, was accepted.
    bool pressedEdge() const { return pressed_edge_; }
    bool releasedEdge() const { return released_edge_; }

    // How long the button has been held since the press was accepted, or 0 when it is up.
    unsigned long heldMs(unsigned long now_ms) const { return stable_pressed_ ? now_ms - stable_since_ms_ : 0; }

   private:
    uint8_t pin_;
    unsigned long debounce_ms_;
    bool raw_pressed_;
    bool stable_pressed_;
    bool pressed_edge_;
    bool released_edge_;
    unsigned long raw_changed_ms_;
    unsigned long stable_since_ms_;
};

}  // namespace lab
}  // namespace vne
