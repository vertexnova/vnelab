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
 * @file Arduino.h
 * @brief A small fake of the Arduino AVR core, so the vnelab arduino/ layer builds and runs on the host.
 *
 * Only what the library uses: pins, the ADC, the clock, pulseIn(), interrupts and Print. Pins hold their mode and
 * level, the clock moves only when a test moves it, and an interrupt fires only when a test fires it. Tests drive it
 * through arduino_fake.h. The names and values follow the real core.
 *
 * One difference to keep in mind: unsigned long is 64 bits on the host and 32 bits on the Uno. Wrap tests use the
 * host's maximum; unsigned subtraction behaves the same at any width.
 */

#include <stddef.h>
#include <stdint.h>

#define HIGH 0x1
#define LOW 0x0

#define INPUT 0x0
#define OUTPUT 0x1
#define INPUT_PULLUP 0x2

#define CHANGE 1
#define FALLING 2
#define RISING 3

#define digitalPinToInterrupt(p) ((p) == 2 ? 0 : ((p) == 3 ? 1 : -1))
#define constrain(amt, low, high) ((amt) < (low) ? (low) : ((amt) > (high) ? (high) : (amt)))

static const uint8_t A0 = 14;
static const uint8_t A1 = 15;
static const uint8_t A2 = 16;
static const uint8_t A3 = 17;
static const uint8_t A4 = 18;
static const uint8_t A5 = 19;

// Flash strings are plain strings on the host.
class __FlashStringHelper;
#define F(string_literal) (reinterpret_cast<const __FlashStringHelper*>(string_literal))

// The AVR status register and the interrupt switches. There is no concurrency in the fake: an interrupt runs only
// when a test calls fake::fireInterrupt().
extern volatile uint8_t SREG;
inline void cli() {}
inline void sei() {}
inline void noInterrupts() {}
inline void interrupts() {}

void pinMode(uint8_t pin, uint8_t mode);
void digitalWrite(uint8_t pin, uint8_t value);
int digitalRead(uint8_t pin);
int analogRead(uint8_t pin);
void analogWrite(uint8_t pin, int value);

unsigned long millis();
unsigned long micros();
void delayMicroseconds(unsigned int us);
unsigned long pulseIn(uint8_t pin, uint8_t state, unsigned long timeout = 1000000UL);

void attachInterrupt(uint8_t interrupt_number, void (*isr)(), int mode);

/** @brief The Arduino Print interface, with the overloads the library uses. */
class Print {
   public:
    virtual ~Print() = default;
    virtual size_t write(uint8_t c) = 0;

    size_t print(const __FlashStringHelper* text);
    size_t print(const char* text);
    size_t print(char c);
    size_t print(long value);
    size_t print(double value, int digits = 2);
    size_t println();
};
