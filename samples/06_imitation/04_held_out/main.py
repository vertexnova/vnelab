# ----------------------------------------------------------------------
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
# ----------------------------------------------------------------------

"""06_imitation/04_held_out: a held-out table spot never enters the training manifest."""

from __future__ import annotations

from pathlib import Path

from vertexnova.lab.data.record import record_dataset
from vertexnova.lab.hardware import load_hardware
from vertexnova.lab.observation import Action
from vertexnova.lab.robots.sim import SimRobot
from vertexnova.lab.tasks.spec import load_task, train_positions
from vertexnova.lab.teleop.leader import ScriptedLeader

ROOT = Path(__file__).resolve().parents[3]


def run() -> int:
    hardware = load_hardware(ROOT / "configs" / "so101_sim.yaml")
    task = load_task(ROOT / "configs" / "tasks" / "pick_cube.yaml")
    robot = SimRobot(hardware)
    robot.connect()
    leader = ScriptedLeader([Action(joints={name: 0.0 for name in hardware.joints})])
    manifest = record_dataset(robot, leader, task, steps_per_episode=2)
    print(f"train={list(manifest.positions)} held_out={list(manifest.held_out_positions)}")
    robot.close()
    if list(manifest.positions) != list(train_positions(task)):
        return 1
    if "D" in manifest.positions or "D" not in manifest.held_out_positions:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
