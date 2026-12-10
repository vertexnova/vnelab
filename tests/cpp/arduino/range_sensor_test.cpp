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

#include "arduino/range_sensor.h"

#include "arduino_fake.h"

#include <gtest/gtest.h>

namespace vne {
namespace lab {

class RangeSensorTest : public ::testing::Test {
   protected:
    static constexpr uint8_t kTrigger = 12;
    static constexpr uint8_t kEcho = 13;
    static constexpr unsigned long kTimeoutUs = 30000;

    void SetUp() override {
        fake::reset();
        sensor_.begin();
    }

    unsigned int pingWithEcho(unsigned long echo_us) {
        fake::setPulseInUs(echo_us);
        return sensor_.ping();
    }

    RangeSensor sensor_{kTrigger, kEcho, kTimeoutUs};
};

TEST_F(RangeSensorTest, BeginHoldsTheTriggerLow) {
    EXPECT_EQ(fake::mode(kTrigger), OUTPUT);
    EXPECT_EQ(fake::level(kTrigger), LOW);
    EXPECT_EQ(fake::mode(kEcho), INPUT);
}

TEST_F(RangeSensorTest, PingSendsOneTriggerPulse) {
    fake::clearWrites();

    pingWithEcho(2917);

    ASSERT_EQ(fake::writes().size(), 3U);
    EXPECT_EQ(fake::writes()[0].value, LOW);
    EXPECT_EQ(fake::writes()[1].value, HIGH);
    EXPECT_EQ(fake::writes()[2].value, LOW);
    EXPECT_EQ(fake::lastPulseInTimeoutUs(), kTimeoutUs);
}

TEST_F(RangeSensorTest, PingReturnsTheRawEcho) {
    EXPECT_EQ(pingWithEcho(2917), 2917U);
}

TEST_F(RangeSensorTest, MedianNeedsThreeValidEchoes) {
    pingWithEcho(2900);
    pingWithEcho(2920);
    EXPECT_EQ(sensor_.medianUs(), 0U);

    pingWithEcho(2910);

    EXPECT_EQ(sensor_.medianUs(), 2910U);
}

TEST_F(RangeSensorTest, NoEchoIsNotAReading) {
    pingWithEcho(2900);
    pingWithEcho(2910);
    pingWithEcho(2920);

    pingWithEcho(0);
    pingWithEcho(0);

    EXPECT_EQ(sensor_.medianUs(), 2910U);
    pingWithEcho(0);
    EXPECT_EQ(sensor_.medianUs(), 0U);
}

}  // namespace lab
}  // namespace vne
