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
 * @file pid.h
 * @brief A PID controller: output = kp x error + ki x integral + kd x change of error.
 *
 * Three guards keep it safe on a robot. The integral is clamped, so a long error cannot wind up and overshoot later.
 * The derivative is skipped on the first update after a reset, where there is no earlier error and a kick would be
 * nonsense. The output is clamped to the actuator's range. A step of zero or negative time changes nothing, and an
 * error that is not a number counts as 0.
 *
 * Plain C++11, no Arduino. Born in samples/01_arduino/10_smart_car.
 */

namespace vne {
namespace lab {

/**
 * @code
 * vne::lab::Pid g_pid(0.8f, 0.0f, 0.02f, 0.8f, 0.5f);
 * const float turn = g_pid.update(error, 0.02f);  // once per tick, dt in seconds
 * @endcode
 */
class Pid {
   public:
    /**
     * @param output_limit The output stays within plus and minus this.
     * @param integral_limit The integral (error x seconds) stays within plus and minus this.
     */
    Pid(float kp, float ki, float kd, float output_limit, float integral_limit) noexcept;

    /** @brief One step. @return The clamped output for `error` after `dt_s` seconds. */
    float update(float error, float dt_s) noexcept;

    /** @brief Forget the integral and the last error, for a new run. */
    void reset() noexcept;

   private:
    float kp_;
    float ki_;
    float kd_;
    float output_limit_;
    float integral_limit_;
    float integral_;
    float last_error_;
    bool has_last_;
};

}  // namespace lab
}  // namespace vne
