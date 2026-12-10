# ----------------------------------------------------------------------
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
# ----------------------------------------------------------------------

"""Clamp commands to the measured range, and refuse motion after estop."""

from __future__ import annotations

from vertexnova.lab.hardware import Hardware
from vertexnova.lab.observation import Action


class Estop:
    def __init__(self) -> None:
        self.tripped = False

    def trip(self) -> None:
        self.tripped = True

    def reset(self) -> None:
        self.tripped = False


def clamp_action(action: Action, hardware: Hardware) -> tuple[Action, bool]:
    """Return the action inside joint limits, and whether any value was cut."""

    limited = False
    joints: dict[str, float] = {}
    for name, value in action.joints.items():
        if name not in hardware.joints:
            raise KeyError(f"hardware {hardware.name} has no joint {name}")
        limit = hardware.joints[name]
        clamped = min(max(value, limit.min), limit.max)
        limited = limited or clamped != value
        joints[name] = clamped
    return Action(joints=joints), limited
