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

#include "core/avoid_behavior.h"

#include <gtest/gtest.h>

namespace vne {
namespace lab {

namespace {

constexpr unsigned long kTickMs = 20;
const AvoidConfig kConfig = {0.4f, 350, 400, 700, 0.5f, 600, 0.4f, 600};

using State = AvoidBehavior::State;

// Drives one behaviour on a 20 ms grid with a range per look, the way the sketch does.
struct Rig {
    AvoidBehavior avoid{kConfig};
    unsigned long now_ms = 1000;
    long ahead_mm = 2000;
    long right_mm = 2000;
    long left_mm = 2000;
    Twist twist{0.0f, 0.0f};

    Rig() { avoid.start(now_ms); }

    // The range the sensor would give for where the servo points now.
    long range() const {
        switch (avoid.look()) {
            case Look::eRight:
                return right_mm;
            case Look::eLeft:
                return left_mm;
            default:
                return ahead_mm;
        }
    }

    void tick() {
        twist = avoid.update(range(), now_ms);
        now_ms += kTickMs;
    }

    void runMs(unsigned long ms) {
        for (unsigned long t = 0; t < ms; t += kTickMs) {
            tick();
        }
    }

    // Tick until the behaviour is in `state`, at most `limit_ms`. @return true if it got there.
    bool runUntil(State state, unsigned long limit_ms = 10000) {
        for (unsigned long t = 0; t < limit_ms; t += kTickMs) {
            if (avoid.state() == state) {
                return true;
            }
            tick();
        }
        return avoid.state() == state;
    }
};

}  // namespace

TEST(AvoidBehaviorTest, StartsByStandingStillUntilTheRangeIsFresh) {
    Rig rig;

    rig.runMs(kConfig.settle_ms - kTickMs);

    EXPECT_EQ(rig.avoid.state(), State::eSettle);
    EXPECT_EQ(rig.twist.v, 0.0f);
    rig.runMs(2 * kTickMs);
    EXPECT_EQ(rig.avoid.state(), State::eCruise);
}

TEST(AvoidBehaviorTest, CruisesStraightWhileTheWayIsClear) {
    Rig rig;
    ASSERT_TRUE(rig.runUntil(State::eCruise));

    rig.runMs(2000);

    EXPECT_EQ(rig.avoid.state(), State::eCruise);
    EXPECT_EQ(rig.twist.v, kConfig.cruise_v);
    EXPECT_EQ(rig.twist.w, 0.0f);
    EXPECT_EQ(rig.avoid.look(), Look::eAhead);
}

TEST(AvoidBehaviorTest, NoEchoAheadIsNotAnObstacle) {
    Rig rig;
    ASSERT_TRUE(rig.runUntil(State::eCruise));
    rig.ahead_mm = 0;

    rig.runMs(1000);

    EXPECT_EQ(rig.avoid.state(), State::eCruise);  // the guard, not this behaviour, creeps on no echo
}

TEST(AvoidBehaviorTest, HaltsBelowTheTriggerRange) {
    Rig rig;
    ASSERT_TRUE(rig.runUntil(State::eCruise));
    rig.ahead_mm = 349;

    rig.tick();
    rig.tick();

    EXPECT_EQ(rig.avoid.state(), State::eHalt);
    EXPECT_EQ(rig.twist.v, 0.0f);
    EXPECT_EQ(rig.twist.w, 0.0f);
}

TEST(AvoidBehaviorTest, LooksRightThenLeftAfterTheCarHasStopped) {
    Rig rig;
    ASSERT_TRUE(rig.runUntil(State::eCruise));
    rig.ahead_mm = 300;
    rig.tick();

    rig.runMs(kConfig.halt_ms - kTickMs);
    EXPECT_EQ(rig.avoid.look(), Look::eAhead);  // the servo waits for the car to stop
    ASSERT_TRUE(rig.runUntil(State::eLookRight));
    EXPECT_EQ(rig.avoid.look(), Look::eRight);
    ASSERT_TRUE(rig.runUntil(State::eLookLeft));
    EXPECT_EQ(rig.avoid.look(), Look::eLeft);
    ASSERT_TRUE(rig.runUntil(State::eDecide));
    EXPECT_EQ(rig.avoid.look(), Look::eAhead);
}

TEST(AvoidBehaviorTest, TurnsTowardTheSideWithMoreRoom) {
    for (const bool is_right_clearer : {true, false}) {
        Rig rig;
        ASSERT_TRUE(rig.runUntil(State::eCruise));
        rig.ahead_mm = 300;
        rig.right_mm = is_right_clearer ? 900 : 400;
        rig.left_mm = is_right_clearer ? 400 : 900;

        ASSERT_TRUE(rig.runUntil(State::eTurn));
        rig.tick();

        // w is positive to the left.
        EXPECT_EQ(rig.twist.v, 0.0f);
        EXPECT_EQ(rig.twist.w, is_right_clearer ? -kConfig.turn_w : kConfig.turn_w);
    }
}

TEST(AvoidBehaviorTest, ANoEchoSideCountsAsFar) {
    Rig rig;
    ASSERT_TRUE(rig.runUntil(State::eCruise));
    rig.ahead_mm = 300;
    rig.right_mm = 500;
    rig.left_mm = 0;  // nothing within reach on the left

    ASSERT_TRUE(rig.runUntil(State::eTurn));
    rig.tick();

    EXPECT_EQ(rig.twist.w, kConfig.turn_w);  // to the left
}

TEST(AvoidBehaviorTest, ATurnWithOneSideOpenNeverBacksUp) {
    Rig rig;
    ASSERT_TRUE(rig.runUntil(State::eCruise));
    rig.ahead_mm = 300;
    rig.right_mm = 200;
    rig.left_mm = 800;

    for (unsigned long t = 0; t < 10000 && rig.avoid.state() != State::eTurn; t += kTickMs) {
        ASSERT_NE(rig.avoid.state(), State::eBackUp) << "at " << t << " ms";
        rig.tick();
    }
    EXPECT_EQ(rig.avoid.state(), State::eTurn);
}

TEST(AvoidBehaviorTest, BacksUpThenTurnsWhenBothSidesAreBlocked) {
    Rig rig;
    ASSERT_TRUE(rig.runUntil(State::eCruise));
    rig.ahead_mm = 300;
    rig.right_mm = 200;
    rig.left_mm = 250;

    ASSERT_TRUE(rig.runUntil(State::eBackUp));
    rig.tick();
    EXPECT_EQ(rig.twist.v, -kConfig.back_v);
    EXPECT_EQ(rig.twist.w, 0.0f);
    ASSERT_TRUE(rig.runUntil(State::eTurn));
    rig.tick();
    EXPECT_EQ(rig.twist.w, kConfig.turn_w);  // toward the larger of two blocked sides: left, 250 against 200
}

TEST(AvoidBehaviorTest, AfterATurnItSettlesBeforeDrivingOn) {
    Rig rig;
    ASSERT_TRUE(rig.runUntil(State::eCruise));
    rig.ahead_mm = 300;
    ASSERT_TRUE(rig.runUntil(State::eTurn));
    rig.ahead_mm = 2000;  // the way ahead is now clear

    ASSERT_TRUE(rig.runUntil(State::eSettle));
    rig.runMs(kConfig.settle_ms - 2 * kTickMs);
    EXPECT_EQ(rig.twist.v, 0.0f);
    ASSERT_TRUE(rig.runUntil(State::eCruise));
}

TEST(AvoidBehaviorTest, CruisesAgainAfterAWholeAvoidance) {
    Rig rig;
    ASSERT_TRUE(rig.runUntil(State::eCruise));
    rig.ahead_mm = 300;
    ASSERT_TRUE(rig.runUntil(State::eTurn));
    rig.ahead_mm = 2000;

    ASSERT_TRUE(rig.runUntil(State::eCruise));
    rig.tick();

    EXPECT_EQ(rig.twist.v, kConfig.cruise_v);
}

TEST(AvoidBehaviorTest, NeverDrivesForwardOutsideCruise) {
    // Whatever the ranges do, a forward twist only ever comes from CRUISE, with the servo ahead and settled.
    Rig rig;
    long seed = 12345;
    for (int i = 0; i < 20000; ++i) {
        seed = (seed * 1103515245L + 12345L) & 0x7FFFFFFFL;
        if (seed % 40 == 0) {
            rig.ahead_mm = (seed >> 8) % 2 == 0 ? 0 : 100 + (seed >> 12) % 1500;
            rig.right_mm = (seed >> 9) % 3 == 0 ? 0 : 100 + (seed >> 13) % 1500;
            rig.left_mm = (seed >> 10) % 3 == 0 ? 0 : 100 + (seed >> 14) % 1500;
        }
        rig.tick();
        if (rig.twist.v > 0.0f) {
            ASSERT_EQ(rig.avoid.state(), State::eCruise) << "tick " << i;
            ASSERT_EQ(rig.avoid.look(), Look::eAhead) << "tick " << i;
        }
    }
}

TEST(AvoidBehaviorTest, StartingAgainBeginsAtSettle) {
    Rig rig;
    ASSERT_TRUE(rig.runUntil(State::eCruise));
    rig.ahead_mm = 300;
    ASSERT_TRUE(rig.runUntil(State::eLookLeft));

    rig.avoid.start(rig.now_ms);

    EXPECT_EQ(rig.avoid.state(), State::eSettle);
    EXPECT_EQ(rig.avoid.look(), Look::eAhead);
}

}  // namespace lab
}  // namespace vne
