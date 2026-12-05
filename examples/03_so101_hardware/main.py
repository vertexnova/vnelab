"""Task 3: diagnose the real SO-101 hardware and the simulator that stands in for it."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _boot import install

ROOT = install()

from vertexnova.lab.diagnostics import diagnose, failed
from vertexnova.lab.hardware import load_hardware


def run() -> int:
    sim = diagnose(load_hardware(ROOT / "configs" / "so101_sim.yaml"))
    real = diagnose(load_hardware(ROOT / "configs" / "so101.yaml"))
    print("so101_sim")
    _print(sim)
    print("so101")
    _print(real)
    if failed(sim):
        return 1
    return 0


def _print(checks) -> None:
    for check in checks:
        print(f"  {'ok' if check.ok else 'FAIL':4} {check.name}: {check.detail}")


if __name__ == "__main__":
    raise SystemExit(run())
