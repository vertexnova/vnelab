// Estop: a latched stop on an interrupt pin, cleared only by a deliberate reset.
//
//   void makeSafe() { ...drive every output to its safe state... }
//   vne::lab::Estop estop(2, true, 1000, makeSafe);   // D2, normally closed, 1000 ms reset hold
//   estop.begin();                                     // in setup(), after the outputs are outputs
//   estop.update(millis(), reset_button.pressed());    // once per tick in loop()
//   if (!estop.latched()) { ...drive the actuator... }
//
// The rule (the same as vertexnova.lab.safety.StopLatch):
//   - An activation latches the stop. makeSafe() runs first, from the interrupt.
//   - Releasing the estop does not clear it.
//   - Clearing needs the estop released and reset held for the hold time. A new activation restarts the hold, even
//     one too short for loop() to see: the interrupt counts every activation.
//
// makeSafe() runs inside an interrupt: keep it short. No delay(), I2C or Serial. Code that drives
// an actuator from loop() must check latched() with interrupts off, or a stop that lands between the check and the
// write is undone.
//
// One Estop per sketch: attachInterrupt() takes a plain function, so the object is found through a static pointer.
// The pin must be interrupt capable (D2 or D3 on the Uno). The pin is never made an OUTPUT.
//
// Born in samples/01_arduino/06_estop_lcd. It graduated here when 07_servo needed the same stop.
#pragma once

#include <Arduino.h>

namespace vne {
namespace lab {

class Estop {
   public:
    typedef void (*SafeFunction)();

    // One consistent look at the stop, taken with interrupts off.
    struct Snapshot {
        bool latched;
        bool active;          // The estop as update() last saw it.
        unsigned long stops;  // Changes from armed into stopped since begin().
        unsigned long edges;  // Activations seen, including ones that arrived while already stopped.
    };

    // `normally_closed`: true for a contact closed to GND while armed (a broken wire then reads as a stop), false
    // for a normally-open button to GND.
    Estop(uint8_t pin, bool normally_closed, unsigned long reset_hold_ms, SafeFunction make_safe);

    // Set the pull-up, attach the interrupt, and latch at once if the estop is already active.
    void begin();

    // The loop half: catch a level the interrupt missed, and clear the stop after a held reset. `reset_pressed` is
    // a debounced level. Call it once per tick.
    void update(unsigned long now_ms, bool reset_pressed);

    bool latched() const { return latched_; }
    Snapshot snapshot() const;

   private:
    static void onInterrupt();
    static Estop* instance_;

    bool read() const;
    void trip();  // Interrupts must be off.

    uint8_t pin_;
    bool normally_closed_;
    unsigned long reset_hold_ms_;
    SafeFunction make_safe_;
    volatile bool latched_;
    volatile unsigned long stops_;
    volatile unsigned long edges_;
    bool active_;
    bool holding_;
    unsigned long hold_start_ms_;
    unsigned long seen_edges_;
};

}  // namespace lab
}  // namespace vne
