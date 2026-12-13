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

#include "arduino/line_sensors.h"

#include <gtest/gtest.h>

#include "arduino/car_pin_map.h"
#include "arduino_fake.h"

namespace vne {
namespace lab {

namespace {

constexpr uint8_t kLeft = car_pins::kLineLeft;
constexpr uint8_t kMiddle = car_pins::kLineMiddle;
constexpr uint8_t kRight = car_pins::kLineRight;

class LineSensorsTest : public ::testing::Test {
   protected:
    void SetUp() override { fake::reset(); }
};

}  // namespace

TEST_F(LineSensorsTest, BeginMakesTheThreePinsPlainInputs) {
    LineSensors sensors(kLeft, kMiddle, kRight, false);

    sensors.begin();

    EXPECT_EQ(fake::mode(kLeft), INPUT);
    EXPECT_EQ(fake::mode(kMiddle), INPUT);
    EXPECT_EQ(fake::mode(kRight), INPUT);
}

TEST_F(LineSensorsTest, TheElegooModuleIsLowOverTheLine) {
    LineSensors sensors(kLeft, kMiddle, kRight, false);
    sensors.begin();
    fake::setInput(kLeft, HIGH);
    fake::setInput(kMiddle, LOW);
    fake::setInput(kRight, HIGH);

    const LineBits bits = sensors.read();

    EXPECT_FALSE(bits.left);
    EXPECT_TRUE(bits.middle);
    EXPECT_FALSE(bits.right);
}

TEST_F(LineSensorsTest, AHighActiveModuleIsHighOverTheLine) {
    LineSensors sensors(kLeft, kMiddle, kRight, true);
    sensors.begin();
    fake::setInput(kLeft, HIGH);
    fake::setInput(kMiddle, LOW);
    fake::setInput(kRight, HIGH);

    const LineBits bits = sensors.read();

    EXPECT_TRUE(bits.left);
    EXPECT_FALSE(bits.middle);
    EXPECT_TRUE(bits.right);
}

TEST_F(LineSensorsTest, TheCarsPinsAreTheShieldsLineTrackingPort) {
    EXPECT_EQ(kLeft, 2);
    EXPECT_EQ(kMiddle, 4);
    EXPECT_EQ(kRight, 10);
}

}  // namespace lab
}  // namespace vne
