// 07_servo: a pot commands an SG90 servo on D9, under the latched estop of 06. The Uno also samples the servo's
// supply, to catch the dip when the servo pulls current.
//
//   t:12340,st:0,es:0,rs:0,n:0,ed:0,pot:512,us:1500,on:1,lo:508,av:511
//
// t    the board's millis()
// st   0 ARMED, 1 STOP (latched)
// es   1 while the estop contact is open (active)
// rs   1 while reset is held (debounced)
// n    how many times the stop latched since power-up
// ed   how many estop activations the interrupt counted, bounces included
// pot  ADC counts of the knob on A0, 0 to 1023
// us   the commanded pulse width in microseconds
// on   1 while pulses are sent to the servo
// lo   lowest ADC count of the supply divider on A1 in this 20 ms window
// av   mean ADC count of the same samples. Volts at the servo = count * 2 * (Uno 5 V) / 1023
//
// Circuit on two breadboards (Uno unplugged and servo supply off while wiring; NEVER run a + wire between them):
//   board B      the servo's 5 V on its rails: a bench supply at 5.0 V, or a power module jumpered to 5 V
//   common       board B - rail -> board A - rail (Uno GND)
//   servo        brown -> B -, red -> B +, orange -> D9
//   capacitor    across board B's rails, long leg to +
//   divider      on board B: 10k from + to a node, 10k from the node to -, node -> A1
//   pot          board A: outer legs -> Uno 5V and GND, wiper -> A0
//   estop        board A: COM -> GND, NC -> D2 (as in 06). reset button A3 -> GND. lamp on A2 (as in 00)
//
// There is no command timeout: the command is a knob on this board, so there is no host to go quiet.
// The timeout arrives with a host, in 02_raspberry_pi/04.

#include <Servo.h>
#include <vnelab.h>

// Pins come from the track pin map in ../README.md.
constexpr uint8_t kEstopPin = 2;  // Interrupt 0.
constexpr uint8_t kServoPin = 9;
constexpr uint8_t kPotPin = A0;
constexpr uint8_t kSupplyPin = A1;
constexpr uint8_t kLampPin = A2;
constexpr uint8_t kResetPin = A3;
// Motor pins from the pin map (task 08). Nothing is wired to them yet, but a driver plugged in early must not spin.
constexpr uint8_t kMotorPins[] = {5, 6, 7, 8, 10, 11};
constexpr uint8_t kMotorPinCount = sizeof(kMotorPins) / sizeof(kMotorPins[0]);

constexpr bool kEstopNormallyClosed = true;
constexpr unsigned long kRateHz = 50;  // One command per servo frame.
constexpr unsigned long kDebounceMs = 20;
constexpr unsigned long kResetHoldMs = 1000;

// The command rule, in whole microseconds so vertexnova.lab.servo can repeat it exactly. 700 to 2300 us is about
// 10 to 170 degrees on an SG90: the true ends differ from part to part, and driving past one stalls the motor.
constexpr int kMinPulseUs = 700;
constexpr int kMaxPulseUs = 2300;
constexpr int kMaxStepUs = 36;  // Per tick: about 180 degrees per second.
constexpr int kDeadbandUs = 8;  // The knob's noise must not make the servo buzz.
static_assert(kMinPulseUs >= 544 && kMaxPulseUs <= 2400, "outside the Servo library's pulse range");
static_assert(kMaxStepUs > 0, "the command must be able to move");

// Runs from the estop interrupt: no delay(), I2C or Serial. The motor pins go first.
//
// A servo pulse already under way is left to finish. Cutting it short sends a shorter pulse, which the servo reads as
// a new position and jumps to. The Servo library would end the pulse from its Timer1 interrupt, which cannot run
// inside this one, so wait here for the time it set in OCR1A: kMaxPulseUs at the most. This leans on the AVR library
// and on there being one servo. Then detach. detach() leaves the pin as it is, so drive it low.
Servo gServo;
void makeSafe() {
    for (uint8_t i = 0; i < kMotorPinCount; ++i) {
        digitalWrite(kMotorPins[i], LOW);
    }
    while (gServo.attached() && digitalRead(kServoPin) == HIGH && TCNT1 < OCR1A) {
    }
    gServo.detach();
    digitalWrite(kServoPin, LOW);
}

vne::lab::Estop gEstop(kEstopPin, kEstopNormallyClosed, kResetHoldMs, makeSafe);
vne::lab::Button gReset(kResetPin, kDebounceMs);
vne::lab::StatusLamp gLamp(kLampPin);
vne::lab::RateLoop gRate(kRateHz);

int gCommandUs = kMinPulseUs;  // The last pulse width commanded. Kept through a stop, so re-arming does not jump.

// The supply samples of the window that is running.
int gSupplyLow = 1023;
unsigned long gSupplySum = 0;
unsigned int gSupplyCount = 0;

void sampleSupply() {
    const int counts = analogRead(kSupplyPin);
    if (counts < gSupplyLow) {
        gSupplyLow = counts;
    }
    gSupplySum += counts;
    ++gSupplyCount;
}

int targetUs(int pot) {
    return kMinPulseUs + static_cast<int>(static_cast<long>(pot) * (kMaxPulseUs - kMinPulseUs) / 1023);
}

// One tick of the command: toward the target by at most kMaxStepUs, and not at all inside the deadband.
int slewUs(int current, int target) {
    const int error = target - current;
    if (abs(error) <= kDeadbandUs) {
        return current;
    }
    return current + constrain(error, -kMaxStepUs, kMaxStepUs);
}

// Runs once after power-on or reset.
void setup() {
    // Outputs first, in a safe state, then the inputs.
    for (uint8_t i = 0; i < kMotorPinCount; ++i) {
        pinMode(kMotorPins[i], OUTPUT);
    }
    pinMode(kServoPin, OUTPUT);
    makeSafe();
    gLamp.begin();
    gReset.begin();
    gEstop.begin();
    Serial.begin(115200);

    // Start the command where the knob is. The servo moves there at once: it reports no position, so there is
    // nowhere better to start from.
    gCommandUs = targetUs(analogRead(kPotPin));
    gRate.begin(micros());
}

// Runs forever after setup(). The stop does not depend on anything below: the interrupt has already acted.
void loop() {
    if (!gRate.tryTick(micros())) {
        sampleSupply();  // Between ticks, watch the supply as fast as the ADC allows.
        return;
    }
    const unsigned long now_ms = millis();
    if (gSupplyCount == 0) {
        sampleSupply();
    }
    const int supply_low = gSupplyLow;
    const int supply_mean = static_cast<int>(gSupplySum / gSupplyCount);
    gSupplyLow = 1023;
    gSupplySum = 0;
    gSupplyCount = 0;

    const int pot = analogRead(kPotPin);
    analogRead(kSupplyPin);  // The first read after changing ADC channel carries some of the last one: discard it.

    gReset.update(now_ms);
    gEstop.update(now_ms, gReset.isPressed());

    // Check the latch and drive the servo with interrupts off: a stop that lands in between would be undone.
    noInterrupts();
    if (!gEstop.isLatched()) {
        gCommandUs = slewUs(gCommandUs, targetUs(pot));
        gServo.writeMicroseconds(gCommandUs);
        if (!gServo.attached()) {
            gServo.attach(kServoPin);
        }
    }
    const bool pulses_on = gServo.attached();
    const vne::lab::Estop::Snapshot stop = gEstop.snapshot();
    interrupts();

    gLamp.setPattern(stop.is_latched ? vne::lab::StatusLamp::Pattern::eStop
                                     : vne::lab::StatusLamp::Pattern::eHeartbeat);
    gLamp.update(now_ms);

    vne::lab::TelemetryLine line(Serial);
    line.add(F("t"), static_cast<long>(now_ms)).add(F("st"), stop.is_latched ? 1L : 0L);
    line.add(F("es"), stop.is_active ? 1L : 0L).add(F("rs"), gReset.isPressed() ? 1L : 0L);
    line.add(F("n"), static_cast<long>(stop.stops)).add(F("ed"), static_cast<long>(stop.edges));
    line.add(F("pot"), static_cast<long>(pot)).add(F("us"), static_cast<long>(gCommandUs));
    line.add(F("on"), pulses_on ? 1L : 0L).add(F("lo"), static_cast<long>(supply_low));
    line.add(F("av"), static_cast<long>(supply_mean));
    line.end();
}
