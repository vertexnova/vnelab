// 01_button: one button, two lamps. The breadboard lamp toggles once per press (debounced). The onboard
// LED toggles on every raw falling edge (no debounce), so contact bounce shows up as a disagreement.
//
// Circuit: the 00_blink lamp (A2 -> LED long leg -> LED short leg -> 1k -> GND), plus a button from
// D4 to GND. No resistor: INPUT_PULLUP ties D4 to 5 V inside the chip, so idle reads HIGH and a press
// reads LOW. D4 is never set to OUTPUT: a pressed button would then short a driven pin to GND.

// Pins come from the track pin map in ../README.md.
constexpr int kButtonPin = 4;
constexpr int kLampPin = A2;

// A level must hold this long before it counts. Tactile buttons bounce for about 1 to 5 ms.
// Set it to 0 to switch debouncing off and watch the breadboard lamp start to misbehave.
constexpr unsigned long kDebounceMs = 20;

// Turns a bouncing active-low pin into press edges. Operates on bool pressed (true = down), so the
// sketch converts the pin read at the boundary. Lives in this sketch until a second sample needs it.
class Debouncer {
   public:
    struct Edges {
        bool raw_press;
        bool debounced_press;
    };

    constexpr explicit Debouncer(unsigned long debounce_ms)
        : debounce_ms_(debounce_ms)
        , raw_pressed_(false)
        , stable_pressed_(false)
        , raw_changed_ms_(0) {}

    Edges update(unsigned long now_ms, bool pressed) {
        Edges edges = {false, false};

        if (pressed != raw_pressed_) {
            // A rising edge of pressed is a raw press, bounce included.
            if (pressed) {
                edges.raw_press = true;
            }
            raw_pressed_ = pressed;
            raw_changed_ms_ = now_ms;
        }

        // Unsigned subtraction stays correct when millis() wraps after about 50 days.
        if (pressed != stable_pressed_ && now_ms - raw_changed_ms_ >= debounce_ms_) {
            stable_pressed_ = pressed;
            // One accepted press edge is one press. Holding the button changes nothing more.
            if (stable_pressed_) {
                edges.debounced_press = true;
            }
        }

        return edges;
    }

   private:
    unsigned long debounce_ms_;
    bool raw_pressed_;
    bool stable_pressed_;
    unsigned long raw_changed_ms_;
};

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
    static Debouncer button(kDebounceMs);
    static bool lamp_on = false;
    static bool builtin_on = false;

    const unsigned long now_ms = millis();
    // Active-low pin: pressed reads LOW. Convert at the boundary so Debouncer sees bool pressed.
    const bool pressed = (digitalRead(kButtonPin) == LOW);
    const Debouncer::Edges edges = button.update(now_ms, pressed);

    if (edges.raw_press) {
        builtin_on = !builtin_on;
        digitalWrite(LED_BUILTIN, builtin_on);
    }
    if (edges.debounced_press) {
        lamp_on = !lamp_on;
        digitalWrite(kLampPin, lamp_on);
    }
}
