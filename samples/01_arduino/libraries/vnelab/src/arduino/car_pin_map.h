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
 * @file car_pin_map.h
 * @brief The pin map of the assembled smart car (ELEGOO Smart Robot Car V3.0 Plus): its shield fixes every pin.
 *
 * The bench map in pin_map.h is for the breadboard tasks. The car never uses it: its motorPinsBegin() drives D10,
 * which on the car is the right line sensor's output, and two outputs on one wire fight.
 *
 * The "Car pins" table in samples/01_arduino/README.md says the same thing for a reader at the bench. Change both
 * together. Born in samples/01_arduino/10_smart_car, step 1.
 */

#include <Arduino.h>

namespace vne {
namespace lab {
namespace car_pins {

constexpr uint8_t kLineLeft = 2;    ///< Line sensor, left. An input: the module drives it.
constexpr uint8_t kPanServo = 3;    ///< SG90 under the ultrasonic. The Servo library times it with Timer1.
constexpr uint8_t kLineMiddle = 4;  ///< Line sensor, middle. An input.
// The left and right below are ELEGOO's. Which side a channel drives depends on how the motor leads were plugged in:
// on our car channel A drives the right wheels, and 10_smart_car builds its sides from the measured wiring.
constexpr uint8_t kEna = 5;          ///< L298N ENA: left side enable, PWM on Timer0.
constexpr uint8_t kEnb = 6;          ///< L298N ENB: right side enable, PWM on Timer0.
constexpr uint8_t kIn1 = 7;          ///< L298N IN1: left side direction.
constexpr uint8_t kIn2 = 8;          ///< L298N IN2: left side direction.
constexpr uint8_t kIn3 = 9;          ///< L298N IN3: right side direction. Digital only: the Servo library owns its PWM.
constexpr uint8_t kLineRight = 10;   ///< Line sensor, right. An input: the pin the bench map would drive.
constexpr uint8_t kIn4 = 11;         ///< L298N IN4: right side direction.
constexpr uint8_t kIrReceiver = 12;  ///< IR receiver, read by IrReceiver on a pin-change interrupt (PCINT0 group).
constexpr uint8_t kLamp = 13;        ///< The on-board L LED: the car's status lamp.
constexpr uint8_t kEcho = A4;        ///< Ultrasonic echo. An input.
constexpr uint8_t kTrigger = A5;     ///< Ultrasonic trigger. RangeSensor::begin() makes it an output.

/** @brief Every H-bridge pin, enables first: a stop drops the enables before anything else changes. */
constexpr uint8_t kMotorPins[] = {kEna, kEnb, kIn1, kIn2, kIn3, kIn4};
constexpr uint8_t kMotorPinCount = sizeof(kMotorPins) / sizeof(kMotorPins[0]);

/**
 * @brief Make every H-bridge pin an output, driven low. Call it first in setup(), in every car sketch, even one that
 * moves no motor: a floating bridge input can spin a motor.
 */
void motorPinsBegin() noexcept;

/**
 * @brief Drive every H-bridge pin low.
 * @warning Safe to call from an interrupt.
 */
void motorPinsLow() noexcept;

}  // namespace car_pins
}  // namespace lab
}  // namespace vne
