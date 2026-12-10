// estop: the VneLab Estop module in its smallest form. D5 stands for an actuator: it is high while armed and goes
// low from the interrupt on a stop. Hold reset for a second, with the estop closed, to arm again.
//
//   state:0,estop:0,stops:0,edges:0
//
// Circuit: normally-closed estop from D2 to GND, reset button from A3 to GND (no resistors), lamp on A2 as in
// samples/01_arduino/00_blink.

#include <VneLab.h>

constexpr uint8_t kEstopPin = 2;
constexpr uint8_t kOutputPin = 5;
constexpr uint8_t kResetPin = A3;
constexpr uint8_t kLampPin = A2;

void makeSafe() {
    digitalWrite(kOutputPin, LOW);
}

vne::lab::Estop gEstop(kEstopPin, true, 1000, makeSafe);
vne::lab::Button gReset(kResetPin, 20);
vne::lab::StatusLamp gLamp(kLampPin);
vne::lab::RateLoop gRate(10);

void setup() {
    pinMode(kOutputPin, OUTPUT);
    makeSafe();
    gLamp.begin();
    gReset.begin();
    gEstop.begin();
    Serial.begin(115200);
    gRate.begin();
}

void loop() {
    const unsigned long now_ms = millis();
    gReset.update(now_ms);
    gLamp.update(now_ms);
    if (!gRate.due()) {
        return;
    }
    gEstop.update(now_ms, gReset.pressed());

    // Drive the output only after checking the latch with interrupts off, so a stop cannot be undone.
    noInterrupts();
    if (!gEstop.latched()) {
        digitalWrite(kOutputPin, HIGH);
    }
    const vne::lab::Estop::Snapshot stop = gEstop.snapshot();
    interrupts();

    gLamp.setPattern(stop.latched ? vne::lab::StatusLamp::kStop : vne::lab::StatusLamp::kHeartbeat);
    vne::lab::TelemetryLine line(Serial);
    line.add(F("state"), stop.latched ? 1L : 0L).add(F("estop"), stop.active ? 1L : 0L);
    line.add(F("stops"), static_cast<long>(stop.stops)).add(F("edges"), static_cast<long>(stop.edges));
    line.end();
}
