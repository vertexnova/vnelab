// status_lamp: the VneLab StatusLamp module in its smallest form. The lamp on A2 blinks at 1 Hz (heartbeat) for
// 5 s, then at 5 Hz (stop) for 5 s, and repeats.
//
// Circuit: the 00_blink lamp. A2 -> LED long leg -> LED short leg -> 1k -> GND.

#include <VneLab.h>

constexpr uint8_t kLampPin = A2;
constexpr unsigned long kPatternMs = 5000;

vne::lab::StatusLamp gLamp(kLampPin);

void setup() {
    gLamp.begin();
}

void loop() {
    // The pattern follows the clock, and update() is called every pass: nothing here ever waits.
    const unsigned long now_ms = millis();
    const bool stop = (now_ms / kPatternMs) % 2 == 1;
    gLamp.setPattern(stop ? vne::lab::StatusLamp::kStop : vne::lab::StatusLamp::kHeartbeat);
    gLamp.update(now_ms);
}
