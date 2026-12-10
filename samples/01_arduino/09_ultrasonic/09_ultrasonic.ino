// 09_ultrasonic: an HC-SR04 range sensor read 16 times a second, a median filter over the last 5 readings, and two
// LEDs that say near (red) or clear (green), with a band between them so the LEDs never flicker at an edge.
//
//   t:12340,us:2917,md:2915,mm:499,rd:0,gn:1
//
// t    the board's millis()
// us   the raw echo in microseconds: the round trip of one ping. 0 means no echo came back before the timeout
// md   the median of the valid readings among the last 5, in microseconds. 0 while fewer than 3 of the 5 are valid
// mm   md as millimetres, with sound at 343 m/s (dry air at about 20 C): md * 343 / 2000
// rd   level of the red LED (A1) as read back from the pin: near, or no reading
// gn   level of the green LED (A0): clear
//
// Circuit (Uno unplugged while wiring):
//   HC-SR04   VCC -> 5V, GND -> GND, Trig <- D12, Echo -> D13 (the Uno's L LED flickers with each echo)
//   LEDs      A0 -> 1k -> green LED -> GND, A1 -> 1k -> red LED -> GND. Nothing else on the breadboard
//   motors    nothing moves here, but every motor pin of the track map is driven low (the track rule)
//
// The LED rule: red below kNearMm, green above kFarMm, and between them the LED keeps what it showed. No reading
// lights red: the sensor cannot tell open space from a soft target or a loose wire, so the answer is "stop".
//
// pulseIn() waits for the echo, so the loop stops for up to kEchoTimeoutUs on each tick. With nothing to move that
// is harmless. With motors and an estop it is not: RangeSensor will time the echo with an interrupt instead.

#include <vnelab.h>

// Pins come from the track pin map in ../README.md.
constexpr uint8_t kTriggerPin = 12;
constexpr uint8_t kEchoPin = 13;
// The map gives A0 to the pot and A1 to the analog probe. Neither is wired in 09, so they drive the LEDs here.
// The LEDs can stay for 11, where the same band stops the car.
constexpr uint8_t kGreenPin = A0;
constexpr uint8_t kRedPin = A1;
constexpr uint8_t kMotorPins[] = {5, 6, 7, 8, 10, 11};
constexpr uint8_t kMotorPinCount = sizeof(kMotorPins) / sizeof(kMotorPins[0]);

// 16 Hz is 62500 us, a whole number. The HC-SR04 needs about 60 ms between pings: a late echo of the last ping would
// otherwise come back during this one and read as a close target.
constexpr unsigned long kRateHz = 16;
constexpr unsigned long kEchoTimeoutUs = 30000;  // About 5 m of round trip. The module is rated to about 4 m.
constexpr unsigned int kTriggerSettleUs = 2;     // Trig low first, so the pulse has a clean rising edge.
constexpr unsigned int kTriggerPulseUs = 10;     // The HC-SR04 needs at least 10 us high to start a ping.
static_assert(kEchoTimeoutUs < 1000000UL / kRateHz, "the wait for an echo must fit inside one tick");

// The filter, in whole numbers so vertexnova.lab.filters can repeat it exactly.
constexpr uint8_t kWindow = 5;
constexpr uint8_t kMinValid = 3;
static_assert(kMinValid >= 1 && kMinValid <= kWindow, "the filter needs 1 to kWindow valid readings");
constexpr long kSoundMps = 343;

// The LED band, in millimetres, as vertexnova.lab.ultrasonic.obstacle_near repeats it.
constexpr long kNearMm = 200;
constexpr long kFarMm = 300;
static_assert(kNearMm > 0 && kNearMm <= kFarMm, "the band needs near <= far");

vne::lab::RateLoop gRate(kRateHz);

unsigned int gRing[kWindow] = {};  // The last kWindow raw readings, 0 for no echo. All 0 at the start.
uint8_t gNext = 0;                 // Where the next reading goes.
bool gNear = true;                 // The LED state: red until a reading says the way is clear.

// One ping: a 10 us pulse on Trig starts a burst of 40 kHz sound, and Echo stays high for the round trip.
unsigned int ping() {
    digitalWrite(kTriggerPin, LOW);
    delayMicroseconds(kTriggerSettleUs);
    digitalWrite(kTriggerPin, HIGH);
    delayMicroseconds(kTriggerPulseUs);
    digitalWrite(kTriggerPin, LOW);
    // The timeout covers the wait for the rising edge too. It returns 0 when nothing came back in time.
    return static_cast<unsigned int>(pulseIn(kEchoPin, HIGH, kEchoTimeoutUs));
}

// The median of the valid readings in the ring, or 0 when fewer than kMinValid are valid. With an even count it takes
// the lower middle one, so the answer is always a reading the sensor gave.
unsigned int medianOfValid() {
    unsigned int sorted[kWindow];
    uint8_t count = 0;
    for (uint8_t i = 0; i < kWindow; ++i) {
        if (gRing[i] == 0) {
            continue;
        }
        // Insertion sort: five values, so nothing faster is worth the code.
        uint8_t j = count;
        while (j > 0 && sorted[j - 1] > gRing[i]) {
            sorted[j] = sorted[j - 1];
            --j;
        }
        sorted[j] = gRing[i];
        ++count;
    }
    if (count < kMinValid) {
        return 0;
    }
    return sorted[(count - 1) / 2];
}

// Runs once after power-on or reset.
void setup() {
    // Outputs first, in a safe state, then the inputs.
    for (uint8_t i = 0; i < kMotorPinCount; ++i) {
        pinMode(kMotorPins[i], OUTPUT);
        digitalWrite(kMotorPins[i], LOW);
    }
    pinMode(kTriggerPin, OUTPUT);
    digitalWrite(kTriggerPin, LOW);
    pinMode(kRedPin, OUTPUT);
    digitalWrite(kRedPin, HIGH);  // No reading yet: red.
    pinMode(kGreenPin, OUTPUT);
    digitalWrite(kGreenPin, LOW);
    pinMode(kEchoPin, INPUT);
    Serial.begin(115200);
    gRate.begin(micros());
}

// Runs forever after setup(): one ping, the filter, the LEDs and one telemetry line per tick.
void loop() {
    if (!gRate.tryTick(micros())) {
        return;
    }
    const unsigned long now_ms = millis();

    const unsigned int raw_us = ping();
    gRing[gNext] = raw_us;
    gNext = (gNext + 1) % kWindow;
    const unsigned int median_us = medianOfValid();
    const long mm = static_cast<long>(median_us) * kSoundMps / 2000;

    if (median_us == 0 || mm < kNearMm) {
        gNear = true;
    } else if (mm > kFarMm) {
        gNear = false;
    }  // Between kNearMm and kFarMm: keep what the LEDs show.
    digitalWrite(kRedPin, gNear ? HIGH : LOW);
    digitalWrite(kGreenPin, gNear ? LOW : HIGH);

    vne::lab::TelemetryLine line(Serial);
    line.add(F("t"), static_cast<long>(now_ms)).add(F("us"), static_cast<long>(raw_us));
    line.add(F("md"), static_cast<long>(median_us)).add(F("mm"), mm);
    line.add(F("rd"), digitalRead(kRedPin) == HIGH ? 1L : 0L);
    line.add(F("gn"), digitalRead(kGreenPin) == HIGH ? 1L : 0L);
    line.end();
}
