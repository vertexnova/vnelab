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

#include "core/rate_loop.h"

#include <gtest/gtest.h>

#include <limits>

namespace vne {
namespace lab {

class RateLoopTest : public ::testing::Test {
   protected:
    RateLoop rate_{50};  // A 20000 us period.
};

TEST_F(RateLoopTest, FirstTickIsDueAtBegin) {
    rate_.begin(1000);

    const bool is_due = rate_.tryTick(1000);

    EXPECT_TRUE(is_due);
    EXPECT_EQ(rate_.gapUs(), 0UL);
}

TEST_F(RateLoopTest, NextTickWaitsForThePeriod) {
    rate_.begin(0);
    rate_.tryTick(0);

    EXPECT_FALSE(rate_.tryTick(19999));
    EXPECT_TRUE(rate_.tryTick(20000));
}

TEST_F(RateLoopTest, LateTickKeepsTheGrid) {
    rate_.begin(0);
    rate_.tryTick(0);

    rate_.tryTick(23000);  // 3 ms late.

    EXPECT_EQ(rate_.lateUs(), 3000UL);
    EXPECT_FALSE(rate_.tryTick(39999));
    EXPECT_TRUE(rate_.tryTick(40000));  // Still on the 20 ms grid, not 23 + 20.
}

TEST_F(RateLoopTest, ReportsGapsAndTheLargestGap) {
    rate_.begin(0);
    rate_.tryTick(0);
    rate_.tryTick(25000);

    rate_.tryTick(40000);

    EXPECT_EQ(rate_.gapUs(), 15000UL);
    EXPECT_EQ(rate_.maxGapUs(), 25000UL);
    EXPECT_EQ(rate_.ticks(), 3UL);
}

TEST_F(RateLoopTest, ResetStatsKeepsTheGrid) {
    rate_.begin(0);
    rate_.tryTick(0);
    rate_.tryTick(20000);

    rate_.resetStats();

    EXPECT_EQ(rate_.ticks(), 0UL);
    EXPECT_FALSE(rate_.tryTick(39999));
    EXPECT_TRUE(rate_.tryTick(40000));
}

TEST_F(RateLoopTest, ZeroRateMeansOneHertz) {
    const RateLoop rate(0);

    EXPECT_EQ(rate.periodUs(), 1000000UL);
}

TEST_F(RateLoopTest, WorksAcrossClockWrap) {
    const unsigned long max = std::numeric_limits<unsigned long>::max();
    rate_.begin(max - 9999);
    rate_.tryTick(max - 9999);

    EXPECT_FALSE(rate_.tryTick(max));
    EXPECT_TRUE(rate_.tryTick(max + 10001UL));  // Wrapped: 20000 us after the first tick.
}

}  // namespace lab
}  // namespace vne
