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

#include "arduino/button.h"

#include "arduino_fake.h"

#include <gtest/gtest.h>

namespace vne {
namespace lab {

class ButtonTest : public ::testing::Test {
   protected:
    static constexpr uint8_t kPin = 4;

    void SetUp() override { fake::reset(); }

    void step(unsigned long ms) {
        fake::advanceMs(ms);
        button_.update(millis());
    }

    Button button_{kPin, 20};
};

TEST_F(ButtonTest, BeginUsesThePullUp) {
    button_.begin();

    EXPECT_EQ(fake::mode(kPin), INPUT_PULLUP);
    EXPECT_FALSE(button_.isPressed());
}

TEST_F(ButtonTest, PressToGroundIsDebounced) {
    button_.begin();
    fake::setInput(kPin, LOW);

    step(10);
    EXPECT_FALSE(button_.isPressed());
    step(20);

    EXPECT_TRUE(button_.isPressed());
    EXPECT_TRUE(button_.hasPressEdge());
}

TEST_F(ButtonTest, HeldAtBeginIsNotAPress) {
    fake::setInput(kPin, LOW);
    button_.begin();

    step(100);

    EXPECT_TRUE(button_.isPressed());
    EXPECT_FALSE(button_.hasPressEdge());
}

TEST_F(ButtonTest, ReleaseGivesAReleaseEdge) {
    button_.begin();
    fake::setInput(kPin, LOW);
    step(10);
    step(20);
    fake::setInput(kPin, HIGH);

    step(10);
    step(20);

    EXPECT_FALSE(button_.isPressed());
    EXPECT_TRUE(button_.hasReleaseEdge());
}

}  // namespace lab
}  // namespace vne
