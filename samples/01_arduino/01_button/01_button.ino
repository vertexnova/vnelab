// 01_button: one button, two lamps. The breadboard lamp toggles once per press (debounced). The onboard
// LED toggles on every raw falling edge (no debounce), so contact bounce shows up as a disagreement.
//
// Circuit: the 00_blink lamp (A2 -> LED long leg -> LED short leg -> 1k -> GND), plus a button from
// D4 to GND. No resistor: INPUT_PULLUP ties D4 to 5 V inside the chip, so idle reads HIGH and a press
// reads LOW. D4 is never set to OUTPUT: a pressed button would then short a driven pin to GND.

// Pins come from the track pin map in ../README.md.
const int kButtonPin = 4;
const int kLampPin = A2;

// A level must hold this long before it counts. Tactile buttons bounce for about 1 to 5 ms.
// Set it to 0 to switch debouncing off and watch the breadboard lamp start to misbehave.
const unsigned long kDebounceMs = 20;

bool g_raw_level = HIGH;             // Last level read from the pin, bouncing or not.
bool g_stable_level = HIGH;          // Last level that held for kDebounceMs.
unsigned long g_raw_changed_ms = 0;  // When g_raw_level last changed.
bool g_lamp_on = false;
bool g_builtin_on = false;

// Runs once after power-on or reset.
void setup() {
    // Outputs first, in a safe state, then the input.
    pinMode(kLampPin, OUTPUT);
    pinMode(LED_BUILTIN, OUTPUT);
    digitalWrite(kLampPin, LOW);
    digitalWrite(LED_BUILTIN, LOW);

    pinMode(kButtonPin, INPUT_PULLUP);
}

// Runs forever after setup(). No delay(): the loop spins freely and reads the clock, so later sketches
// can add an estop check to this same loop.
void loop() {
    const unsigned long now_ms = millis();
    const bool raw = digitalRead(kButtonPin);

    if (raw != g_raw_level) {
        // A falling edge is a press, bounce included. The onboard LED trusts it blindly.
        if (raw == LOW) {
            g_builtin_on = !g_builtin_on;
            digitalWrite(LED_BUILTIN, g_builtin_on);
        }
        g_raw_level = raw;
        g_raw_changed_ms = now_ms;
    }

    // Unsigned subtraction stays correct when millis() wraps after about 50 days.
    if (raw != g_stable_level && now_ms - g_raw_changed_ms >= kDebounceMs) {
        g_stable_level = raw;
        // One accepted falling edge is one press. Holding the button changes nothing more.
        if (g_stable_level == LOW) {
            g_lamp_on = !g_lamp_on;
            digitalWrite(kLampPin, g_lamp_on);
        }
    }
}
