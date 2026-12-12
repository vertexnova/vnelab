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

// diff_drive: mixDiffDrive() and dutyFromCommand() with no motors. After a reset it prints one line per twist:
//
//   v:0.80,w:0.50,left:0.23,right:1.00,l:105,r:255
//
// v, w         the twist, each -1 to 1; positive w turns left
// left, right  the wheel commands after mixing and scaling
// l, r         the signed duties HBridgeMotor::drive() would get, with a deadband of kMinDuty
//
// No wiring. Open the Serial Monitor at 115200 baud, or press RESET to print the table again.

#include <vnelab.h>

constexpr int kMinDuty = 60;
constexpr int kMaxDuty = 255;

struct Twist {
    float v;
    float w;
};

// Straight, reverse, a spin each way, two arcs, one that needs scaling, a slow one and one past the range.
const Twist kTwists[] = {
    {0.5f, 0.0f},
    {-0.5f, 0.0f},
    {0.0f, 0.5f},
    {0.0f, -0.5f},
    {0.5f, 0.25f},
    {0.5f, -0.25f},
    {0.8f, 0.5f},
    {0.05f, 0.0f},
    {2.0f, 0.0f},
};
constexpr uint8_t kTwistCount = sizeof(kTwists) / sizeof(kTwists[0]);

void setup() {
    Serial.begin(115200);
    for (uint8_t i = 0; i < kTwistCount; ++i) {
        const Twist& twist = kTwists[i];
        const vne::lab::WheelCommand wheels = vne::lab::mixDiffDrive(twist.v, twist.w);

        vne::lab::TelemetryLine line(Serial);
        line.add(F("v"), twist.v, 2).add(F("w"), twist.w, 2);
        line.add(F("left"), wheels.left, 2).add(F("right"), wheels.right, 2);
        line.add(F("l"), static_cast<long>(vne::lab::dutyFromCommand(wheels.left, kMinDuty, kMaxDuty)));
        line.add(F("r"), static_cast<long>(vne::lab::dutyFromCommand(wheels.right, kMinDuty, kMaxDuty)));
        line.end();
    }
}

void loop() {}
