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

#include "core/obstacle_guard.h"

#include <gtest/gtest.h>

namespace vne {
namespace lab {

namespace {

constexpr long kStopMm = 200;
constexpr long kClearMm = 300;
constexpr float kCreep = 0.25f;
constexpr uint8_t kReleaseCalls = 25;  // 0.5 s at 50 Hz

}  // namespace

TEST(ObstacleGuardTest, PassesForwardWhenClear) {
    ObstacleGuard guard(kStopMm, kClearMm, kCreep, kReleaseCalls);

    const Twist twist = guard.limit({0.8f, 0.2f}, 1000);

    EXPECT_EQ(twist.v, 0.8f);
    EXPECT_EQ(twist.w, 0.2f);
    EXPECT_FALSE(guard.isBlocked());
}

TEST(ObstacleGuardTest, BlocksForwardBelowTheStopRange) {
    ObstacleGuard guard(kStopMm, kClearMm, kCreep, kReleaseCalls);

    const Twist twist = guard.limit({0.8f, 0.0f}, 199);

    EXPECT_EQ(twist.v, 0.0f);
    EXPECT_TRUE(guard.isBlocked());
}

TEST(ObstacleGuardTest, ATurnAndAReversePassWhileBlocked) {
    ObstacleGuard guard(kStopMm, kClearMm, kCreep, kReleaseCalls);
    guard.limit({0.5f, 0.0f}, 100);

    EXPECT_EQ(guard.limit({0.0f, 0.5f}, 100).w, 0.5f);
    EXPECT_EQ(guard.limit({-0.5f, 0.0f}, 100).v, -0.5f);
    EXPECT_EQ(guard.limit({0.5f, 0.5f}, 100).v, 0.0f);  // forward is cut, the turn stays
    EXPECT_EQ(guard.limit({0.5f, 0.5f}, 100).w, 0.5f);
}

TEST(ObstacleGuardTest, ClearsOnlyAboveTheClearRange) {
    ObstacleGuard guard(kStopMm, kClearMm, kCreep, kReleaseCalls);
    guard.limit({0.5f, 0.0f}, 150);

    EXPECT_EQ(guard.limit({0.5f, 0.0f}, 250).v, 0.0f);  // inside the band: still blocked
    EXPECT_EQ(guard.limit({0.5f, 0.0f}, 300).v, 0.0f);  // exactly the clear range: still blocked
    EXPECT_EQ(guard.limit({0.5f, 0.0f}, 301).v, 0.5f);
    EXPECT_FALSE(guard.isBlocked());
}

TEST(ObstacleGuardTest, DoesNotBlockInsideTheBandWhenItWasClear) {
    ObstacleGuard guard(kStopMm, kClearMm, kCreep, kReleaseCalls);

    EXPECT_EQ(guard.limit({0.5f, 0.0f}, 250).v, 0.5f);  // a wobble in the band does not block
    EXPECT_FALSE(guard.isBlocked());
}

TEST(ObstacleGuardTest, NoEchoCapsForwardAtTheCreep) {
    ObstacleGuard guard(kStopMm, kClearMm, kCreep, kReleaseCalls);

    EXPECT_EQ(guard.limit({0.8f, 0.0f}, 0).v, kCreep);
    EXPECT_EQ(guard.limit({0.1f, 0.0f}, 0).v, 0.1f);    // already slower than the creep
    EXPECT_EQ(guard.limit({-0.8f, 0.0f}, 0).v, -0.8f);  // a reverse is never capped
}

TEST(ObstacleGuardTest, AShortLossOfEchoKeepsABlock) {
    ObstacleGuard guard(kStopMm, kClearMm, kCreep, kReleaseCalls);
    guard.limit({0.5f, 0.0f}, 100);

    for (int i = 0; i < kReleaseCalls - 1; ++i) {
        EXPECT_EQ(guard.limit({0.5f, 0.0f}, 0).v, 0.0f) << "call " << i;  // too close to read is not clear
    }
    EXPECT_TRUE(guard.isBlocked());
}

// The bench run of avoid: a hand at 159 mm blocked forward, then the open room gave no echo for 16 s.
TEST(ObstacleGuardTest, NoEchoForTheReleaseCountReleasesABlockToTheCreep) {
    ObstacleGuard guard(kStopMm, kClearMm, kCreep, kReleaseCalls);
    guard.limit({0.5f, 0.0f}, 159);

    for (int i = 0; i < kReleaseCalls - 1; ++i) {
        guard.limit({0.5f, 0.0f}, 0);
    }
    EXPECT_EQ(guard.limit({0.5f, 0.0f}, 0).v, kCreep);
    EXPECT_FALSE(guard.isBlocked());
    EXPECT_EQ(guard.limit({0.5f, 0.0f}, 150).v, 0.0f);  // the next close echo blocks again at once
    EXPECT_TRUE(guard.isBlocked());
}

TEST(ObstacleGuardTest, AnEchoStartsTheNoEchoCountAgain) {
    ObstacleGuard guard(kStopMm, kClearMm, kCreep, kReleaseCalls);
    guard.limit({0.5f, 0.0f}, 100);

    for (int i = 0; i < kReleaseCalls - 1; ++i) {
        guard.limit({0.5f, 0.0f}, 0);
    }
    guard.limit({0.5f, 0.0f}, 250);  // an echo inside the band: still blocked, and the count starts over
    for (int i = 0; i < kReleaseCalls - 1; ++i) {
        EXPECT_EQ(guard.limit({0.5f, 0.0f}, 0).v, 0.0f) << "call " << i;
    }
    EXPECT_EQ(guard.limit({0.5f, 0.0f}, 0).v, kCreep);
}

TEST(ObstacleGuardTest, ResetStartsTheNoEchoCountAgain) {
    ObstacleGuard guard(kStopMm, kClearMm, kCreep, kReleaseCalls);
    guard.limit({0.5f, 0.0f}, 100);
    for (int i = 0; i < kReleaseCalls - 1; ++i) {
        guard.limit({0.5f, 0.0f}, 0);
    }

    guard.reset();
    guard.limit({0.5f, 0.0f}, 100);

    EXPECT_EQ(guard.limit({0.5f, 0.0f}, 0).v, 0.0f);  // one call of no echo after the new block, not 25
    EXPECT_TRUE(guard.isBlocked());
}

TEST(ObstacleGuardTest, ResetForgetsABlock) {
    ObstacleGuard guard(kStopMm, kClearMm, kCreep, kReleaseCalls);
    guard.limit({0.5f, 0.0f}, 100);

    guard.reset();

    EXPECT_FALSE(guard.isBlocked());
}

TEST(ObstacleGuardTest, AClearRangeBelowTheStopRangeIsRaisedToIt) {
    ObstacleGuard guard(300, 100, kCreep, kReleaseCalls);

    guard.limit({0.5f, 0.0f}, 250);
    EXPECT_TRUE(guard.isBlocked());
    EXPECT_EQ(guard.limit({0.5f, 0.0f}, 301).v, 0.5f);
}

}  // namespace lab
}  // namespace vne
