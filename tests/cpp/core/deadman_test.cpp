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

#include "core/deadman.h"

#include <gtest/gtest.h>

namespace vne {
namespace lab {

TEST(DeadmanTest, IsStillBeforeTheFirstRefresh) {
    Deadman deadman(300);

    EXPECT_EQ(deadman.update(0).v, 0.0f);
    EXPECT_EQ(deadman.update(1000).w, 0.0f);
}

TEST(DeadmanTest, HoldsTheTwistForTheTimeout) {
    Deadman deadman(300);
    deadman.refresh({0.4f, 0.1f}, 1000);

    EXPECT_EQ(deadman.update(1000).v, 0.4f);
    EXPECT_EQ(deadman.update(1299).w, 0.1f);
    EXPECT_EQ(deadman.update(1300).v, 0.0f);
}

TEST(DeadmanTest, ARefreshExtendsTheHold) {
    Deadman deadman(300);
    deadman.refresh({0.4f, 0.0f}, 1000);
    deadman.refresh({0.4f, 0.0f}, 1108);
    deadman.refresh({0.4f, 0.0f}, 1216);

    EXPECT_EQ(deadman.update(1500).v, 0.4f);
    EXPECT_EQ(deadman.update(1516).v, 0.0f);
}

TEST(DeadmanTest, ANewTwistReplacesTheOldOne) {
    Deadman deadman(300);
    deadman.refresh({0.4f, 0.0f}, 1000);
    deadman.refresh({0.0f, 0.4f}, 1050);

    EXPECT_EQ(deadman.update(1100).v, 0.0f);
    EXPECT_EQ(deadman.update(1100).w, 0.4f);
}

TEST(DeadmanTest, ClearStopsAtOnce) {
    Deadman deadman(300);
    deadman.refresh({0.4f, 0.0f}, 1000);

    deadman.clear();

    EXPECT_EQ(deadman.update(1001).v, 0.0f);
}

}  // namespace lab
}  // namespace vne
