"""Task 4: write calibration files and the LeRobot calibrate commands."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _boot import install

ROOT = install()

from vertexnova.lab.calibration import calibration_document, save_calibration
from vertexnova.lab.hardware import load_hardware
from vertexnova.lab.robots.so101 import calibrate_follower_argv, calibrate_leader_argv


def run(out_dir: Path | None = None) -> int:
    hardware = load_hardware(ROOT / "configs" / "so101_sim.yaml")
    directory = out_dir or (Path(__file__).resolve().parent / "out")
    follower = save_calibration(directory, hardware.follower_id or "follower", calibration_document(hardware, hardware.follower_id or "follower"))
    leader = save_calibration(directory, hardware.leader_id or "leader", calibration_document(hardware, hardware.leader_id or "leader"))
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
