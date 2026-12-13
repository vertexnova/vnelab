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

#include "core/pid.h"

#include <gtest/gtest.h>

#include <limits>

namespace vne {
namespace lab {

namespace {

constexpr float kDt = 0.02f;

}  // namespace

TEST(PidTest, ProportionalOnlyScalesTheError) {
    Pid pid(2.0f, 0.0f, 0.0f, 10.0f, 10.0f);

    EXPECT_FLOAT_EQ(pid.update(0.25f, kDt), 0.5f);
    EXPECT_FLOAT_EQ(pid.update(-0.5f, kDt), -1.0f);
}

TEST(PidTest, TheIntegralAccumulatesErrorTimesTime) {
    Pid pid(0.0f, 1.0f, 0.0f, 10.0f, 10.0f);

    float out = 0.0f;
    for (int i = 0; i < 50; ++i) {
        out = pid.update(1.0f, kDt);  // 1.0 for one second
    }

    EXPECT_NEAR(out, 1.0f, 1e-4f);
}

TEST(PidTest, TheIntegralIsClampedSoItCannotWindUp) {
    Pid pid(0.0f, 1.0f, 0.0f, 10.0f, 0.5f);

    for (int i = 0; i < 1000; ++i) {
        pid.update(1.0f, kDt);
    }

    EXPECT_FLOAT_EQ(pid.update(1.0f, kDt), 0.5f);
    // And it unwinds at once when the error flips, rather than after a long overshoot.
    float out = 0.0f;
    for (int i = 0; i < 50; ++i) {
        out = pid.update(-1.0f, kDt);
    }
    EXPECT_NEAR(out, -0.5f, 1e-4f);
}

TEST(PidTest, TheDerivativeHasNoKickOnTheFirstUpdate) {
    Pid pid(0.0f, 0.0f, 1.0f, 10.0f, 10.0f);

    EXPECT_FLOAT_EQ(pid.update(1.0f, kDt), 0.0f);
    EXPECT_FLOAT_EQ(pid.update(1.5f, kDt), 10.0f);  // 0.5 / 0.02 = 25, clamped to the output limit of 10
}

TEST(PidTest, TheDerivativeIsTheChangeOfErrorPerSecond) {
    Pid pid(0.0f, 0.0f, 0.1f, 100.0f, 10.0f);
    pid.update(0.0f, kDt);

    EXPECT_NEAR(pid.update(0.5f, kDt), 0.1f * 0.5f / kDt, 1e-3f);
}

TEST(PidTest, TheOutputIsClamped) {
    Pid pid(10.0f, 0.0f, 0.0f, 0.8f, 1.0f);

    EXPECT_FLOAT_EQ(pid.update(1.0f, kDt), 0.8f);
    EXPECT_FLOAT_EQ(pid.update(-1.0f, kDt), -0.8f);
}

TEST(PidTest, ResetForgetsTheIntegralAndTheLastError) {
    Pid pid(0.0f, 1.0f, 1.0f, 100.0f, 10.0f);
    for (int i = 0; i < 20; ++i) {
        pid.update(1.0f, kDt);
    }

    pid.reset();

    // After a reset the first update has no integral history and no derivative kick: only error x dt.
    EXPECT_NEAR(pid.update(1.0f, kDt), 1.0f * kDt, 1e-5f);
}

TEST(PidTest, ANonPositiveStepChangesNothing) {
    Pid pid(1.0f, 1.0f, 1.0f, 100.0f, 10.0f);
    pid.update(1.0f, kDt);

    EXPECT_FLOAT_EQ(pid.update(2.0f, 0.0f), 2.0f);  // only the proportional part
    EXPECT_FLOAT_EQ(pid.update(2.0f, -1.0f), 2.0f);
}

TEST(PidTest, ANotANumberErrorCountsAsZero) {
    Pid pid(1.0f, 1.0f, 0.0f, 100.0f, 10.0f);

    EXPECT_FLOAT_EQ(pid.update(std::numeric_limits<float>::quiet_NaN(), kDt), 0.0f);
    EXPECT_FLOAT_EQ(pid.update(0.0f, kDt), 0.0f);  // the integral was not poisoned
}

}  // namespace lab
}  // namespace vne
