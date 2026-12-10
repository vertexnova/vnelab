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

#include "core/debouncer.h"

#include <gtest/gtest.h>

#include <limits>

namespace vne {
namespace lab {

class DebouncerTest : public ::testing::Test {
   protected:
    static constexpr unsigned long kDebounceMs = 20;

    void SetUp() override { debouncer_.reset(0, false); }

    Debouncer debouncer_{kDebounceMs};
};

TEST_F(DebouncerTest, PressShorterThanDebounceIsIgnored) {
    debouncer_.update(100, true);
    debouncer_.update(119, true);
    debouncer_.update(120, false);

    debouncer_.update(200, false);

    EXPECT_FALSE(debouncer_.isPressed());
}

TEST_F(DebouncerTest, PressHeldForDebounceGivesOnePressEdge) {
    debouncer_.update(100, true);

    debouncer_.update(120, true);

    EXPECT_TRUE(debouncer_.isPressed());
    EXPECT_TRUE(debouncer_.hasPressEdge());
}

TEST_F(DebouncerTest, HoldingGivesNoSecondEdge) {
    debouncer_.update(100, true);
    debouncer_.update(120, true);

    debouncer_.update(500, true);

    EXPECT_TRUE(debouncer_.isPressed());
    EXPECT_FALSE(debouncer_.hasPressEdge());
}

TEST_F(DebouncerTest, ReleaseAfterDebounceGivesReleaseEdge) {
    debouncer_.update(100, true);
    debouncer_.update(120, true);
    debouncer_.update(300, false);

    debouncer_.update(320, false);

    EXPECT_FALSE(debouncer_.isPressed());
    EXPECT_TRUE(debouncer_.hasReleaseEdge());
}

TEST_F(DebouncerTest, BounceRestartsTheDebounceTime) {
    debouncer_.update(100, true);
    debouncer_.update(105, false);
    debouncer_.update(110, true);

    debouncer_.update(125, true);

    EXPECT_FALSE(debouncer_.isPressed());  // Only 15 ms since the last change.
    debouncer_.update(130, true);
    EXPECT_TRUE(debouncer_.isPressed());
}

TEST_F(DebouncerTest, LevelAtResetIsNotAnEdge) {
    debouncer_.reset(0, true);

    debouncer_.update(100, true);

    EXPECT_TRUE(debouncer_.isPressed());
    EXPECT_FALSE(debouncer_.hasPressEdge());
}

TEST_F(DebouncerTest, HeldMsCountsFromTheAcceptedPress) {
    debouncer_.update(100, true);
    debouncer_.update(120, true);

    const unsigned long held_ms = debouncer_.heldMs(820);

    EXPECT_EQ(held_ms, 700UL);
}

TEST_F(DebouncerTest, WorksAcrossClockWrap) {
    const unsigned long max = std::numeric_limits<unsigned long>::max();
    debouncer_.reset(max - 50, false);
    debouncer_.update(max - 10, true);

    debouncer_.update(max + 10UL, true);  // Wrapped: 20 ms after the change.

    EXPECT_TRUE(debouncer_.hasPressEdge());
}

}  // namespace lab
}  // namespace vne
