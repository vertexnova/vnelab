# ----------------------------------------------------------------------
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
# ----------------------------------------------------------------------

"""05_teleop/03_cameras: the pick task may run only when its cameras exist on the hardware."""

from __future__ import annotations

from pathlib import Path

from vertexnova.lab.diagnostics import check_task, failed
from vertexnova.lab.hardware import load_hardware
from vertexnova.lab.tasks.spec import load_task

ROOT = Path(__file__).resolve().parents[3]


def run() -> int:
    hardware = load_hardware(ROOT / "configs" / "so101_sim.yaml")
    task = load_task(ROOT / "configs" / "tasks" / "pick_cube.yaml")
    checks = check_task(hardware, task)
    for check in checks:
        print(f"{'ok' if check.ok else 'FAIL':4} {check.name}: {check.detail}")
    print(task.sentence)
    if failed(checks):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
