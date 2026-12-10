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

#include "arduino/range_sensor.h"

namespace vne {
namespace lab {

namespace {

constexpr unsigned int kTriggerSettleUs = 2;  // Trig low first, so the pulse has a clean rising edge.
constexpr unsigned int kTriggerPulseUs = 10;  // The HC-SR04 needs at least 10 us high to start a ping.

}  // namespace

RangeSensor::RangeSensor(uint8_t trigger_pin, uint8_t echo_pin, unsigned long echo_timeout_us) noexcept
    : trigger_pin_{trigger_pin}
    , echo_pin_{echo_pin}
    , echo_timeout_us_{echo_timeout_us} {}

void RangeSensor::begin() noexcept {
    pinMode(trigger_pin_, OUTPUT);
    digitalWrite(trigger_pin_, LOW);
    pinMode(echo_pin_, INPUT);
}

unsigned int RangeSensor::ping() noexcept {
    digitalWrite(trigger_pin_, LOW);
    delayMicroseconds(kTriggerSettleUs);
    digitalWrite(trigger_pin_, HIGH);
    delayMicroseconds(kTriggerPulseUs);
    digitalWrite(trigger_pin_, LOW);
    // The timeout covers the wait for the rising edge too. pulseIn() returns 0 when nothing came back in time.
    const unsigned int echo_us = static_cast<unsigned int>(pulseIn(echo_pin_, HIGH, echo_timeout_us_));
    window_.push(echo_us);
    return echo_us;
}

}  // namespace lab
}  // namespace vne
