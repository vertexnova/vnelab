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

#include "arduino/car_pin_map.h"
#include "arduino/pin_map.h"

#include "arduino_fake.h"

#include <gtest/gtest.h>

#include <set>

namespace vne {
namespace lab {

class CarPinMapTest : public ::testing::Test {
   protected:
    void SetUp() override { fake::reset(); }  // Every pin starts as an INPUT, driven low.
};

TEST_F(CarPinMapTest, MotorPinsBeginMakesEveryMotorPinAnOutputDrivenLow) {
    car_pins::motorPinsBegin();

    for (uint8_t i = 0; i < car_pins::kMotorPinCount; ++i) {
        EXPECT_EQ(fake::mode(car_pins::kMotorPins[i]), OUTPUT);
        EXPECT_EQ(fake::level(car_pins::kMotorPins[i]), LOW);
    }
}

TEST_F(CarPinMapTest, MotorPinsLowDrivesEveryMotorPinLow) {
    car_pins::motorPinsBegin();
    for (uint8_t i = 0; i < car_pins::kMotorPinCount; ++i) {
        digitalWrite(car_pins::kMotorPins[i], HIGH);
    }

    car_pins::motorPinsLow();

    for (uint8_t i = 0; i < car_pins::kMotorPinCount; ++i) {
        EXPECT_EQ(fake::level(car_pins::kMotorPins[i]), LOW);
    }
}

TEST_F(CarPinMapTest, EnablesGoLowFirst) {
    EXPECT_EQ(car_pins::kMotorPins[0], car_pins::kEna);
    EXPECT_EQ(car_pins::kMotorPins[1], car_pins::kEnb);
}

TEST_F(CarPinMapTest, EveryFunctionHasItsOwnPin) {
    const uint8_t all[] = {car_pins::kLineLeft,
                           car_pins::kPanServo,
                           car_pins::kLineMiddle,
                           car_pins::kEna,
                           car_pins::kEnb,
                           car_pins::kIn1,
                           car_pins::kIn2,
                           car_pins::kIn3,
                           car_pins::kLineRight,
                           car_pins::kIn4,
                           car_pins::kIrReceiver,
                           car_pins::kLamp,
                           car_pins::kEcho,
                           car_pins::kTrigger};

    const std::set<uint8_t> unique(std::begin(all), std::end(all));

    EXPECT_EQ(unique.size(), sizeof(all));
}

// The sensors drive these pins. An output on any of them would fight the sensor, and D0, D1 are the USB serial.
TEST_F(CarPinMapTest, MotorPinsBeginLeavesEveryInputAlone) {
    car_pins::motorPinsBegin();

    for (const uint8_t pin : {car_pins::kLineLeft,
                              car_pins::kLineMiddle,
                              car_pins::kLineRight,
                              car_pins::kEcho,
                              car_pins::kIrReceiver,
                              static_cast<uint8_t>(0),
                              static_cast<uint8_t>(1)}) {
        EXPECT_NE(fake::mode(pin), OUTPUT) << "pin " << static_cast<int>(pin);
    }
}

// Why the car has its own map: the bench map's motor B direction pin is the car's right line sensor.
TEST_F(CarPinMapTest, TheBenchMapWouldDriveALineSensor) {
    EXPECT_EQ(pins::kMotorBIn1, car_pins::kLineRight);
}

}  // namespace lab
}  // namespace vne
