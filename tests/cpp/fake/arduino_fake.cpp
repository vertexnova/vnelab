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

#include "arduino_fake.h"

#include <math.h>
#include <stdio.h>

volatile uint8_t SREG = 0;
volatile uint8_t PCICR = 0;
volatile uint8_t PCIFR = 0;
volatile uint8_t PCMSK0 = 0;
volatile uint8_t PCMSK1 = 0;
volatile uint8_t PCMSK2 = 0;

namespace {

constexpr int kPinCount = 20;  // D0 to D13 and A0 to A5.
constexpr int kInterruptCount = 2;

struct PinState {
    int mode{INPUT};
    int out_level{LOW};
    int in_level{-1};  // -1: not set by the test.
    int pwm{-1};
    int analog{0};
};

PinState g_pins[kPinCount];
unsigned long g_now_us = 0;
unsigned long g_pulse_in_us = 0;
unsigned long g_last_timeout_us = 0;
void (*g_isrs[kInterruptCount])() = {nullptr, nullptr};
int g_isr_modes[kInterruptCount] = {-1, -1};
std::vector<fake::PinWrite> g_writes;

PinState* pinState(uint8_t pin) {
    return pin < kPinCount ? &g_pins[pin] : nullptr;
}

}  // namespace

// ---- The Arduino side --------------------------------------------------------------------------------------------

void pinMode(uint8_t pin, uint8_t mode) {
    if (PinState* state = pinState(pin)) {
        state->mode = mode;
    }
}

void digitalWrite(uint8_t pin, uint8_t value) {
    if (PinState* state = pinState(pin)) {
        state->out_level = value == LOW ? LOW : HIGH;
        state->pwm = -1;
        g_writes.push_back({pin, state->out_level, false});
    }
}

int digitalRead(uint8_t pin) {
    const PinState* state = pinState(pin);
    if (state == nullptr) {
        return LOW;
    }
    if (state->mode == OUTPUT) {
        return state->out_level;  // As on the AVR: reading an output pin returns its latch.
    }
    if (state->in_level != -1) {
        return state->in_level;
    }
    return state->mode == INPUT_PULLUP ? HIGH : LOW;
}

int analogRead(uint8_t pin) {
    const PinState* state = pinState(pin);
    return state == nullptr ? 0 : state->analog;
}

void analogWrite(uint8_t pin, int value) {
    if (PinState* state = pinState(pin)) {
        state->mode = OUTPUT;
        state->pwm = value;
        state->out_level = value == 0 ? LOW : HIGH;
        g_writes.push_back({pin, value, true});
    }
}

unsigned long millis() {
    return g_now_us / 1000UL;
}

unsigned long micros() {
    return g_now_us;
}

void delayMicroseconds(unsigned int us) {
    g_now_us += us;
}

unsigned long pulseIn(uint8_t /*pin*/, uint8_t /*state*/, unsigned long timeout) {
    g_last_timeout_us = timeout;
    return g_pulse_in_us;
}

void attachInterrupt(uint8_t interrupt_number, void (*isr)(), int mode) {
    if (interrupt_number < kInterruptCount) {
        g_isrs[interrupt_number] = isr;
        g_isr_modes[interrupt_number] = mode;
    }
}

size_t Print::print(const __FlashStringHelper* text) {
    return print(reinterpret_cast<const char*>(text));
}

size_t Print::print(const char* text) {
    size_t count = 0;
    while (*text != '\0') {
        count += write(static_cast<uint8_t>(*text++));
    }
    return count;
}

size_t Print::print(char c) {
    return write(static_cast<uint8_t>(c));
}

size_t Print::print(long value) {
    char buffer[24];
    snprintf(buffer, sizeof(buffer), "%ld", value);
    return print(static_cast<const char*>(buffer));
}

// The same algorithm as the AVR core's Print::printFloat, so the digits match the board's.
size_t Print::print(double value, int digits) {
    if (isnan(value)) {
        return print("nan");
    }
    if (isinf(value)) {
        return print("inf");
    }
    if (value > 4294967040.0 || value < -4294967040.0) {
        return print("ovf");
    }
    size_t count = 0;
    if (value < 0.0) {
        count += print('-');
        value = -value;
    }
    double rounding = 0.5;
    for (int i = 0; i < digits; ++i) {
        rounding /= 10.0;
    }
    value += rounding;
    const unsigned long whole = static_cast<unsigned long>(value);
    double remainder = value - static_cast<double>(whole);
    count += print(static_cast<long>(whole));
    if (digits > 0) {
        count += print('.');
    }
    while (digits-- > 0) {
        remainder *= 10.0;
        const unsigned int digit = static_cast<unsigned int>(remainder);
        count += print(static_cast<long>(digit));
        remainder -= digit;
    }
    return count;
}

size_t Print::println() {
    return print("\r\n");
}

// ---- The test side -----------------------------------------------------------------------------------------------

namespace fake {

void reset() {
    for (PinState& state : g_pins) {
        state = PinState{};
    }
    g_now_us = 0;
    g_pulse_in_us = 0;
    g_last_timeout_us = 0;
    for (int i = 0; i < kInterruptCount; ++i) {
        g_isrs[i] = nullptr;
        g_isr_modes[i] = -1;
    }
    g_writes.clear();
    SREG = 0;
    PCICR = 0;
    PCIFR = 0;
    PCMSK0 = 0;
    PCMSK1 = 0;
    PCMSK2 = 0;
}

void setMicros(unsigned long now_us) {
    g_now_us = now_us;
}

void advanceMs(unsigned long ms) {
    g_now_us += ms * 1000UL;
}

void advanceUs(unsigned long us) {
    g_now_us += us;
}

void setInput(uint8_t pin, int level) {
    if (PinState* state = pinState(pin)) {
        state->in_level = level;
    }
}

void setAnalog(uint8_t pin, int counts) {
    if (PinState* state = pinState(pin)) {
        state->analog = counts;
    }
}

void setPulseInUs(unsigned long pulse_us) {
    g_pulse_in_us = pulse_us;
}

unsigned long lastPulseInTimeoutUs() {
    return g_last_timeout_us;
}

void fireInterrupt(int interrupt_number) {
    if (interrupt_number >= 0 && interrupt_number < kInterruptCount && g_isrs[interrupt_number] != nullptr) {
        g_isrs[interrupt_number]();
    }
}

int interruptMode(int interrupt_number) {
    return interrupt_number >= 0 && interrupt_number < kInterruptCount ? g_isr_modes[interrupt_number] : -1;
}

int mode(uint8_t pin) {
    const PinState* state = pinState(pin);
    return state == nullptr ? -1 : state->mode;
}

int level(uint8_t pin) {
    const PinState* state = pinState(pin);
    return state == nullptr ? -1 : state->out_level;
}

int pwm(uint8_t pin) {
    const PinState* state = pinState(pin);
    return state == nullptr ? -1 : state->pwm;
}

const std::vector<PinWrite>& writes() {
    return g_writes;
}

void clearWrites() {
    g_writes.clear();
}

size_t StringPrint::write(uint8_t c) {
    text.push_back(static_cast<char>(c));
    return 1;
}

}  // namespace fake
