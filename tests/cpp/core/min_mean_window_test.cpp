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

#include "core/min_mean_window.h"

#include <gtest/gtest.h>

namespace vne {
namespace lab {

class MinMeanWindowTest : public ::testing::Test {
   protected:
    MinMeanWindow window_;
};

TEST_F(MinMeanWindowTest, TakeGivesTheLowestAndTheMean) {
    window_.add(612);
    window_.add(598);
    window_.add(611);

    const MinMeanWindow::Window window = window_.take();

    EXPECT_EQ(window.low, 598);
    EXPECT_EQ(window.mean, 607);
}

TEST_F(MinMeanWindowTest, MeanRoundsDown) {
    window_.add(1);
    window_.add(2);

    EXPECT_EQ(window_.take().mean, 1);
}

TEST_F(MinMeanWindowTest, TakeStartsANewWindow) {
    window_.add(100);
    window_.take();

    window_.add(900);

    EXPECT_EQ(window_.take().low, 900);
}

TEST_F(MinMeanWindowTest, EmptyWindowIsReported) {
    EXPECT_TRUE(window_.isEmpty());
    window_.add(5);
    EXPECT_FALSE(window_.isEmpty());
    window_.take();
    EXPECT_TRUE(window_.isEmpty());
}

TEST_F(MinMeanWindowTest, EmptyTakeGivesFullScaleLowAndZeroMean) {
    const MinMeanWindow::Window window = window_.take();

    EXPECT_EQ(window.low, 1023);
    EXPECT_EQ(window.mean, 0);
}

}  // namespace lab
}  // namespace vne
