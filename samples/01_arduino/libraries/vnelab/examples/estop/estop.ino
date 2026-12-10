/* ---------------------------------------------------------------------
 * Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
 * Licensed under the Apache License, Version 2.0 (the "License")
 *
 * Author:    Ajeet Singh Yadav
 * Created:   December 2026
 *
 * Autodoc:   yes
 * ----------------------------------------------------------------------
 */

// estop: the Estop module in its smallest form. D5 stands for an actuator: it is high while armed and goes low from
// the interrupt on a stop. Hold reset for a second, with the estop closed, to arm again.
//
//   state:0,estop:0,stops:0,edges:0
//
// Circuit: normally-closed estop from D2 to GND, reset button from A3 to GND (no resistors), lamp on A2 as in
// samples/01_arduino/00_blink.

#include <vnelab.h>

constexpr uint8_t kOutputPin = 5;
constexpr bool kEstopNormallyClosed = true;
constexpr unsigned long kResetHoldMs = 1000;
constexpr unsigned long kDebounceMs = 20;
constexpr unsigned long kRateHz = 10;

void makeSafe() {
    digitalWrite(kOutputPin, LOW);
}

vne::lab::Estop g_estop(vne::lab::pins::kEstop, kEstopNormallyClosed, kResetHoldMs, makeSafe);
vne::lab::Button g_reset(vne::lab::pins::kReset, kDebounceMs);
vne::lab::StatusLamp g_lamp(vne::lab::pins::kLamp);
vne::lab::RateLoop g_rate(kRateHz);

void setup() {
    pinMode(kOutputPin, OUTPUT);
    makeSafe();
    g_lamp.begin();
    g_reset.begin();
    g_estop.begin();
    Serial.begin(115200);
    g_rate.begin(micros());
}

void loop() {
    const unsigned long now_ms = millis();
    g_reset.update(now_ms);
    g_lamp.update(now_ms);
    if (!g_rate.tryTick(micros())) {
        return;
    }
    g_estop.update(now_ms, g_reset.isPressed());

    // Drive the output only after checking the latch with interrupts off, so a stop cannot be undone.
    noInterrupts();
    if (!g_estop.isLatched()) {
        digitalWrite(kOutputPin, HIGH);
    }
    const vne::lab::Estop::Snapshot stop = g_estop.snapshot();
    interrupts();

    g_lamp.setPattern(stop.is_latched ? vne::lab::StatusLamp::Pattern::eStop
                                      : vne::lab::StatusLamp::Pattern::eHeartbeat);
    vne::lab::TelemetryLine line(Serial);
    line.add(F("state"), stop.is_latched ? 1L : 0L).add(F("estop"), stop.is_active ? 1L : 0L);
    line.add(F("stops"), static_cast<long>(stop.stops)).add(F("edges"), static_cast<long>(stop.edges));
    line.end();
}
