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

#include "arduino/estop.h"

#include "arduino_fake.h"

#include <gtest/gtest.h>

namespace vne {
namespace lab {

namespace {

int g_safe_calls = 0;

void countSafeCall() {
    ++g_safe_calls;
}

}  // namespace

// A normally-closed estop on D2: closed (LOW) is armed, open (HIGH, through the pull-up) is a stop.
class EstopTest : public ::testing::Test {
   protected:
    static constexpr uint8_t kPin = 2;
    static constexpr unsigned long kHoldMs = 1000;

    void SetUp() override {
        fake::reset();
        g_safe_calls = 0;
        fake::setInput(kPin, LOW);
    }

    void open() {
        fake::setInput(kPin, HIGH);
        fake::fireInterrupt(0);
    }

    void close() { fake::setInput(kPin, LOW); }

    Estop estop_{kPin, true, kHoldMs, countSafeCall};
};

TEST_F(EstopTest, BeginUsesThePullUpAndARisingEdge) {
    estop_.begin();

    EXPECT_EQ(fake::mode(kPin), INPUT_PULLUP);
    EXPECT_EQ(fake::interruptMode(0), RISING);
    EXPECT_FALSE(estop_.isLatched());
}

TEST_F(EstopTest, TheInterruptLatchesAndMakesSafe) {
    estop_.begin();

    open();

    EXPECT_TRUE(estop_.isLatched());
    EXPECT_EQ(g_safe_calls, 1);
}

TEST_F(EstopTest, ReleasingTheEstopDoesNotClear) {
    estop_.begin();
    open();
    close();

    estop_.update(5000, false);

    EXPECT_TRUE(estop_.isLatched());
}

TEST_F(EstopTest, ResetHeldForTheHoldTimeClears) {
    estop_.begin();
    open();
    close();

    estop_.update(1000, true);
    estop_.update(1999, true);
    EXPECT_TRUE(estop_.isLatched());
    estop_.update(2000, true);

    EXPECT_FALSE(estop_.isLatched());
}

TEST_F(EstopTest, ResetWhileTheEstopIsOpenDoesNotClear) {
    estop_.begin();
    open();

    estop_.update(1000, true);
    estop_.update(5000, true);

    EXPECT_TRUE(estop_.isLatched());
}

TEST_F(EstopTest, ANewActivationRestartsTheHold) {
    estop_.begin();
    open();
    close();
    estop_.update(1000, true);

    open();  // A bounce too short for loop() to see: the interrupt still counts it.
    close();
    estop_.update(1500, true);
    estop_.update(2400, true);
    EXPECT_TRUE(estop_.isLatched());
    estop_.update(2500, true);

    EXPECT_FALSE(estop_.isLatched());
}

TEST_F(EstopTest, AnEstopOpenAtBeginLatchesAtOnce) {
    fake::setInput(kPin, HIGH);

    estop_.begin();

    EXPECT_TRUE(estop_.isLatched());
    EXPECT_EQ(g_safe_calls, 1);
}

TEST_F(EstopTest, UpdateCatchesAnActivationTheInterruptMissed) {
    estop_.begin();
    fake::setInput(kPin, HIGH);  // No interrupt fired.

    estop_.update(100, false);

    EXPECT_TRUE(estop_.isLatched());
}

TEST_F(EstopTest, SnapshotCountsStopsAndEdges) {
    estop_.begin();
    open();
    open();  // Bounce: a second edge, still one stop.
    close();

    estop_.update(100, false);
    const Estop::Snapshot snapshot = estop_.snapshot();

    EXPECT_TRUE(snapshot.is_latched);
    EXPECT_FALSE(snapshot.is_active);
    EXPECT_EQ(snapshot.stops, 1UL);
    EXPECT_EQ(snapshot.edges, 2UL);
}

TEST_F(EstopTest, ANormallyOpenButtonUsesAFallingEdge) {
    Estop estop(kPin, false, kHoldMs, countSafeCall);
    fake::setInput(kPin, HIGH);  // Released: the pull-up holds it high.

    estop.begin();
    fake::setInput(kPin, LOW);
    fake::fireInterrupt(0);

    EXPECT_EQ(fake::interruptMode(0), FALLING);
    EXPECT_TRUE(estop.isLatched());
}

}  // namespace lab
}  // namespace vne
