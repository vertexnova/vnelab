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

// ir_receiver: the IrReceiver module in its smallest form. Every code the remote sends is printed as one line:
//
//   t_ms:5200,addr:0,cmd:70,rep:0
//
// t_ms the board's millis()
// addr the NEC address byte (0 for the ELEGOO remote)
// cmd  the NEC command byte, in decimal: 70 is 0x46, the up arrow
// rep  1 for the repeat a held key sends about every 108 ms, 0 for the first code of a press
//
// Use it to learn a remote: press each button and write down its cmd. The car's table is remote_keys.h in
// samples/01_arduino/10_smart_car.
//
// The receiver module of the ELEGOO shield sits on D12 (VCC, GND, signal). No other wiring, and the motors stay off.
// Open the Serial Monitor at 115200 baud, or run `vnelab-log <port>`.

#include <vnelab.h>

namespace car_pins = vne::lab::car_pins;

vne::lab::IrReceiver g_ir(car_pins::kIrReceiver);

// The sketch owns the vector: D8 to D13 are the PCINT0 group. Only D12 is enabled in it, so the other pins of the
// group cannot get here.
ISR(PCINT0_vect) {
    g_ir.onPinChange();
}

void setup() {
    // The bridge pins first, low: on the car a floating bridge input can spin a motor.
    car_pins::motorPinsBegin();
    Serial.begin(115200);
    g_ir.begin();
}

void loop() {
    vne::lab::NecCode code{0, 0, false};
    if (!g_ir.take(code)) {
        return;
    }
    vne::lab::TelemetryLine line(Serial);
    line.add(F("t_ms"), static_cast<long>(millis())).add(F("addr"), static_cast<long>(code.address));
    line.add(F("cmd"), static_cast<long>(code.command)).add(F("rep"), static_cast<long>(code.is_repeat ? 1 : 0));
    line.end();
}
