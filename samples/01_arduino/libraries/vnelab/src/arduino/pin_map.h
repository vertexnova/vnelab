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
 * @file pin_map.h
 * @brief The pin map of the 01_arduino breadboard tasks, so a later sketch never fights an earlier wire.
 *
 * The table in samples/01_arduino/README.md says the same thing for a reader at the bench. Change both together.
 * The numbers after each pin are the tasks that use it.
 */

#include <Arduino.h>

namespace vne {
namespace lab {
namespace pins {

constexpr uint8_t kEstop = 2;         ///< Estop contact to GND, interrupt 0 (06).
constexpr uint8_t kElbowServo = 3;    ///< Elbow servo signal (11).
constexpr uint8_t kButton = 4;        ///< Button to GND (01); the motor start button in 08.
constexpr uint8_t kMotorAEnable = 5;  ///< Motor A enable, PWM on Timer0 (08).
constexpr uint8_t kMotorBEnable = 6;  ///< Motor B enable, PWM on Timer0 (08).
constexpr uint8_t kMotorAIn1 = 7;     ///< Motor A direction (08).
constexpr uint8_t kMotorAIn2 = 8;     ///< Motor A direction (08).
constexpr uint8_t kServo = 9;         ///< Servo signal (07); the shoulder servo in 11.
constexpr uint8_t kMotorBIn1 = 10;    ///< Motor B direction (08).
constexpr uint8_t kMotorBIn2 = 11;    ///< Motor B direction (08); the Timer2 PWM test output of 04.
constexpr uint8_t kTrigger = 12;      ///< Ultrasonic trigger (09).
constexpr uint8_t kEcho = 13;         ///< Ultrasonic echo (09).
constexpr uint8_t kPot = A0;          ///< Potentiometer wiper (03).
constexpr uint8_t kProbe = A1;        ///< Analog probe (02), PWM loopback (04), supply divider (07, 08).
constexpr uint8_t kLamp = A2;         ///< Status lamp through 1 kohm (00).
constexpr uint8_t kReset = A3;        ///< Reset button to GND (06).
constexpr uint8_t kSda = A4;          ///< I2C data, for the LCD (06).
constexpr uint8_t kScl = A5;          ///< I2C clock, for the LCD (06).

/** @brief Every H-bridge pin, enables first: a stop drops the enables before anything else changes. */
constexpr uint8_t kMotorPins[] = {kMotorAEnable, kMotorBEnable, kMotorAIn1, kMotorAIn2, kMotorBIn1, kMotorBIn2};
constexpr uint8_t kMotorPinCount = sizeof(kMotorPins) / sizeof(kMotorPins[0]);

/**
 * @brief Make every H-bridge pin an output, driven low. Call it first in setup(), in every breadboard sketch from 06
 * on, even one that moves no motor: a floating bridge input can spin a motor.
 *
 * Not on the car (10_smart_car): its shield wires D10 to a line-sensor output, and this map drives D10. A car sketch
 * calls car_pins::motorPinsBegin() instead.
 */
void motorPinsBegin() noexcept;

/**
 * @brief Drive every H-bridge pin low.
 * @warning Safe to call from an interrupt: it is the usual body of an Estop make_safe() function.
 */
void motorPinsLow() noexcept;

}  // namespace pins
}  // namespace lab
}  // namespace vne
