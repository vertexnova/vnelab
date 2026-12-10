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

#include "arduino/status_lamp.h"

#include "arduino_fake.h"

#include <gtest/gtest.h>

namespace vne {
namespace lab {

class StatusLampTest : public ::testing::Test {
   protected:
    static constexpr uint8_t kPin = A2;

    void SetUp() override {
        fake::reset();
        lamp_.begin();
    }

    StatusLamp lamp_{kPin};
};

TEST_F(StatusLampTest, BeginDrivesTheLampLow) {
    EXPECT_EQ(fake::mode(kPin), OUTPUT);
    EXPECT_EQ(fake::level(kPin), LOW);
    EXPECT_EQ(lamp_.pattern(), StatusLamp::Pattern::eHeartbeat);
}

TEST_F(StatusLampTest, FirstUpdateTurnsTheLampOn) {
    lamp_.update(0);

    EXPECT_EQ(fake::level(kPin), HIGH);
}

TEST_F(StatusLampTest, HeartbeatTogglesEvery500Ms) {
    lamp_.update(0);

    lamp_.update(499);
    EXPECT_EQ(fake::level(kPin), HIGH);
    lamp_.update(500);
    EXPECT_EQ(fake::level(kPin), LOW);
    lamp_.update(1000);
    EXPECT_EQ(fake::level(kPin), HIGH);
}

TEST_F(StatusLampTest, StopTogglesEvery100Ms) {
    lamp_.setPattern(StatusLamp::Pattern::eStop);
    lamp_.update(0);

    lamp_.update(100);

    EXPECT_EQ(fake::level(kPin), LOW);
}

TEST_F(StatusLampTest, SettingTheRunningPatternDoesNotRestartIt) {
    lamp_.update(0);
    lamp_.update(500);  // Off.

    lamp_.setPattern(StatusLamp::Pattern::eHeartbeat);
    lamp_.update(600);

    EXPECT_EQ(fake::level(kPin), LOW);
}

TEST_F(StatusLampTest, ANewPatternStartsWithTheLampOn) {
    lamp_.update(0);
    lamp_.update(500);  // Off.

    lamp_.setPattern(StatusLamp::Pattern::eStop);
    lamp_.update(600);

    EXPECT_EQ(fake::level(kPin), HIGH);
}

}  // namespace lab
}  // namespace vne
