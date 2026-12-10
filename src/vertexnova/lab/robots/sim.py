# ----------------------------------------------------------------------
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
# ----------------------------------------------------------------------

"""A robot that moves in process so the lab runs before the arm is plugged in."""

from __future__ import annotations

from vertexnova.lab.hardware import Hardware
from vertexnova.lab.observation import Action, Image, Observation
from vertexnova.lab.safety.limits import Estop


class SimRobot:
    def __init__(self, hardware: Hardware, estop: Estop | None = None) -> None:
        self.hardware = hardware
        self.estop = estop or Estop()
        self.connected = False
        self.positions = {name: (joint.min + joint.max) / 2 for name, joint in hardware.joints.items()}
        self._start = dict(self.positions)

    def connect(self) -> None:
        self.connected = True

    def close(self) -> None:
        self.connected = False

    def reset(self, start: dict[str, float] | None = None) -> None:
        self.positions = dict(start or self._start)

    def read(self) -> Observation:
        images = {name: Image(width=1, height=1, pixels=((0, 0, 0),)) for name in self.hardware.cameras}
        return Observation(images=images, joints=dict(self.positions))

    def write(self, action: Action) -> None:
        if not self.connected:
            raise RuntimeError("connect the robot before writing")
        if self.estop.tripped:
            raise RuntimeError("estop")
        for name, target in action.joints.items():
            current = self.positions[name]
            self.positions[name] = current + 0.5 * (target - current)
