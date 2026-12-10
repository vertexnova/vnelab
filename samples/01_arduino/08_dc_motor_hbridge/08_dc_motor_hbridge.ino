// 08_dc_motor_hbridge: one DC motor on an L298N, run forward, brake, reverse, brake, under the latched estop of 06.
// The Uno also samples the motor pack's voltage, to catch the sag when the motor pulls current.
//
//   t:12340,st:0,es:0,rs:0,ed:0,ph:0,d1:1,d2:0,en:160,bt:0,lo:610,av:612
//
// t    the board's millis()
// st   0 ARMED, 1 STOP (latched)
// es   1 while the estop contact is open (active)
// rs   1 while reset is held (debounced)
// ed   how many estop activations the interrupt counted, bounces included
// ph   0 forward, 1 brake, 2 reverse, 3 brake, 4 idle (armed, motor released, waiting for D4), 5 stopped
// d1   level of IN1 (D7) as read back from the pin
// d2   level of IN2 (D8) as read back from the pin
// en   the duty written to ENA (D5), 0 to 255
// bt   1 while the start button D4 is held (debounced)
// lo   lowest ADC count of the pack divider on A1 in this 20 ms window
// av   mean ADC count of the same samples. Volts at the pack = count * 2 * (Uno 5 V) / 1023
//
// Circuit (Uno unplugged and pack disconnected while wiring):
//   motor pack   + -> L298N 12V terminal, - -> L298N GND terminal. The Uno 5V pin never feeds the motor.
//   common       L298N GND -> Uno GND
//   motor        L298N OUT1 and OUT2
//   bridge       ENA <- D5 (the jumper cap on ENA removed), IN1 <- D7, IN2 <- D8, ENB <- D6 (held low, cap removed)
//   capacitor    100 uF across the 12V and GND terminals, long leg to +
//   divider      10k from the pack + to a node, 10k from the node to GND, node -> A1 (the pack must stay under 9 V)
//   estop        COM -> GND, NC -> D2 (as in 06). reset A3 -> GND. start button D4 -> GND (as in 01). lamp on A2.
//
// Release and brake are different. Release is the enable off: nothing drives and the shaft turns freely. Brake is
// both inputs high with the enable on: the motor's own terminals are shorted and it stops fast.
// A reset only re-arms. The motor stays released until the D4 button starts the cycle.
// There is no command timeout: the cycle runs on this board, so there is no host to go quiet.
// The timeout arrives with a host, in 02_raspberry_pi/04.

#include <vnelab.h>

// Pins come from the track pin map in ../README.md.
constexpr uint8_t kEstopPin = 2;  // Interrupt 0.
constexpr uint8_t kStartPin = 4;
constexpr uint8_t kEnablePin = 5;  // ENA, PWM on Timer0: it shares the timer with millis(), so its rate stays as it is.
constexpr uint8_t kIn1Pin = 7;
constexpr uint8_t kIn2Pin = 8;
constexpr uint8_t kSupplyPin = A1;
constexpr uint8_t kLampPin = A2;
constexpr uint8_t kResetPin = A3;
// Every motor pin of the map, motor B included. Nothing is wired to motor B, but its pins stay low.
constexpr uint8_t kMotorPins[] = {5, 6, 7, 8, 10, 11};
constexpr uint8_t kMotorPinCount = sizeof(kMotorPins) / sizeof(kMotorPins[0]);

constexpr bool kEstopNormallyClosed = true;
constexpr unsigned long kRateHz = 50;
constexpr unsigned long kDebounceMs = 20;
constexpr unsigned long kResetHoldMs = 1000;

// The cycle, in whole numbers so vertexnova.lab.motor can repeat it exactly.
constexpr unsigned long kPhaseMs = 1500;
constexpr int kRunPwm = 160;     // About 63 percent duty. Not 255: the first run should be gentle.
constexpr int kRampStepPwm = 8;  // Per tick: 0 to 160 in 0.4 s, so the start does not slam the supply.
constexpr int kBrakePwm = 255;   // A brake needs the enable fully on.
static_assert(kRampStepPwm > 0, "the speed must be able to change");
static_assert(kRunPwm > 0 && kRunPwm <= 255, "analogWrite takes 0 to 255");

// What the `ph` channel means. The four run phases go in order and wrap; forward and reverse never touch.
constexpr uint8_t kForward = 0;
constexpr uint8_t kBrakeAfterForward = 1;
constexpr uint8_t kReverse = 2;
constexpr uint8_t kBrakeAfterReverse = 3;
constexpr uint8_t kIdle = 4;
constexpr uint8_t kStopped = 5;

// Runs from the estop interrupt: no delay(), I2C or Serial. The enable goes first, so the bridge stops driving
// before anything else changes. digitalWrite() on D5 also disconnects the PWM from the pin.
void makeSafe() {
    for (uint8_t i = 0; i < kMotorPinCount; ++i) {
        digitalWrite(kMotorPins[i], LOW);
    }
}

vne::lab::Estop gEstop(kEstopPin, kEstopNormallyClosed, kResetHoldMs, makeSafe);
vne::lab::Button gReset(kResetPin, kDebounceMs);
vne::lab::Button gStart(kStartPin, kDebounceMs);
vne::lab::StatusLamp gLamp(kLampPin);
vne::lab::RateLoop gRate(kRateHz);

uint8_t gPhase = kIdle;
unsigned long gPhaseStartMs = 0;
int gPwm = 0;              // The duty written to ENA.
bool gWasLatched = false;  // The stop was latched on the previous tick.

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

// The four things the bridge can be told. A change of direction pins happens with the enable off: after a brake
// the enable is fully on, and the new direction would otherwise get full duty until the ramped duty is written.
void release() {
    digitalWrite(kEnablePin, LOW);
    digitalWrite(kIn1Pin, LOW);
    digitalWrite(kIn2Pin, LOW);
}

void setDirection(uint8_t in1, uint8_t in2) {
    if (digitalRead(kIn1Pin) != in1 || digitalRead(kIn2Pin) != in2) {
        digitalWrite(kEnablePin, LOW);
    }
    digitalWrite(kIn1Pin, in1);
    digitalWrite(kIn2Pin, in2);
}

void driveForward(int pwm) {
    setDirection(HIGH, LOW);
    analogWrite(kEnablePin, pwm);
}

void driveReverse(int pwm) {
    setDirection(LOW, HIGH);
    analogWrite(kEnablePin, pwm);
}

void brake() {
    digitalWrite(kIn1Pin, HIGH);
    digitalWrite(kIn2Pin, HIGH);
    digitalWrite(kEnablePin, HIGH);
}

// One tick of the speed command: toward the target by at most kRampStepPwm.
int rampPwm(int current, int target) {
    return current + constrain(target - current, -kRampStepPwm, kRampStepPwm);
}

// One tick of the cycle, with interrupts off and the stop not latched.
void stepCycle(unsigned long now_ms, bool start_pressed) {
    if (gPhase == kIdle) {
        // A start counts only on the tick after the re-arm: a reset alone never moves the motor.
        if (start_pressed && !gWasLatched) {
            gPhase = kForward;
            gPhaseStartMs = now_ms;
            gPwm = 0;
        }
    } else if (now_ms - gPhaseStartMs >= kPhaseMs) {
        gPhase = (gPhase + 1) % 4;
        gPhaseStartMs = now_ms;
        gPwm = 0;  // A fresh run phase starts from zero: never from the brake's 255.
    }

    switch (gPhase) {
        case kForward:
            gPwm = rampPwm(gPwm, kRunPwm);
            driveForward(gPwm);
            break;
        case kReverse:
            gPwm = rampPwm(gPwm, kRunPwm);
            driveReverse(gPwm);
            break;
        case kBrakeAfterForward:
        case kBrakeAfterReverse:
            gPwm = kBrakePwm;
            brake();
            break;
        default:
            gPwm = 0;
            release();
            break;
    }
}

// Runs once after power-on or reset.
void setup() {
    // Outputs first, in a safe state, then the inputs.
    for (uint8_t i = 0; i < kMotorPinCount; ++i) {
        pinMode(kMotorPins[i], OUTPUT);
    }
    makeSafe();
    gLamp.begin();
    gReset.begin();
    gStart.begin();
    gEstop.begin();
    Serial.begin(115200);
    gRate.begin(micros());
}

// Runs forever after setup(). The stop does not depend on anything below: the interrupt has already acted.
void loop() {
    if (!gRate.tryTick(micros())) {
        sampleSupply();  // Between ticks, watch the pack as fast as the ADC allows.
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

    gReset.update(now_ms);
    gStart.update(now_ms);
    gEstop.update(now_ms, gReset.isPressed());

    // Check the latch and drive the bridge with interrupts off: a stop that lands in between would be undone.
    noInterrupts();
    const vne::lab::Estop::Snapshot stop = gEstop.snapshot();
    if (stop.is_latched) {
        gPhase = kIdle;  // After a re-arm the motor waits for D4.
        gPwm = 0;
    } else {
        stepCycle(now_ms, gStart.hasPressEdge());
    }
    gWasLatched = stop.is_latched;
    const uint8_t phase = stop.is_latched ? kStopped : gPhase;
    const bool in1 = digitalRead(kIn1Pin) == HIGH;
    const bool in2 = digitalRead(kIn2Pin) == HIGH;
    const int duty = gPwm;
    interrupts();

    gLamp.setPattern(stop.is_latched ? vne::lab::StatusLamp::Pattern::eStop
                                     : vne::lab::StatusLamp::Pattern::eHeartbeat);
    gLamp.update(now_ms);

    vne::lab::TelemetryLine line(Serial);
    line.add(F("t"), static_cast<long>(now_ms)).add(F("st"), stop.is_latched ? 1L : 0L);
    line.add(F("es"), stop.is_active ? 1L : 0L).add(F("rs"), gReset.isPressed() ? 1L : 0L);
    line.add(F("ed"), static_cast<long>(stop.edges)).add(F("ph"), static_cast<long>(phase));
    line.add(F("d1"), in1 ? 1L : 0L).add(F("d2"), in2 ? 1L : 0L).add(F("en"), static_cast<long>(duty));
    line.add(F("bt"), gStart.isPressed() ? 1L : 0L).add(F("lo"), static_cast<long>(supply_low));
    line.add(F("av"), static_cast<long>(supply_mean));
    line.end();
}
