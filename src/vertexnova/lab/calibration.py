# ----------------------------------------------------------------------
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
# ----------------------------------------------------------------------

"""Calibration files diagnostics and later policies can find again."""

from __future__ import annotations

import json
from pathlib import Path

from vertexnova.lab.hardware import Hardware


def calibration_document(hardware: Hardware, arm_id: str) -> dict[str, object]:
    return {
        "arm_id": arm_id,
        "hardware": hardware.name,
        "hardware_fingerprint": hardware.fingerprint(),
        "angle_unit": hardware.angle_unit,
        "homed_mid": True,
        "joints": {
            name: {"min": joint.min, "max": joint.max, "servo_id": joint.servo_id}
            for name, joint in hardware.joints.items()
        },
    }


def save_calibration(directory: str | Path, arm_id: str, document: dict[str, object]) -> Path:
    path = Path(directory)
    path.mkdir(parents=True, exist_ok=True)
    target = path / f"{arm_id}.json"
    target.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return target
