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

#include "core/line_follower.h"

#include <gtest/gtest.h>

namespace vne {
namespace lab {

namespace {

constexpr float kDt = 0.02f;
const LineConfig kConfig = {0.3f, 0.5f, 0.8f, 0.0f, 0.0f, 0.8f, 1000};

}  // namespace

TEST(LinePositionTest, TheFiveOnLinePositions) {
    EXPECT_FLOAT_EQ(linePosition(true, false, false, 0.0f), -1.0f);
    EXPECT_FLOAT_EQ(linePosition(true, true, false, 0.0f), -0.5f);
    EXPECT_FLOAT_EQ(linePosition(false, true, false, 0.0f), 0.0f);
    EXPECT_FLOAT_EQ(linePosition(false, true, true, 0.0f), 0.5f);
    EXPECT_FLOAT_EQ(linePosition(false, false, true, 0.0f), 1.0f);
}

TEST(LinePositionTest, AWideMarkOrACrossingIsCentred) {
    EXPECT_FLOAT_EQ(linePosition(true, true, true, 0.8f), 0.0f);
    EXPECT_FLOAT_EQ(linePosition(true, false, true, -0.8f), 0.0f);
}

TEST(LinePositionTest, NoLineKeepsTheSideItWasLastSeenOn) {
    EXPECT_FLOAT_EQ(linePosition(false, false, false, -0.5f), -1.0f);
    EXPECT_FLOAT_EQ(linePosition(false, false, false, 0.5f), 1.0f);
    EXPECT_FLOAT_EQ(linePosition(false, false, false, 0.0f), 0.0f);
}

TEST(LineFollowerTest, CentredDrivesStraightAtCruise) {
    LineFollower follower(kConfig);
    follower.reset(0);

    const Twist twist = follower.update(false, true, false, kDt, 20);

    EXPECT_FLOAT_EQ(twist.v, 0.3f);
    EXPECT_FLOAT_EQ(twist.w, 0.0f);
    EXPECT_FALSE(follower.isSearching());
}

TEST(LineFollowerTest, ALineOnTheLeftTurnsLeftAndOnTheRightTurnsRight) {
    LineFollower follower(kConfig);
    follower.reset(0);

    const Twist left = follower.update(true, false, false, kDt, 20);
    follower.reset(0);
    const Twist right = follower.update(false, false, true, kDt, 20);

    EXPECT_GT(left.w, 0.0f);  // w is positive to the left
    EXPECT_LT(right.w, 0.0f);
    EXPECT_FLOAT_EQ(left.w, -right.w);
}

TEST(LineFollowerTest, SlowsInACurve) {
    LineFollower follower(kConfig);
    follower.reset(0);

    EXPECT_FLOAT_EQ(follower.update(false, true, true, kDt, 20).v, 0.3f * 0.75f);  // position 0.5
    EXPECT_FLOAT_EQ(follower.update(false, false, true, kDt, 40).v, 0.3f * 0.5f);  // position 1
}

TEST(LineFollowerTest, TheTurnIsLimited) {
    LineConfig config = kConfig;
    config.kp = 10.0f;
    LineFollower follower(config);
    follower.reset(0);

    EXPECT_FLOAT_EQ(follower.update(true, false, false, kDt, 20).w, 0.8f);
}

TEST(LineFollowerTest, LosingTheLineKeepsTurningTowardItThenStops) {
    LineFollower follower(kConfig);
    follower.reset(0);
    follower.update(true, false, false, kDt, 20);  // the line was on the left

    const Twist searching = follower.update(false, false, false, kDt, 40);

    EXPECT_TRUE(follower.isSearching());
    EXPECT_FALSE(follower.isLost());
    EXPECT_GT(searching.w, 0.0f);  // still turning left, toward where it went
    EXPECT_GT(searching.v, 0.0f);

    const Twist lost = follower.update(false, false, false, kDt, 20 + 1000);

    EXPECT_TRUE(follower.isLost());
    EXPECT_FLOAT_EQ(lost.v, 0.0f);
    EXPECT_FLOAT_EQ(lost.w, 0.0f);
}

TEST(LineFollowerTest, FindingTheLineAgainBeforeTheTimeoutClearsTheSearch) {
    LineFollower follower(kConfig);
    follower.reset(0);
    follower.update(false, true, false, kDt, 20);
    follower.update(false, false, false, kDt, 500);

    follower.update(false, true, false, kDt, 900);
    follower.update(false, false, false, kDt, 1500);  // 600 ms since the line was seen again

    EXPECT_FALSE(follower.isLost());
}

TEST(LineFollowerTest, ResetStartsAFreshRun) {
    LineFollower follower(kConfig);
    follower.reset(0);
    follower.update(false, false, false, kDt, 2000);
    ASSERT_TRUE(follower.isLost());

    follower.reset(5000);

    EXPECT_FALSE(follower.isLost());
    EXPECT_FLOAT_EQ(follower.position(), 0.0f);
    follower.update(false, false, false, kDt, 5500);
    EXPECT_FALSE(follower.isLost());  // the lost timer restarted at the reset
}

}  // namespace lab
}  // namespace vne
