// button: the VneLab Button module in its smallest form. A press on D4 prints one telemetry line, and so does the
// release, with how long it was held. Holding the button does not repeat.
//
//   button:1,held_ms:0      pressed
//   button:0,held_ms:812    released after 812 ms
//
// Circuit: a button from D4 to GND. No resistor: the pull-up is inside the chip.

#include <VneLab.h>

constexpr uint8_t kButtonPin = 4;
constexpr unsigned long kDebounceMs = 20;

vne::lab::Button gButton(kButtonPin, kDebounceMs);

void setup() {
    Serial.begin(115200);
    gButton.begin();
}

void loop() {
    static unsigned long pressed_at_ms = 0;

    const unsigned long now_ms = millis();
    gButton.update(now_ms);
    if (gButton.pressedEdge()) {
        pressed_at_ms = now_ms;
        vne::lab::TelemetryLine line(Serial);
        line.add(F("button"), 1L).add(F("held_ms"), 0L);
        line.end();
    }
    if (gButton.releasedEdge()) {
        vne::lab::TelemetryLine line(Serial);
        line.add(F("button"), 0L).add(F("held_ms"), static_cast<long>(now_ms - pressed_at_ms));
        line.end();
    }
}
