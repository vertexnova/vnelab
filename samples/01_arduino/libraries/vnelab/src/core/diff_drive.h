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
 * @file diff_drive.h
 * @brief A twist (v, w) to two wheel commands, and a wheel command to a signed duty.
 *
 * A differential-drive base takes two numbers: forward speed v and turn rate w. Here both run from -1 to 1, an
 * action rather than a physical speed; the robot's measured speed and turn rate convert them to m/s and rad/s.
 * Positive w turns left (counter-clockwise seen from above): the left wheel slows, the right one speeds up.
 *
 * Plain C++11, no Arduino. Born in samples/01_arduino/10_smart_car, step 2.
 */

namespace vne {
namespace lab {

/** @brief The two wheel commands of a differential drive, each -1 to 1, positive forward. */
struct WheelCommand {
    float left;
    float right;
};

/**
 * @brief Mix a twist into wheel commands: left = v - w, right = v + w.
 *
 * v and w are clamped to -1..1 first, and a value that is not a number counts as 0. When one wheel would pass 1,
 * both are divided by the larger magnitude, so their ratio, and with it the arc, stays as commanded. Clipping only
 * the fast wheel would make the arc wider than asked.
 */
WheelCommand mixDiffDrive(float v, float w) noexcept;

/**
 * @brief One wheel command to a signed duty for HBridgeMotor::drive().
 *
 * 0 stays 0, a released wheel. Any other command, however small, is lifted to at least `min_duty`: below that the
 * gearbox's static friction and the bridge drop take the whole voltage, and the wheel does not turn (the deadband).
 * Above it the magnitude maps linearly from `min_duty` to `max_duty` at 1, rounded, with the command's sign. A
 * command past 1 or -1 is clamped, and one that is not a number gives 0.
 * @param min_duty The deadband, from 0 to `max_duty`.
 * @param max_duty Full duty, at most 255.
 */
int dutyFromCommand(float u, int min_duty, int max_duty) noexcept;

}  // namespace lab
}  // namespace vne
