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

#include "arduino/supply_monitor.h"

#include "arduino_fake.h"

#include <gtest/gtest.h>

namespace vne {
namespace lab {

class SupplyMonitorTest : public ::testing::Test {
   protected:
    static constexpr uint8_t kPin = A1;

    void SetUp() override { fake::reset(); }

    void sampleAt(int counts) {
        fake::setAnalog(kPin, counts);
        monitor_.sample();
    }

    SupplyMonitor monitor_{kPin};
};

TEST_F(SupplyMonitorTest, TakeGivesTheDeepestDipAndTheMean) {
    sampleAt(612);
    sampleAt(598);
    sampleAt(611);

    const MinMeanWindow::Window window = monitor_.take();

    EXPECT_EQ(window.low, 598);
    EXPECT_EQ(window.mean, 607);
}

TEST_F(SupplyMonitorTest, AnEmptyWindowSamplesOnce) {
    fake::setAnalog(kPin, 500);

    const MinMeanWindow::Window window = monitor_.take();

    EXPECT_EQ(window.low, 500);
    EXPECT_EQ(window.mean, 500);
}

}  // namespace lab
}  // namespace vne
