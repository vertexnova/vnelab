# ----------------------------------------------------------------------
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
# ----------------------------------------------------------------------

"""04_follower/04_calibrate: write calibration files and the LeRobot calibrate commands."""

from __future__ import annotations

from pathlib import Path

from vertexnova.lab.calibration import calibration_document, save_calibration
from vertexnova.lab.hardware import load_hardware
from vertexnova.lab.robots.so101 import calibrate_follower_argv, calibrate_leader_argv

ROOT = Path(__file__).resolve().parents[3]


def run(out_dir: Path | None = None) -> int:
    hardware = load_hardware(ROOT / "configs" / "so101_sim.yaml")
    directory = out_dir or (Path(__file__).resolve().parent / "out")
    follower_id = hardware.follower_id or "follower"
    leader_id = hardware.leader_id or "leader"
    follower = save_calibration(directory, follower_id, calibration_document(hardware, follower_id))
    leader = save_calibration(directory, leader_id, calibration_document(hardware, leader_id))
    print(" ".join(calibrate_follower_argv(hardware)))
    print(" ".join(calibrate_leader_argv(hardware)))
    print(follower)
    print(leader)
    if not follower.is_file() or not leader.is_file():
        return 1
    if hardware.follower_id == hardware.leader_id:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
