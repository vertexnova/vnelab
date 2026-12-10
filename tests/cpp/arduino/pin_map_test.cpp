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

#include "arduino/pin_map.h"

#include "arduino_fake.h"

#include <gtest/gtest.h>

#include <set>

namespace vne {
namespace lab {

class PinMapTest : public ::testing::Test {
   protected:
    void SetUp() override { fake::reset(); }
};

TEST_F(PinMapTest, MotorPinsBeginMakesEveryMotorPinAnOutputDrivenLow) {
    pins::motorPinsBegin();

    for (uint8_t i = 0; i < pins::kMotorPinCount; ++i) {
        EXPECT_EQ(fake::mode(pins::kMotorPins[i]), OUTPUT);
        EXPECT_EQ(fake::level(pins::kMotorPins[i]), LOW);
    }
}

TEST_F(PinMapTest, MotorPinsLowDrivesEveryMotorPinLow) {
    pins::motorPinsBegin();
    for (uint8_t i = 0; i < pins::kMotorPinCount; ++i) {
        digitalWrite(pins::kMotorPins[i], HIGH);
    }

    pins::motorPinsLow();

    for (uint8_t i = 0; i < pins::kMotorPinCount; ++i) {
        EXPECT_EQ(fake::level(pins::kMotorPins[i]), LOW);
    }
}

TEST_F(PinMapTest, EnablesGoLowFirst) {
    EXPECT_EQ(pins::kMotorPins[0], pins::kMotorAEnable);
    EXPECT_EQ(pins::kMotorPins[1], pins::kMotorBEnable);
}

TEST_F(PinMapTest, EveryFunctionHasItsOwnPin) {
    const uint8_t all[] = {pins::kEstop,
                           pins::kElbowServo,
                           pins::kButton,
                           pins::kMotorAEnable,
                           pins::kMotorBEnable,
                           pins::kMotorAIn1,
                           pins::kMotorAIn2,
                           pins::kServo,
                           pins::kMotorBIn1,
                           pins::kMotorBIn2,
                           pins::kTrigger,
                           pins::kEcho,
                           pins::kPot,
                           pins::kProbe,
                           pins::kLamp,
                           pins::kReset,
                           pins::kSda,
                           pins::kScl};

    const std::set<uint8_t> unique(std::begin(all), std::end(all));

    EXPECT_EQ(unique.size(), sizeof(all));
}

TEST_F(PinMapTest, EstopIsOnAnInterruptPin) {
    EXPECT_EQ(digitalPinToInterrupt(pins::kEstop), 0);
}

}  // namespace lab
}  // namespace vne
