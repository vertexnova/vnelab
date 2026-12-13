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

#include "core/script_player.h"

#include <gtest/gtest.h>

namespace vne {
namespace lab {

namespace {

const Segment kRows[] = {
    {0.5f, 0.0f, 1000},
    {0.0f, 0.0f, 500},
    {0.0f, 0.5f, 600},
};
constexpr uint8_t kRowCount = 3;

}  // namespace

TEST(ScriptPlayerTest, PlaysNothingBeforeStart) {
    ScriptPlayer player;
    const Twist twist = player.update(0);

    EXPECT_FALSE(player.isRunning());
    EXPECT_EQ(twist.v, 0.0f);
    EXPECT_EQ(twist.w, 0.0f);
}

TEST(ScriptPlayerTest, HoldsEachRowForItsTime) {
    ScriptPlayer player;
    player.start(kRows, kRowCount, 100);

    EXPECT_EQ(player.update(100).v, 0.5f);
    EXPECT_EQ(player.update(1099).v, 0.5f);
    EXPECT_EQ(player.row(), 0);
    EXPECT_EQ(player.update(1100).v, 0.0f);
    EXPECT_EQ(player.row(), 1);
    EXPECT_EQ(player.update(1600).w, 0.5f);
    EXPECT_EQ(player.row(), 2);
}

TEST(ScriptPlayerTest, RowsStayOnTheTimeGrid) {
    // The tick that sees row 0 end is 15 ms late. Row 1 still ends 500 ms after row 0's due end, not the tick's.
    ScriptPlayer player;
    player.start(kRows, kRowCount, 0);

    player.update(1015);
    EXPECT_EQ(player.row(), 1);
    player.update(1499);
    EXPECT_EQ(player.row(), 1);
    player.update(1500);
    EXPECT_EQ(player.row(), 2);
}

TEST(ScriptPlayerTest, ALateTickSkipsEveryRowThatEnded) {
    ScriptPlayer player;
    player.start(kRows, kRowCount, 0);

    player.update(1700);

    EXPECT_EQ(player.row(), 2);
}

TEST(ScriptPlayerTest, EndsStillAfterTheLastRow) {
    ScriptPlayer player;
    player.start(kRows, kRowCount, 0);

    const Twist twist = player.update(2100);

    EXPECT_FALSE(player.isRunning());
    EXPECT_EQ(twist.v, 0.0f);
    EXPECT_EQ(twist.w, 0.0f);
}

TEST(ScriptPlayerTest, StopGivesStillAtOnce) {
    ScriptPlayer player;
    player.start(kRows, kRowCount, 0);
    player.update(10);

    player.stop();
    const Twist twist = player.update(20);

    EXPECT_FALSE(player.isRunning());
    EXPECT_EQ(twist.v, 0.0f);
}

TEST(ScriptPlayerTest, StartAgainMidRunBeginsAtRowZero) {
    ScriptPlayer player;
    player.start(kRows, kRowCount, 0);
    player.update(1200);

    player.start(kRows, kRowCount, 5000);

    EXPECT_EQ(player.row(), 0);
    EXPECT_EQ(player.update(5000).v, 0.5f);
}

TEST(ScriptPlayerTest, ANullTablePlaysNothing) {
    ScriptPlayer player;
    player.start(nullptr, 3, 0);

    EXPECT_FALSE(player.isRunning());
    EXPECT_EQ(player.update(0).v, 0.0f);
}

}  // namespace lab
}  // namespace vne
