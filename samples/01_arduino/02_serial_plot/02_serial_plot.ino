// 02_serial_plot: print four numbers 50 times a second as `label:value,label:value` lines.
//
// This is the format the Arduino Serial Plotter reads (colon after the label, comma between parts, no space
// after the colon) and the format vnelab's host logger parses. Example line:
//   sine:0.59,button:0,a1_v:2.51,vcc_v:4.88
//
// Circuit: the 00 lamp and the 01 button stay as wired (D4 to GND, INPUT_PULLUP). One extra jumper goes on A1:
// leave it open, or move it to the GND rail (0 V), the Uno 3V3 pin (3.3 V) or the 5V rail (5 V). Never wire A1
// to an output pin.

// Pins come from the track pin map in ../README.md.
constexpr int kButtonPin = 4;
constexpr int kProbePin = A1;
constexpr int kLampPin = A2;

// 20 ms is 50 lines a second. At 115200 baud, 10 bits per character, a line of 42 characters takes about
// 3.7 ms on the wire, so the link tops out near 270 lines a second. Try 1 ms and the real rate drops to that.
constexpr unsigned long kPeriodMs = 20;
constexpr unsigned long kSinePeriodMs = 2000;
constexpr unsigned long kSupplyEveryLines = 50;  // Refresh the supply reading once a second.
constexpr float kAdcRefV = 5.0f;  // a1_v assumes the ADC reference is 5 V. vcc_v shows how far off that is.

// Reads the chip's own supply in volts. The ADC compares its input with the supply, so a known 1.1 V
// internal reference read against the supply gives the supply: counts = 1.1 V / Vcc * 1023. The reference
// is only good to about 10 percent, so treat the result as a rough check against your multimeter.
float readSupplyV() {
    // Supply as the ADC reference, the 1.1 V bandgap as the input.
    ADMUX = _BV(REFS0) | _BV(MUX3) | _BV(MUX2) | _BV(MUX1);
    delay(2);  // The reference needs a moment to settle. Once a second, so the loop barely notices.
    ADCSRA |= _BV(ADSC);
    while (bit_is_set(ADCSRA, ADSC)) {
    }
    // Discard the first conversion after switching the input, then keep the second.
    ADCSRA |= _BV(ADSC);
    while (bit_is_set(ADCSRA, ADSC)) {
    }
    const unsigned int counts = ADC;
    // analogRead() sets ADMUX again on every call, so nothing needs restoring.
    return counts == 0 ? 0.0f : 1125.3f / static_cast<float>(counts);
}

// Runs once after power-on or reset.
void setup() {
    // Outputs first, in a safe state, then the inputs.
    pinMode(kLampPin, OUTPUT);
    digitalWrite(kLampPin, LOW);
    pinMode(kButtonPin, INPUT_PULLUP);
    pinMode(kProbePin, INPUT);  // No pull-up: an open A1 floats and reads noise.

    Serial.begin(115200);
}

// Runs forever after setup(). Printing is scheduled from the clock, not from delay(). The only delay in
// the program is the 2 ms in readSupplyV(), once a second.
void loop() {
    static unsigned long last_print_ms = 0;
    static unsigned long lines = 0;
    static float supply_v = 0.0f;

    const unsigned long now_ms = millis();
    // Unsigned subtraction stays correct when millis() wraps. Adding the period, not now_ms, keeps the
    // average rate exact even when one pass is late.
    if (now_ms - last_print_ms < kPeriodMs) {
        return;
    }
    last_print_ms += kPeriodMs;

    if (lines % kSupplyEveryLines == 0) {
        supply_v = readSupplyV();
    }
    ++lines;

    // Use the position inside one period so the float never loses precision as millis() grows.
    const float phase = static_cast<float>(now_ms % kSinePeriodMs) / static_cast<float>(kSinePeriodMs);
    const float sine = sinf(2.0f * PI * phase);
    const int pressed = (digitalRead(kButtonPin) == LOW) ? 1 : 0;  // Raw, not debounced. See 01_button.
    const float a1_v = static_cast<float>(analogRead(kProbePin)) * kAdcRefV / 1023.0f;

    // F("...") keeps the constant strings in flash instead of the Uno's 2 KB of RAM.
    Serial.print(F("sine:"));
    Serial.print(sine, 2);
    Serial.print(F(",button:"));
    Serial.print(pressed);
    Serial.print(F(",a1_v:"));
    Serial.print(a1_v, 2);
    Serial.print(F(",vcc_v:"));
    Serial.println(supply_v, 2);
}
