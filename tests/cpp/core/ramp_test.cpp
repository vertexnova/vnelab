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

#include "core/ramp.h"

#include <gtest/gtest.h>

namespace vne {
namespace lab {

TEST(RampTest, StepsUpByAtMostTheStep) {
    EXPECT_EQ(rampToward(0, 160, 8), 8);
}

TEST(RampTest, StepsDownByAtMostTheStep) {
    EXPECT_EQ(rampToward(160, 0, 8), 152);
}

TEST(RampTest, ReachesATargetWithinOneStep) {
    EXPECT_EQ(rampToward(155, 160, 8), 160);
    EXPECT_EQ(rampToward(165, 160, 8), 160);
}

TEST(RampTest, StaysAtTheTarget) {
    EXPECT_EQ(rampToward(160, 160, 8), 160);
}

TEST(RampTest, ReachesTheTargetInWholeSteps) {
    int duty = 0;
    int ticks = 0;

    while (duty != 160) {
        duty = rampToward(duty, 160, 8);
        ++ticks;
    }

    EXPECT_EQ(ticks, 20);  // 0 to 160 in 8s: 0.4 s at 50 Hz, as in 08.
}

}  // namespace lab
}  // namespace vne
