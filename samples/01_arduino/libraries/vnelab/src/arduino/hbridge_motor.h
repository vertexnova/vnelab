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
 * @file hbridge_motor.h
 * @brief One DC motor on one channel of an L298N: direction on IN1 and IN2, speed as PWM on the enable.
 *
 * The bridge table: enable off is release (the shaft turns freely). Enable on with IN1 high and IN2 low is forward,
 * the opposite is reverse, and equal inputs brake (the motor's terminals are shorted and it stops fast).
 *
 * Born in samples/01_arduino/08_dc_motor_hbridge. It graduated here for 10_smart_car, which runs two of them.
 */

#include <Arduino.h>

namespace vne {
namespace lab {

/**
 * @brief One bridge channel.
 *
 * @code
 * vne::lab::HBridgeMotor g_motor(5, 7, 8);  // ENA, IN1, IN2
 * g_motor.begin();                          // in setup(): outputs, released
 * g_duty = vne::lab::rampToward(g_duty, 160, 8);  // core/ramp.h
 * g_motor.forward(g_duty);
 * @endcode
 *
 * The stop path does not go through this class: an Estop make_safe() drives every motor pin low with
 * vne::lab::pins::motorPinsLow(), from the interrupt.
 */
class HBridgeMotor {
   public:
    /**
     * @brief Create the channel. The pins are not touched until begin().
     * @param enable_pin The PWM enable (ENA or ENB), with its jumper cap removed.
     * @param in1_pin First direction input.
     * @param in2_pin Second direction input.
     */
    HBridgeMotor(uint8_t enable_pin, uint8_t in1_pin, uint8_t in2_pin) noexcept;

    /** @brief Make the three pins outputs, released. */
    void begin() noexcept;

    /** @brief Enable off, both inputs low: nothing drives and the shaft turns freely. */
    void release() noexcept;

    /** @brief Drive forward at `pwm` (0 to 255). */
    void forward(int pwm) noexcept;

    /** @brief Drive in reverse at `pwm` (0 to 255). */
    void reverse(int pwm) noexcept;

    /** @brief Both inputs high and the enable fully on: the motor stops fast. */
    void brake() noexcept;

    /**
     * @brief One signed duty for both direction and speed: forward above 0, reverse below, release at 0.
     *
     * A ramp on the signed duty passes through 0 on a reversal, so the motor is released for that tick.
     * @param signed_pwm -255 to 255. Anything beyond is clamped: analogWrite() keeps only the low 8 bits of a duty,
     *        so 300 would come out as 44.
     */
    void drive(int signed_pwm) noexcept;

    /** @return IN1 as read back from the pin. */
    bool isIn1High() const noexcept;

    /** @return IN2 as read back from the pin. */
    bool isIn2High() const noexcept;

   private:
    void setDirection(uint8_t in1, uint8_t in2) noexcept;

    uint8_t enable_pin_{0};
    uint8_t in1_pin_{0};
    uint8_t in2_pin_{0};
};

}  // namespace lab
}  // namespace vne
