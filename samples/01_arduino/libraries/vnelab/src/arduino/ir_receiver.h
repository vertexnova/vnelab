#pragma once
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

/**
 * @file ir_receiver.h
 * @brief An IR remote receiver on one pin, decoded with a pin-change interrupt and NecDecoder.
 *
 * The receiver module idles HIGH and pulls its output LOW for each burst of the 38 kHz carrier, so the code is in the
 * times between falling edges. A pin-change interrupt time-stamps each edge with micros(); the loop later takes whole
 * codes out of a one-slot mailbox. No timer is used, so the Servo library and the PWM pins are left alone.
 *
 * The sketch owns the interrupt vector, because a library that claims one breaks every sketch that wants it:
 *
 * @code
 * vne::lab::IrReceiver g_ir(12);
 * ISR(PCINT0_vect) { g_ir.onPinChange(); }  // D8-D13 are PCINT0, A0-A5 PCINT1, D0-D7 PCINT2
 * void setup() { g_ir.begin(); }
 * void loop() { vne::lab::NecCode code; if (g_ir.take(code)) { ... } }
 * @endcode
 *
 * @warning onPinChange() runs inside an interrupt. Do not call it from loop(), and keep the pin's group to this one
 * receiver or compare levels as it does: it reads the pin and ignores a change that leaves the level as it was.
 */

#include <stdint.h>

#include "core/nec_decoder.h"

namespace vne {
namespace lab {

class IrReceiver {
   public:
    /** @brief The pins are not touched until begin(). */
    explicit IrReceiver(uint8_t pin) noexcept;

    /** @brief Make the pin an input and enable its pin-change interrupt. */
    void begin() noexcept;

    /** @brief Call this from the pin's ISR. Reads the pin and decodes falling edges. @warning Interrupt context. */
    void onPinChange() noexcept;

    /**
     * @brief Take the newest code, if any.
     * @return true when `out` holds a code that had not been taken. A repeat never replaces a code still waiting, so
     *         the press itself is not lost if the loop is late.
     */
    bool take(NecCode& out) noexcept;

   private:
    uint8_t pin_;
    uint8_t last_level_;  // Interrupt only: the level at the last change.
    NecDecoder decoder_;  // Interrupt only.
    volatile bool is_full_;
    volatile bool is_repeat_;
    volatile uint8_t address_;
    volatile uint8_t command_;
};

}  // namespace lab
}  // namespace vne
