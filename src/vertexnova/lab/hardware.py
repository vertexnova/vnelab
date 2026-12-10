# ----------------------------------------------------------------------
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
# ----------------------------------------------------------------------

"""Measured hardware a task is allowed to run on: ports, limits, cameras, and supply."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

import yaml


@dataclass(frozen=True)
class JointLimit:
    min: float
    max: float
    servo_id: int | None = None


@dataclass(frozen=True)
class CameraConfig:
    index: int
    width: int
    height: int
    fps: int


@dataclass(frozen=True)
class Hardware:
    name: str
    kind: str
    angle_unit: str
    joints: dict[str, JointLimit]
    cameras: dict[str, CameraConfig]
    port: str | None = None
    follower_port: str | None = None
    leader_port: str | None = None
    follower_id: str | None = None
    leader_id: str | None = None
    calibration_dir: str | None = None
    supply_nominal_v: float | None = None
    supply_measured_v: float | None = None
    link_lengths_m: tuple[float, ...] = ()

    def fingerprint(self) -> str:
        payload = {
            "name": self.name,
            "kind": self.kind,
            "angle_unit": self.angle_unit,
            "joints": {
                name: {"min": joint.min, "max": joint.max, "servo_id": joint.servo_id}
                for name, joint in sorted(self.joints.items())
            },
            "cameras": {
                name: {
                    "index": camera.index,
                    "width": camera.width,
                    "height": camera.height,
                    "fps": camera.fps,
                }
                for name, camera in sorted(self.cameras.items())
            },
        }
        raw = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(raw.encode()).hexdigest()[:16]


def load_hardware(path: str | Path) -> Hardware:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path} did not contain a hardware mapping")
    joints = {
        name: JointLimit(
            min=float(spec["min"]),
            max=float(spec["max"]),
            servo_id=None if spec.get("servo_id") is None else int(spec["servo_id"]),
        )
        for name, spec in (data.get("joints") or {}).items()
    }
    cameras = {
        name: CameraConfig(
            index=int(spec["index"]),
            width=int(spec["width"]),
            height=int(spec["height"]),
            fps=int(spec["fps"]),
        )
        for name, spec in (data.get("cameras") or {}).items()
    }
    lengths = tuple(float(value) for value in (data.get("link_lengths_m") or ()))
    return Hardware(
        name=str(data["name"]),
        kind=str(data["kind"]),
        angle_unit=str(data.get("angle_unit", "deg")),
        joints=joints,
        cameras=cameras,
        port=data.get("port"),
        follower_port=data.get("follower_port"),
        leader_port=data.get("leader_port"),
        follower_id=data.get("follower_id"),
        leader_id=data.get("leader_id"),
        calibration_dir=data.get("calibration_dir"),
        supply_nominal_v=_optional_float(data.get("supply_nominal_v")),
        supply_measured_v=_optional_float(data.get("supply_measured_v")),
        link_lengths_m=lengths,
    )


def _optional_float(value: float | int | str | None) -> float | None:
    if value is None:
        return None
    return float(value)
