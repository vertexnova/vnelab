# ----------------------------------------------------------------------
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
# ----------------------------------------------------------------------

"""04_follower/03_diagnostics: diagnose the real SO-101 hardware and the simulator that stands in for it."""

from __future__ import annotations

from pathlib import Path

from vertexnova.lab.diagnostics import diagnose, failed
from vertexnova.lab.hardware import load_hardware

ROOT = Path(__file__).resolve().parents[3]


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
