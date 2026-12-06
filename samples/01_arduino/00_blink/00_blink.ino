// 00_blink: blink the onboard LED and the breadboard status lamp together at 1 Hz.
//
// Circuit: A2 -> LED long leg -> LED short leg -> 1k -> GND.
// With A2 HIGH (5 V), about (5 - 2) / 1000 = 3 mA flows. The resistor sets that current.

// Status lamp on the breadboard. Every later sketch keeps it on A2 (pin map in ../README.md).
const int kLampPin = A2;

// Half of the 1 s period: on for 500 ms, then off for 500 ms.
const unsigned long kHalfPeriodMs = 500;

// Runs once after power-on or reset.
void setup() {
    // Pins start as inputs. OUTPUT lets a pin drive 0 V (LOW) or 5 V (HIGH).
    pinMode(LED_BUILTIN, OUTPUT);
    pinMode(kLampPin, OUTPUT);
}

// Runs forever after setup(). There is no OS: this loop is the whole program.
void loop() {
    digitalWrite(LED_BUILTIN, HIGH);
    digitalWrite(kLampPin, HIGH);
    delay(kHalfPeriodMs);  // Blocks the whole chip. Task 05 replaces delay with a fixed-rate loop.

    digitalWrite(LED_BUILTIN, LOW);
    digitalWrite(kLampPin, LOW);
    delay(kHalfPeriodMs);
}
