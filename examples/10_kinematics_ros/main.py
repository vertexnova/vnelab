"""Task 10: fingertip position from measured links, and a joint-state message."""

from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _boot import install

ROOT = install()

from vertexnova.lab.kinematics import joint_state_message, planar_fingertip
from vertexnova.lab.hardware import load_hardware


def run() -> int:
    hardware = load_hardware(ROOT / "configs" / "so101_sim.yaml")
    length_1, length_2 = hardware.link_lengths_m
    straight = planar_fingertip(length_1, length_2, 0.0, 0.0)
    bent = planar_fingertip(length_1, length_2, math.pi / 2, 0.0)
    message = joint_state_message({"shoulder_pan": 0.0, "elbow_flex": 15.0}, hardware.angle_unit)
    print(f"straight={straight} bent={bent}")
    print(message)
    expected = length_1 + length_2
    if abs(straight[0] - expected) > 1e-9 or abs(straight[1]) > 1e-9:
        return 1
    if abs(bent[0]) > 1e-9 or abs(bent[1] - expected) > 1e-9:
        return 1
    if message["angle_unit"] != "deg":
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
