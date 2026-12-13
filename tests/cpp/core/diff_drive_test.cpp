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

#include "core/diff_drive.h"

#include <gtest/gtest.h>

#include <limits>

namespace vne {
namespace lab {

namespace {

constexpr int kMinDuty = 60;  // The smart car's starting guess, as in 10_smart_car.ino.
constexpr int kMaxDuty = 255;
constexpr float kTolerance = 1e-5f;
const float kNotANumber = std::numeric_limits<float>::quiet_NaN();

}  // namespace

TEST(DiffDriveTest, StraightGivesEqualWheels) {
    const WheelCommand wheels = mixDiffDrive(0.5f, 0.0f);

    EXPECT_NEAR(wheels.left, 0.5f, kTolerance);
    EXPECT_NEAR(wheels.right, 0.5f, kTolerance);
}

TEST(DiffDriveTest, SpinGivesOppositeWheels) {
    const WheelCommand wheels = mixDiffDrive(0.0f, 0.5f);

    EXPECT_NEAR(wheels.left, -0.5f, kTolerance);
    EXPECT_NEAR(wheels.right, 0.5f, kTolerance);
}

TEST(DiffDriveTest, PositiveTurnIsToTheLeft) {
    const WheelCommand left_turn = mixDiffDrive(0.5f, 0.2f);
    const WheelCommand right_turn = mixDiffDrive(0.5f, -0.2f);

    EXPECT_GT(left_turn.right, left_turn.left);
    EXPECT_GT(right_turn.left, right_turn.right);
}

TEST(DiffDriveTest, ScalesBothWheelsToKeepTheArc) {
    // 0.3 and 1.3 before scaling: both divided by 1.3, so the right wheel stays 13/3 times the left.
    const WheelCommand wheels = mixDiffDrive(0.8f, 0.5f);

    EXPECT_NEAR(wheels.left, 0.3f / 1.3f, kTolerance);
    EXPECT_NEAR(wheels.right, 1.0f, kTolerance);
    EXPECT_NEAR(wheels.right / wheels.left, 1.3f / 0.3f, 1e-4f);
}

TEST(DiffDriveTest, ClampsTheTwistFirst) {
    const WheelCommand fast = mixDiffDrive(2.0f, 0.0f);
    const WheelCommand spin = mixDiffDrive(0.0f, -3.0f);

    EXPECT_NEAR(fast.left, 1.0f, kTolerance);
    EXPECT_NEAR(fast.right, 1.0f, kTolerance);
    EXPECT_NEAR(spin.left, 1.0f, kTolerance);
    EXPECT_NEAR(spin.right, -1.0f, kTolerance);
}

TEST(DiffDriveTest, NoWheelEverPassesOne) {
    for (int i = -6; i <= 6; ++i) {
        for (int j = -6; j <= 6; ++j) {
            const float v = 0.25f * static_cast<float>(i);
            const float w = 0.25f * static_cast<float>(j);
            const WheelCommand wheels = mixDiffDrive(v, w);

            EXPECT_LE(wheels.left, 1.0f + kTolerance) << "v " << v << ", w " << w;
            EXPECT_GE(wheels.left, -1.0f - kTolerance) << "v " << v << ", w " << w;
            EXPECT_LE(wheels.right, 1.0f + kTolerance) << "v " << v << ", w " << w;
            EXPECT_GE(wheels.right, -1.0f - kTolerance) << "v " << v << ", w " << w;
        }
    }
}

TEST(DiffDriveTest, NotANumberCountsAsStill) {
    const WheelCommand bad_v = mixDiffDrive(kNotANumber, 0.0f);
    const WheelCommand bad_w = mixDiffDrive(0.5f, kNotANumber);

    EXPECT_EQ(bad_v.left, 0.0f);
    EXPECT_EQ(bad_v.right, 0.0f);
    EXPECT_NEAR(bad_w.left, 0.5f, kTolerance);
    EXPECT_NEAR(bad_w.right, 0.5f, kTolerance);
}

TEST(DiffDriveTest, ZeroDutyStaysZero) {
    EXPECT_EQ(dutyFromCommand(0.0f, kMinDuty, kMaxDuty), 0);
    EXPECT_EQ(dutyFromCommand(-0.0f, kMinDuty, kMaxDuty), 0);
}

TEST(DiffDriveTest, FullCommandIsFullDutyEitherWay) {
    EXPECT_EQ(dutyFromCommand(1.0f, kMinDuty, kMaxDuty), 255);
    EXPECT_EQ(dutyFromCommand(-1.0f, kMinDuty, kMaxDuty), -255);
}

TEST(DiffDriveTest, HalfCommandIsHalfwayAboveTheDeadband) {
    // 60 + 0.5 x 195 = 157.5, rounded to 158.
    EXPECT_EQ(dutyFromCommand(0.5f, kMinDuty, kMaxDuty), 158);
    EXPECT_EQ(dutyFromCommand(-0.5f, kMinDuty, kMaxDuty), -158);
}

TEST(DiffDriveTest, ASmallCommandJumpsTheDeadband) {
    EXPECT_EQ(dutyFromCommand(0.01f, kMinDuty, kMaxDuty), 62);
    EXPECT_EQ(dutyFromCommand(-0.01f, kMinDuty, kMaxDuty), -62);
    EXPECT_EQ(dutyFromCommand(1e-6f, kMinDuty, kMaxDuty), kMinDuty);
}

TEST(DiffDriveTest, ACommandPastOneIsClamped) {
    EXPECT_EQ(dutyFromCommand(1.5f, kMinDuty, kMaxDuty), 255);
    EXPECT_EQ(dutyFromCommand(-1.5f, kMinDuty, kMaxDuty), -255);
}

TEST(DiffDriveTest, WithNoDeadbandTheDutyIsLinear) {
    EXPECT_EQ(dutyFromCommand(0.2f, 0, kMaxDuty), 51);
    EXPECT_EQ(dutyFromCommand(-0.2f, 0, kMaxDuty), -51);
}

TEST(DiffDriveTest, NotANumberGivesZeroDuty) {
    EXPECT_EQ(dutyFromCommand(kNotANumber, kMinDuty, kMaxDuty), 0);
}

TEST(DiffDriveTest, TheClassRampsTowardTheTargetDuty) {
    DiffDrive drive(kMinDuty, kMaxDuty, 8);

    const WheelDuty first = drive.update({0.5f, 0.0f});
    EXPECT_EQ(first.left, 8);
    EXPECT_EQ(first.right, 8);

    WheelDuty duty = first;
    int ticks = 1;
    while (duty.left != 158 && ticks < 100) {
        duty = drive.update({0.5f, 0.0f});
        ++ticks;
    }
    EXPECT_EQ(ticks, 20);  // 158 in steps of 8: 0.4 s at 50 Hz.
    EXPECT_EQ(duty.right, 158);
}

TEST(DiffDriveTest, AReversalStopsAtZeroForOneTick) {
    // 158 - 19 x 8 = 6, and a plain ramp would go on to -2. The direction change holds 0 for a tick first.
    DiffDrive drive(kMinDuty, kMaxDuty, 8);
    for (int i = 0; i < 30; ++i) {
        drive.update({0.5f, 0.0f});
    }

    bool passed_zero = false;
    for (int i = 0; i < 60; ++i) {
        const WheelDuty duty = drive.update({-0.5f, 0.0f});
        passed_zero = passed_zero || duty.left == 0;
    }

    EXPECT_TRUE(passed_zero);
    EXPECT_EQ(drive.duty().left, -158);
}

TEST(DiffDriveTest, ReleaseDropsBothDutiesAtOnce) {
    DiffDrive drive(kMinDuty, kMaxDuty, 8);
    for (int i = 0; i < 30; ++i) {
        drive.update({0.0f, 0.5f});
    }

    drive.release();

    EXPECT_EQ(drive.duty().left, 0);
    EXPECT_EQ(drive.duty().right, 0);
    EXPECT_EQ(drive.update({0.0f, 0.5f}).right, 8);  // and the next motion ramps from rest
}

TEST(DiffDriveTest, TheClassTreatsNotANumberAsStill) {
    DiffDrive drive(kMinDuty, kMaxDuty, 8);

    const WheelDuty duty = drive.update({kNotANumber, kNotANumber});

    EXPECT_EQ(duty.left, 0);
    EXPECT_EQ(duty.right, 0);
}

}  // namespace lab
}  // namespace vne
