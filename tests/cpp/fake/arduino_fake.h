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
 * @file arduino_fake.h
 * @brief The test side of the fake Arduino core: set inputs, move the clock, fire interrupts, read what was written.
 */

#include "Arduino.h"

#include <string>
#include <vector>

namespace fake {

/** @brief One write to a pin, in order: digitalWrite() or analogWrite(). */
struct PinWrite {
    uint8_t pin;
    int value;
    bool is_pwm;
};

/** @brief Put every pin back to INPUT and LOW, the clock to 0, and detach every interrupt. Call it in SetUp(). */
void reset();

/** @brief Set the clock. millis() is micros() / 1000. */
void setMicros(unsigned long now_us);
void advanceMs(unsigned long ms);
void advanceUs(unsigned long us);

/** @brief The level digitalRead() returns for an input pin. Unset, a pull-up pin reads HIGH and others LOW. */
void setInput(uint8_t pin, int level);

/** @brief What analogRead() returns for `pin` until set again. */
void setAnalog(uint8_t pin, int counts);

/** @brief What the next pulseIn() returns. 0 means no pulse before the timeout. */
void setPulseInUs(unsigned long pulse_us);

/** @return The timeout passed to the last pulseIn(). */
unsigned long lastPulseInTimeoutUs();

/** @brief Run the handler attached to interrupt `interrupt_number`, as the hardware would. */
void fireInterrupt(int interrupt_number);

/** @return The mode attached to interrupt `interrupt_number` (RISING, FALLING, CHANGE), or -1 for none. */
int interruptMode(int interrupt_number);

/** @return The pin's mode: INPUT, OUTPUT or INPUT_PULLUP. */
int mode(uint8_t pin);

/** @return The last level written to the pin (an analogWrite() of 0 is LOW, anything else HIGH). */
int level(uint8_t pin);

/** @return The last analogWrite() duty, or -1 after a digitalWrite() or none. */
int pwm(uint8_t pin);

/** @return Every write since reset() or clearWrites(), in order. */
const std::vector<PinWrite>& writes();
void clearWrites();

/** @brief A Print that keeps what it was given, for TelemetryLine tests. */
class StringPrint : public Print {
   public:
    size_t write(uint8_t c) override;
    std::string text;
};

}  // namespace fake
