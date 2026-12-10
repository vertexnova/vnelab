# ----------------------------------------------------------------------
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
# ----------------------------------------------------------------------

"""Checks that name the wire, port, or file before a record or rollout."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from vertexnova.lab.hardware import Hardware
from vertexnova.lab.tasks.spec import Task

KINDS = {"sim", "serial", "so101"}
BROWNOUT_RATIO = 0.85


@dataclass(frozen=True)
class Check:
    name: str
    ok: bool
    detail: str


def diagnose(hardware: Hardware) -> list[Check]:
    return [
        _kind(hardware),
        *_joints(hardware),
        _servo_ids(hardware),
        *_cameras(hardware),
        *_ports(hardware),
        _supply(hardware),
        _calibration(hardware),
        _arm_ids(hardware),
    ]


def check_task(hardware: Hardware, task: Task) -> list[Check]:
    missing = [name for name in task.cameras if name not in hardware.cameras]
    if missing:
        return [Check("task_cameras", False, f"{task.name} expects cameras {missing}")]
    overlap = sorted(set(task.positions) & set(task.held_out_positions))
    held = Check(
        "held_out",
        True,
        f"held out {list(task.held_out_positions)} from {list(task.positions)}",
    )
    if overlap:
        held = Check("held_out", True, f"training skips held-out positions {overlap}")
    return [Check("task_cameras", True, f"{task.name} cameras match {hardware.name}"), held]


def failed(checks: list[Check]) -> list[Check]:
    return [check for check in checks if not check.ok]


def _kind(hardware: Hardware) -> Check:
    if hardware.kind in KINDS:
        return Check("kind", True, hardware.kind)
    return Check("kind", False, f"unknown kind {hardware.kind}")


def _joints(hardware: Hardware) -> list[Check]:
    bad = [name for name, joint in hardware.joints.items() if joint.min >= joint.max]
    if bad:
        return [Check("joint_limits", False, f"min must be below max for {bad}")]
    return [Check("joint_limits", True, f"{len(hardware.joints)} joints")]


def _servo_ids(hardware: Hardware) -> Check:
    ids = [joint.servo_id for joint in hardware.joints.values() if joint.servo_id is not None]
    if len(ids) != len(set(ids)):
        return Check("servo_ids", False, f"duplicate servo ids {ids}")
    return Check("servo_ids", True, f"{len(ids)} ids")


def _cameras(hardware: Hardware) -> list[Check]:
    checks = []
    for name, camera in hardware.cameras.items():
        ok = camera.width > 0 and camera.height > 0 and camera.fps > 0
        detail = f"{name} index {camera.index} {camera.width}x{camera.height}@{camera.fps}"
        checks.append(Check(f"camera:{name}", ok, detail))
    if hardware.kind == "so101" and not hardware.cameras:
        checks.append(Check("cameras", False, "so101 hardware needs at least one camera"))
    return checks


def _ports(hardware: Hardware) -> list[Check]:
    if hardware.kind == "sim":
        return [Check("port", hardware.port == "sim", f"sim port is {hardware.port}")]
    if hardware.kind == "serial":
        return [_device("port", hardware.port)]
    return [
        _device("follower_port", hardware.follower_port),
        _device("leader_port", hardware.leader_port),
    ]


def _device(name: str, port: str | None) -> Check:
    if not port:
        return Check(name, False, "missing port")
    if port == "sim":
        return Check(name, True, "sim")
    path = Path(port)
    if path.exists():
        return Check(name, True, port)
    return Check(name, False, f"{port} is not present")


def _supply(hardware: Hardware) -> Check:
    if hardware.supply_nominal_v is None:
        return Check("supply", True, "nominal voltage not set")
    if hardware.supply_nominal_v <= 0:
        return Check("supply", False, "nominal voltage must be positive")
    if hardware.supply_measured_v is None:
        return Check("supply", True, f"nominal {hardware.supply_nominal_v} V, not measured yet")
    if hardware.supply_measured_v < BROWNOUT_RATIO * hardware.supply_nominal_v:
        return Check(
            "supply",
            False,
            f"measured {hardware.supply_measured_v} V is low against {hardware.supply_nominal_v} V",
        )
    return Check("supply", True, f"measured {hardware.supply_measured_v} V")


def _calibration(hardware: Hardware) -> Check:
    if not hardware.calibration_dir:
        return Check("calibration", True, "calibration dir not set")
    path = Path(hardware.calibration_dir).expanduser()
    if path.is_dir():
        return Check("calibration", True, str(path))
    return Check("calibration", False, f"{path} is not a directory")


def _arm_ids(hardware: Hardware) -> Check:
    if hardware.kind != "so101":
        return Check("arm_ids", True, "not so101 hardware")
    if not hardware.follower_id or not hardware.leader_id:
        return Check("arm_ids", False, "follower_id and leader_id are required")
    if hardware.follower_id == hardware.leader_id:
        return Check("arm_ids", False, "follower and leader ids must differ")
    return Check("arm_ids", True, f"{hardware.follower_id} / {hardware.leader_id}")
