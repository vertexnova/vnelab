"""Task 5: the pick task may run only when its cameras exist on the hardware."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _boot import install

ROOT = install()

from vertexnova.lab.diagnostics import check_task, failed
from vertexnova.lab.hardware import load_hardware
from vertexnova.lab.tasks.spec import load_task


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
