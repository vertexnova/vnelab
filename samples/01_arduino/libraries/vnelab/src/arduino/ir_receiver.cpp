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

#include "arduino/ir_receiver.h"

#include <Arduino.h>

namespace vne {
namespace lab {

IrReceiver::IrReceiver(uint8_t pin) noexcept
    : pin_(pin)
    , last_level_(HIGH)
    , decoder_()
    , is_full_(false)
    , is_repeat_(false)
    , address_(0)
    , command_(0) {}

void IrReceiver::begin() noexcept {
    pinMode(pin_, INPUT);
    last_level_ = static_cast<uint8_t>(digitalRead(pin_));

    volatile uint8_t* const control = digitalPinToPCICR(pin_);
    volatile uint8_t* const mask = digitalPinToPCMSK(pin_);
    if (control == nullptr || mask == nullptr) {
        return;  // Not a pin with a pin-change interrupt.
    }
    const uint8_t sreg = SREG;
    cli();
    *mask = static_cast<uint8_t>(*mask | (1U << digitalPinToPCMSKbit(pin_)));
    PCIFR = static_cast<uint8_t>(1U << digitalPinToPCICRbit(pin_));  // Clear a flag left from before.
    *control = static_cast<uint8_t>(*control | (1U << digitalPinToPCICRbit(pin_)));
    SREG = sreg;
}

void IrReceiver::onPinChange() noexcept {
    const uint8_t level = static_cast<uint8_t>(digitalRead(pin_));
    if (level == last_level_) {
        return;  // Another pin of the same group changed.
    }
    last_level_ = level;
    if (level != LOW) {
        decoder_.onRisingEdge(micros());  // So a flicker inside a burst is not taken for a new edge.
        return;
    }

    NecCode code{0, 0, false};
    if (!decoder_.onFallingEdge(micros(), code)) {
        return;
    }
    if (is_full_ && !is_repeat_ && code.is_repeat) {
        return;  // Keep the press that has not been taken yet.
    }
    address_ = code.address;
    command_ = code.command;
    is_repeat_ = code.is_repeat;
    is_full_ = true;
}

bool IrReceiver::take(NecCode& out) noexcept {
    const uint8_t sreg = SREG;
    cli();
    const bool has_code = is_full_;
    if (has_code) {
        out.address = address_;
        out.command = command_;
        out.is_repeat = is_repeat_;
        is_full_ = false;
    }
    SREG = sreg;
    return has_code;
}

}  // namespace lab
}  // namespace vne
