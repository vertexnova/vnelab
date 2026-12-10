# ----------------------------------------------------------------------
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
# ----------------------------------------------------------------------

"""06_imitation/00_record_dataset: record training episodes and write a manifest pinned to the hardware."""

from __future__ import annotations

from pathlib import Path

from vertexnova.lab.data.record import record_dataset, write_manifest
from vertexnova.lab.hardware import load_hardware
from vertexnova.lab.observation import Action
from vertexnova.lab.robots.sim import SimRobot
from vertexnova.lab.robots.so101 import record_argv
from vertexnova.lab.tasks.spec import load_task
from vertexnova.lab.teleop.leader import ScriptedLeader

ROOT = Path(__file__).resolve().parents[3]


def run(out_dir: Path | None = None) -> int:
    hardware = load_hardware(ROOT / "configs" / "so101_sim.yaml")
    task = load_task(ROOT / "configs" / "tasks" / "pick_cube.yaml")
    robot = SimRobot(hardware)
    robot.connect()
    leader = ScriptedLeader([Action(joints={name: 20.0 for name in hardware.joints})])
    manifest = record_dataset(robot, leader, task, steps_per_episode=4, episodes_per_position=1)
    directory = out_dir or (Path(__file__).resolve().parent / "out")
    path = write_manifest(directory / "manifest.json", manifest)
    print(" ".join(record_argv(hardware, task, "vertexnova/pick-cube", len(manifest.episodes))))
    print(f"{path} episodes={len(manifest.episodes)} positions={list(manifest.positions)}")
    robot.close()
    if "D" in manifest.positions or len(manifest.episodes) != 3:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
