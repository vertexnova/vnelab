# ----------------------------------------------------------------------
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
# ----------------------------------------------------------------------

"""06_imitation/06_second_task: a second task is a new yaml. Record and eval stay the same."""

from __future__ import annotations

from pathlib import Path

from vertexnova.lab.data.record import record_dataset
from vertexnova.lab.hardware import load_hardware
from vertexnova.lab.observation import Action
from vertexnova.lab.robots.sim import SimRobot
from vertexnova.lab.tasks.spec import load_task
from vertexnova.lab.teleop.leader import ScriptedLeader

ROOT = Path(__file__).resolve().parents[3]


def run() -> int:
    hardware = load_hardware(ROOT / "configs" / "so101_sim.yaml")
    first = load_task(ROOT / "configs" / "tasks" / "pick_cube.yaml")
    second = load_task(ROOT / "configs" / "tasks" / "pick_cube_v2.yaml")
    robot = SimRobot(hardware)
    robot.connect()
    leader = ScriptedLeader([Action(joints={name: 5.0 for name in hardware.joints})])
    recorded = record_dataset(robot, leader, second, steps_per_episode=2)
    print(f"first={first.name} second={recorded.task} sentence={recorded.sentence}")
    robot.close()
    if recorded.task != "pick_cube_v2" or recorded.sentence == first.sentence:
        return 1
    if recorded.positions != ("A",):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
