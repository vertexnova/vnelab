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

#include "arduino/hbridge_motor.h"

#include "arduino_fake.h"

#include <gtest/gtest.h>

namespace vne {
namespace lab {

class HBridgeMotorTest : public ::testing::Test {
   protected:
    static constexpr uint8_t kEnable = 5;
    static constexpr uint8_t kIn1 = 7;
    static constexpr uint8_t kIn2 = 8;

    void SetUp() override {
        fake::reset();
        motor_.begin();
    }

    HBridgeMotor motor_{kEnable, kIn1, kIn2};
};

TEST_F(HBridgeMotorTest, BeginLeavesTheMotorReleased) {
    for (const uint8_t pin : {kEnable, kIn1, kIn2}) {
        EXPECT_EQ(fake::mode(pin), OUTPUT);
        EXPECT_EQ(fake::level(pin), LOW);
    }
}

TEST_F(HBridgeMotorTest, ForwardIsIn1HighIn2LowWithTheDutyOnTheEnable) {
    motor_.forward(160);

    EXPECT_TRUE(motor_.isIn1High());
    EXPECT_FALSE(motor_.isIn2High());
    EXPECT_EQ(fake::pwm(kEnable), 160);
}

TEST_F(HBridgeMotorTest, ReverseIsIn1LowIn2High) {
    motor_.reverse(96);

    EXPECT_FALSE(motor_.isIn1High());
    EXPECT_TRUE(motor_.isIn2High());
    EXPECT_EQ(fake::pwm(kEnable), 96);
}

TEST_F(HBridgeMotorTest, BrakeDrivesEveryPinHigh) {
    motor_.brake();

    EXPECT_EQ(fake::level(kEnable), HIGH);
    EXPECT_EQ(fake::level(kIn1), HIGH);
    EXPECT_EQ(fake::level(kIn2), HIGH);
}

TEST_F(HBridgeMotorTest, ADirectionChangeDropsTheEnableFirst) {
    motor_.brake();
    fake::clearWrites();

    motor_.forward(8);

    ASSERT_FALSE(fake::writes().empty());
    EXPECT_EQ(fake::writes().front().pin, kEnable);
    EXPECT_EQ(fake::writes().front().value, LOW);
}

TEST_F(HBridgeMotorTest, TheSameDirectionKeepsTheEnable) {
    motor_.forward(8);
    fake::clearWrites();

    motor_.forward(16);

    for (const fake::PinWrite& write : fake::writes()) {
        EXPECT_FALSE(write.pin == kEnable && !write.is_pwm);
    }
    EXPECT_EQ(fake::pwm(kEnable), 16);
}

TEST_F(HBridgeMotorTest, ReleaseDropsTheEnableFirst) {
    motor_.forward(160);
    fake::clearWrites();

    motor_.release();

    ASSERT_EQ(fake::writes().size(), 3U);
    EXPECT_EQ(fake::writes()[0].pin, kEnable);
    EXPECT_EQ(fake::level(kIn1), LOW);
    EXPECT_EQ(fake::level(kIn2), LOW);
}

TEST_F(HBridgeMotorTest, DriveAbove0IsForward) {
    motor_.drive(150);

    EXPECT_TRUE(motor_.isIn1High());
    EXPECT_FALSE(motor_.isIn2High());
    EXPECT_EQ(fake::pwm(kEnable), 150);
}

TEST_F(HBridgeMotorTest, DriveBelow0IsReverseWithThePositiveDuty) {
    motor_.drive(-150);

    EXPECT_FALSE(motor_.isIn1High());
    EXPECT_TRUE(motor_.isIn2High());
    EXPECT_EQ(fake::pwm(kEnable), 150);
}

TEST_F(HBridgeMotorTest, Drive0Releases) {
    motor_.drive(150);

    motor_.drive(0);

    EXPECT_EQ(fake::level(kEnable), LOW);
    EXPECT_EQ(fake::level(kIn1), LOW);
    EXPECT_EQ(fake::level(kIn2), LOW);
}

// analogWrite() keeps only the low 8 bits: 300 would be a duty of 44, slower than asked, not faster.
TEST_F(HBridgeMotorTest, DriveClampsToFullDutyEitherWay) {
    motor_.drive(300);
    EXPECT_EQ(fake::pwm(kEnable), 255);

    motor_.drive(-300);
    EXPECT_EQ(fake::pwm(kEnable), 255);
    EXPECT_TRUE(motor_.isIn2High());
}

}  // namespace lab
}  // namespace vne
