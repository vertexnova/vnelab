// button: the VneLab Button module in its smallest form. A press on D4 prints `press` once, and how long it was held
// when it is released. Holding the button does not repeat.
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
        Serial.println(F("press"));
    }
    if (gButton.releasedEdge()) {
        Serial.print(F("held_ms:"));
        Serial.println(now_ms - pressed_at_ms);
    }
}
