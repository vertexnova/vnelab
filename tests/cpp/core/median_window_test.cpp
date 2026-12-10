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

#include "core/median_window.h"

#include <gtest/gtest.h>

namespace vne {
namespace lab {

class MedianWindowTest : public ::testing::Test {
   protected:
    void pushAll(std::initializer_list<unsigned int> values) {
        for (const unsigned int value : values) {
            window_.push(value);
        }
    }

    MedianWindow window_;
};

TEST_F(MedianWindowTest, NoReadingsGiveZero) {
    EXPECT_EQ(window_.median(), 0U);
}

TEST_F(MedianWindowTest, FewerThanThreeValidGiveZero) {
    pushAll({2900, 0, 2910, 0, 0});

    EXPECT_EQ(window_.median(), 0U);
}

TEST_F(MedianWindowTest, MedianOfFive) {
    pushAll({2920, 2900, 2940, 2910, 2930});

    EXPECT_EQ(window_.median(), 2920U);
}

TEST_F(MedianWindowTest, SingleWildReadingIsRejected) {
    pushAll({2900, 2910, 9000, 2920, 2905});

    EXPECT_EQ(window_.median(), 2910U);
}

TEST_F(MedianWindowTest, EvenCountTakesTheLowerMiddle) {
    pushAll({2900, 0, 2930, 2910, 2920});

    EXPECT_EQ(window_.median(), 2910U);
}

TEST_F(MedianWindowTest, OldestReadingIsReplaced) {
    pushAll({100, 100, 100, 100, 100});

    pushAll({500, 500, 500});

    EXPECT_EQ(window_.median(), 500U);
}

}  // namespace lab
}  // namespace vne
