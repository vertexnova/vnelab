#pragma once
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

// The car's test scenarios: tables of (v, w, ms) rows for vne::lab::ScriptPlayer. A scenario is an open-loop policy
// indexed by time. Each one runs once after the arming time and ends with the car held still. Included once, by
// 10_smart_car.ino.
//
//   1 square: forward 1 s at v 0.5, pause, spin left kTurnMs at w 0.5, pause, four times
//   2 straight: forward 2 s at v 0.5, pause, reverse 2 s
//   3 spins: left 2 s at w 0.5, pause, right 2 s
//   4 arcs: v 0.8 and w 0.5 for 4 s, pause, the mirror arc (the mixer has to scale both of them)
//   5 steps: v 0.1, 0.2, 0.4, 0.7 and 1.0, 1 s each

#include <vnelab.h>

namespace scripts {

using vne::lab::Segment;

constexpr uint16_t kPauseMs = 500;  // Between moves, so each one starts from rest.
constexpr uint16_t kTurnMs = 600;   // A guess for 90 degrees at w 0.5: set it from the measured turn rate.

// The Uno copies these tables into its 2 KB of RAM at startup, 10 bytes a row.
const Segment kSquare[] = {
    {0.5f, 0.0f, 1000},
    {0.0f, 0.0f, kPauseMs},
    {0.0f, 0.5f, kTurnMs},
    {0.0f, 0.0f, kPauseMs},
    {0.5f, 0.0f, 1000},
    {0.0f, 0.0f, kPauseMs},
    {0.0f, 0.5f, kTurnMs},
    {0.0f, 0.0f, kPauseMs},
    {0.5f, 0.0f, 1000},
    {0.0f, 0.0f, kPauseMs},
    {0.0f, 0.5f, kTurnMs},
    {0.0f, 0.0f, kPauseMs},
    {0.5f, 0.0f, 1000},
    {0.0f, 0.0f, kPauseMs},
    {0.0f, 0.5f, kTurnMs},
};
const Segment kStraight[] = {
    {0.5f, 0.0f, 2000},
    {0.0f, 0.0f, kPauseMs},
    {-0.5f, 0.0f, 2000},
};
const Segment kSpins[] = {
    {0.0f, 0.5f, 2000},
    {0.0f, 0.0f, kPauseMs},
    {0.0f, -0.5f, 2000},
};
const Segment kArcs[] = {
    {0.8f, 0.5f, 4000},
    {0.0f, 0.0f, kPauseMs},
    {0.8f, -0.5f, 4000},
};
const Segment kSteps[] = {
    {0.1f, 0.0f, 1000},
    {0.2f, 0.0f, 1000},
    {0.4f, 0.0f, 1000},
    {0.7f, 0.0f, 1000},
    {1.0f, 0.0f, 1000},
};

struct Scenario {
    const Segment* rows;
    uint8_t count;
};

// Scenario n is kScenarios[n - 1].
const Scenario kScenarios[] = {
    {kSquare, sizeof(kSquare) / sizeof(kSquare[0])},
    {kStraight, sizeof(kStraight) / sizeof(kStraight[0])},
    {kSpins, sizeof(kSpins) / sizeof(kSpins[0])},
    {kArcs, sizeof(kArcs) / sizeof(kArcs[0])},
    {kSteps, sizeof(kSteps) / sizeof(kSteps[0])},
};
constexpr uint8_t kScenarioCount = sizeof(kScenarios) / sizeof(kScenarios[0]);

}  // namespace scripts
