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
 * @brief A twist (v, w) to two wheel commands, a wheel command to a signed duty, and DiffDrive, which does both
 * with a ramp every tick.
 *
 * A differential-drive base takes two numbers: forward speed v and turn rate w. Here both run from -1 to 1, an
 * action rather than a physical speed; the robot's measured speed and turn rate convert them to m/s and rad/s.
 * Positive w turns left (counter-clockwise seen from above): the left wheel slows, the right one speeds up.
 *
 * Plain C++11, no Arduino. Born in samples/01_arduino/10_smart_car, step 2.
 */

namespace vne {
namespace lab {

/**
 * @brief A body twist: forward speed v and turn rate w, each -1 to 1, positive w to the left.
 *
 * The one value every source of motion produces (a script, a remote, a line follower, a host), and the action space of
 * every later policy on the car. Nothing above it sees a duty or a pin.
 */
struct Twist {
    float v;
    float w;
};

/** @brief The signed duties of the two sides, -255 to 255, as HBridgeMotor::drive() takes them. */
struct WheelDuty {
    int left;
    int right;
};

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

/**
 * @brief A twist to two ramped signed duties, one tick at a time: mixDiffDrive(), dutyFromCommand() per side, then
 * rampToward() from the duties of the last tick.
 *
 * A reversal ramps down to exactly 0 for one tick, where HBridgeMotor::drive() releases the side, then up the other
 * way: the direction pins never flip under a duty. release() is the one way to
 * drop both duties at once: a stop, or the start of a new mode, so it never inherits the last mode's motion.
 *
 * @code
 * vne::lab::DiffDrive g_drive(60, 255, 8);
 * const vne::lab::WheelDuty duty = g_drive.update(twist);  // once per tick
 * g_left.drive(duty.left);
 * g_right.drive(duty.right);
 * @endcode
 */
class DiffDrive {
   public:
    /**
     * @param min_duty The deadband, from 0 to `max_duty`.
     * @param max_duty Full duty, at most 255.
     * @param ramp_step The most a duty moves in one tick, above 0.
     */
    DiffDrive(int min_duty, int max_duty, int ramp_step) noexcept;

    /** @brief One tick toward the duties of `target`. @return The duties to write now. */
    WheelDuty update(const Twist& target) noexcept;

    /** @brief Both duties to 0 at once, with no ramp. */
    void release() noexcept;

    /** @return The duties of the last update() or release(). */
    WheelDuty duty() const noexcept;

   private:
    int min_duty_;
    int max_duty_;
    int ramp_step_;
    WheelDuty duty_;
};

}  // namespace lab
}  // namespace vne
