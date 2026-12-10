# ----------------------------------------------------------------------
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
# ----------------------------------------------------------------------

"""Planar two-link fingertip position from measured link lengths."""

from __future__ import annotations

import math


def planar_fingertip(
    length_1: float,
    length_2: float,
    angle_1_rad: float,
    angle_2_rad: float,
) -> tuple[float, float]:
    """Fingertip in the base frame. Angles are radians. Joint 2 is relative to link 1."""

    angle_tip = angle_1_rad + angle_2_rad
    x = length_1 * math.cos(angle_1_rad) + length_2 * math.cos(angle_tip)
    y = length_1 * math.sin(angle_1_rad) + length_2 * math.sin(angle_tip)
    return (x, y)


def joint_state_message(joints: dict[str, float], angle_unit: str) -> dict[str, object]:
    """A ROS 2-shaped joint state body. Publishing it needs a ROS node later."""

    names = list(joints)
    return {
        "name": names,
        "position": [joints[name] for name in names],
        "angle_unit": angle_unit,
    }
