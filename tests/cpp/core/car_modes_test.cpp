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

#include "core/car_modes.h"

#include <gtest/gtest.h>

namespace vne {
namespace lab {

namespace {

constexpr unsigned long kArmMs = 3000;

}  // namespace

TEST(CarModeMachineTest, StartsIdle) {
    CarModeMachine machine(kArmMs);

    EXPECT_EQ(machine.mode(), CarMode::eIdle);
    EXPECT_FALSE(machine.isArming());
}

TEST(CarModeMachineTest, StopGoesToIdleFromEveryMode) {
    const CarCommand starts[] = {CarCommand::eForward, CarCommand::eLine, CarCommand::eAvoid, CarCommand::eScript};

    for (const CarCommand start : starts) {
        CarModeMachine machine(kArmMs);
        machine.handle(start, 1, 0);

        EXPECT_TRUE(machine.handle(CarCommand::eStop, 0, 10));
        EXPECT_EQ(machine.mode(), CarMode::eIdle);
        EXPECT_FALSE(machine.isArming());
    }
}

TEST(CarModeMachineTest, StopAlwaysReportsAChangeEvenWhenIdle) {
    CarModeMachine machine(kArmMs);

    EXPECT_TRUE(machine.handle(CarCommand::eStop, 0, 0));  // a stop always releases
}

TEST(CarModeMachineTest, AnArrowEntersGuardedModeAndReportsOnlyTheChange) {
    CarModeMachine machine(kArmMs);

    EXPECT_TRUE(machine.handle(CarCommand::eForward, 0, 0));
    EXPECT_EQ(machine.mode(), CarMode::eGuarded);
    EXPECT_TRUE(machine.isGuardOn());
    EXPECT_FALSE(machine.handle(CarCommand::eLeft, 0, 10));  // already manual: no entry actions
    EXPECT_EQ(machine.mode(), CarMode::eGuarded);
}

TEST(CarModeMachineTest, TheToggleSwitchesBetweenGuardedAndFreeWhileDriving) {
    CarModeMachine machine(kArmMs);
    machine.handle(CarCommand::eForward, 0, 0);

    EXPECT_TRUE(machine.handle(CarCommand::eToggleGuard, 0, 10));
    EXPECT_EQ(machine.mode(), CarMode::eFree);
    EXPECT_FALSE(machine.isGuardOn());
    EXPECT_TRUE(machine.handle(CarCommand::eToggleGuard, 0, 20));
    EXPECT_EQ(machine.mode(), CarMode::eGuarded);
    EXPECT_TRUE(machine.isGuardOn());
}

TEST(CarModeMachineTest, TheToggleOutsideManualDrivingChoosesTheNextArrowsMode) {
    CarModeMachine machine(kArmMs);

    EXPECT_FALSE(machine.handle(CarCommand::eToggleGuard, 0, 0));
    EXPECT_EQ(machine.mode(), CarMode::eIdle);
    EXPECT_TRUE(machine.handle(CarCommand::eRight, 0, 10));
    EXPECT_EQ(machine.mode(), CarMode::eFree);
}

TEST(CarModeMachineTest, AStopKeepsTheToggleChoice) {
    CarModeMachine machine(kArmMs);
    machine.handle(CarCommand::eForward, 0, 0);
    machine.handle(CarCommand::eToggleGuard, 0, 10);

    machine.handle(CarCommand::eStop, 0, 20);
    machine.handle(CarCommand::eForward, 0, 30);

    EXPECT_EQ(machine.mode(), CarMode::eFree);
}

TEST(CarModeMachineTest, AnAutonomousModeArmsFirst) {
    CarModeMachine machine(kArmMs);

    EXPECT_TRUE(machine.handle(CarCommand::eLine, 0, 1000));
    EXPECT_EQ(machine.mode(), CarMode::eLine);
    EXPECT_TRUE(machine.isArming());
    EXPECT_TRUE(machine.isGuardOn());
}

TEST(CarModeMachineTest, ArmingEndsAfterTheArmTimeAndReportsItOnce) {
    CarModeMachine machine(kArmMs);
    machine.handle(CarCommand::eAvoid, 0, 1000);

    EXPECT_FALSE(machine.update(3999));
    EXPECT_TRUE(machine.isArming());
    EXPECT_TRUE(machine.update(4000));
    EXPECT_FALSE(machine.isArming());
    EXPECT_EQ(machine.mode(), CarMode::eAvoid);
    EXPECT_FALSE(machine.update(4020));
}

TEST(CarModeMachineTest, AScriptKeepsItsNumber) {
    CarModeMachine machine(kArmMs);

    machine.handle(CarCommand::eScript, 4, 0);

    EXPECT_EQ(machine.mode(), CarMode::eScript);
    EXPECT_EQ(machine.script(), 4);
}

TEST(CarModeMachineTest, AnArrowTakesOverDuringArming) {
    CarModeMachine machine(kArmMs);
    machine.handle(CarCommand::eLine, 0, 0);

    EXPECT_TRUE(machine.handle(CarCommand::eBack, 0, 500));
    EXPECT_EQ(machine.mode(), CarMode::eGuarded);
    EXPECT_FALSE(machine.isArming());
    EXPECT_FALSE(machine.update(5000));  // the old arming never ends into the old mode
}

TEST(CarModeMachineTest, AnArrowTakesOverFromARunningMode) {
    CarModeMachine machine(kArmMs);
    machine.handle(CarCommand::eAvoid, 0, 0);
    machine.update(3000);

    EXPECT_TRUE(machine.handle(CarCommand::eLeft, 0, 4000));
    EXPECT_EQ(machine.mode(), CarMode::eGuarded);
}

TEST(CarModeMachineTest, ChoosingAModeAgainRestartsItsArming) {
    CarModeMachine machine(kArmMs);
    machine.handle(CarCommand::eLine, 0, 0);
    machine.update(3000);

    EXPECT_TRUE(machine.handle(CarCommand::eLine, 0, 5000));
    EXPECT_TRUE(machine.isArming());
    EXPECT_FALSE(machine.update(7999));
    EXPECT_TRUE(machine.update(8000));
}

TEST(CarModeMachineTest, FinishGoesToIdleOnlyOutsideIdle) {
    CarModeMachine machine(kArmMs);

    EXPECT_FALSE(machine.finish());
    machine.handle(CarCommand::eScript, 1, 0);
    machine.update(3000);
    EXPECT_TRUE(machine.finish());
    EXPECT_EQ(machine.mode(), CarMode::eIdle);
}

TEST(CarModeMachineTest, TheSpeedLevelStaysBetweenThreeAndTenTenths) {
    CarModeMachine machine(kArmMs);

    EXPECT_FLOAT_EQ(machine.speedLevel(), 0.4f);
    for (int i = 0; i < 20; ++i) {
        EXPECT_FALSE(machine.handle(CarCommand::eFaster, 0, 0));
    }
    EXPECT_FLOAT_EQ(machine.speedLevel(), 1.0f);
    for (int i = 0; i < 20; ++i) {
        machine.handle(CarCommand::eSlower, 0, 0);
    }
    EXPECT_FLOAT_EQ(machine.speedLevel(), 0.3f);
}

TEST(CarModeMachineTest, NoneChangesNothing) {
    CarModeMachine machine(kArmMs);
    machine.handle(CarCommand::eForward, 0, 0);

    EXPECT_FALSE(machine.handle(CarCommand::eNone, 0, 10));
    EXPECT_EQ(machine.mode(), CarMode::eGuarded);
}

}  // namespace lab
}  // namespace vne
