# ----------------------------------------------------------------------
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
# ----------------------------------------------------------------------

"""Checks that say what is wrong, and where: a hardware file, a task, or a run of telemetry from any board.

    for check in check_run(load_csv(text)):   # or diagnose(hardware), check_task(hardware, task)
        print(check)                          # "warn stalls: 3 intervals over 40 ms, worst 54 ms at 12.3 s"

A check is ok, warn (worth a look, nothing is broken) or fail (fix it before you trust the run or the robot).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from statistics import median

from vertexnova.lab.hardware import Hardware
from vertexnova.lab.tasks.spec import Task
from vertexnova.lab.telemetry import BOARD_CLOCK, Run, parse_line

KINDS = {"sim", "serial", "so101"}
BROWNOUT_RATIO = 0.85
BAD_LINES_FAIL = 0.01  # Over 1% bad lines is a wrong baud rate, a wrong format, or a second writer, not a glitch.
STALL_FACTOR = 2.0  # An interval over twice the usual one: the loop was held up (a blocking call, a slow print).


class Level(Enum):
    OK = "ok"
    WARN = "warn"
    FAIL = "FAIL"


@dataclass(frozen=True)
class Check:
    name: str
    level: Level
    detail: str

    @property
    def ok(self) -> bool:
        """True unless the check failed: a warning is worth a look, but it does not stop a run."""

        return self.level is not Level.FAIL

    def __str__(self) -> str:
        return f"{self.level.value:4} {self.name}: {self.detail}"


def failed(checks: list[Check]) -> list[Check]:
    return [check for check in checks if not check.ok]


# --- A run of telemetry, from any board -------------------------------------------------------------------------


def check_run(run: Run) -> list[Check]:
    """What a run of telemetry says about the board and the link: lines, bad lines, clock, resets, rate, stalls."""

    checks = [_lines(run), _bad_lines(run)]
    if len(run.rows) < 2:
        return checks
    has_clock = BOARD_CLOCK in run.labels
    clock = f"board clock {BOARD_CLOCK}" if has_clock else "host time"
    times_s = run.clock_s()
    # Whole microseconds, so that "twice the usual interval" is exact and not at the mercy of t_ms / 1000.
    raw_us = [(later - earlier) * 1e6 for earlier, later in zip(times_s, times_s[1:], strict=False)]
    if not all(math.isfinite(step) for step in raw_us):
        return checks + [Check("clock", Level.FAIL, f"{clock} jumps too far to measure: check the values")]
    steps_us = [round(step) for step in raw_us]
    if has_clock:
        checks += [Check("clock", Level.OK, clock), _resets(run, steps_us)]
    else:
        checks.append(Check("clock", Level.WARN, f"no {BOARD_CLOCK}: timed by host time, which includes USB buffering"))
    forward_us = [step for step in steps_us if step >= 0]  # A reset is reported once, not also as a stall.
    usual_us = median(forward_us) if forward_us else 0
    if usual_us <= 0:
        checks.append(Check("rate", Level.WARN, f"lines arrive faster than {clock} can tell apart"))
        return checks + [_constant(run)]
    rate = f"{1e6 / usual_us:.1f} lines/s, one every {usual_us / 1000:.1f} ms ({clock})"
    checks += [Check("rate", Level.OK, rate), _stalls(times_s, steps_us, usual_us)]
    return checks + [_constant(run)]


def _lines(run: Run) -> Check:
    count = len(run.rows)
    if count < 2:
        return Check("lines", Level.FAIL, f"{count} good lines, need at least 2")
    return Check("lines", Level.OK, f"{count} over {run.times_s[-1] - run.times_s[0]:.1f} s")


def _bad_lines(run: Run) -> Check:
    if run.bad_lines is None:
        return Check("bad_lines", Level.WARN, "not recorded: a CSV keeps only good lines (vnelab-log counts them)")
    if run.bad_lines == 0:
        return Check("bad_lines", Level.OK, "none")
    share = run.bad_lines / (run.bad_lines + len(run.rows))
    level = Level.FAIL if share > BAD_LINES_FAIL else Level.WARN
    first = f"; first {run.bad_examples[0]!r}" if run.bad_examples else ""
    return Check("bad_lines", level, f"{run.bad_lines} ({share:.1%}): {_why_bad(run.bad_examples)}{first}")


def _why_bad(examples: tuple[str, ...]) -> str:
    """The likely cause, from what the bad lines look like."""

    if any(not text.isascii() or not text.isprintable() for text in examples):
        return "garbage, so check the baud rate on both ends"
    for text in examples:
        try:
            parse_line(text)
        except ValueError:
            continue
        return "lines with other labels: a debug print, or a second program on the port"
    return "lines that break the format (docs/telemetry.md)"


def _resets(run: Run, steps_us: list[int]) -> Check:
    back = [index for index, step in enumerate(steps_us) if step < 0]
    if not back:
        return Check("resets", Level.OK, "none")
    at_s = run.times_s[back[0] + 1]
    detail = f"{BOARD_CLOCK} went back {len(back)} time(s), first at host {at_s:.1f} s: the board restarted"
    return Check("resets", Level.FAIL, detail + " (a supply dip, a short, or a watchdog)")


def _stalls(times_s: list[float], steps_us: list[int], usual_us: float) -> Check:
    limit_us = STALL_FACTOR * usual_us
    slow = [index for index, step in enumerate(steps_us) if step > limit_us]
    if not slow:
        return Check("stalls", Level.OK, f"none over {limit_us / 1000:.0f} ms")
    worst = max(slow, key=lambda index: steps_us[index])
    worst_ms = steps_us[worst] / 1000
    detail = f"{len(slow)} over {limit_us / 1000:.0f} ms, worst {worst_ms:.0f} ms at {times_s[worst]:.1f} s"
    return Check("stalls", Level.WARN, detail)


def _constant(run: Run) -> Check:
    flat = [label for label in run.labels if label != BOARD_CLOCK and len(set(run.column(label))) == 1]
    if not flat:
        return Check("constant", Level.OK, "every channel changed")
    values = ", ".join(f"{label}={run.rows[0][label]:g}" for label in flat)
    return Check("constant", Level.OK, f"never changed: {values}")


# --- A hardware file and a task ---------------------------------------------------------------------------------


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
        return [Check("task_cameras", Level.FAIL, f"{task.name} expects cameras {missing}")]
    overlap = sorted(set(task.positions) & set(task.held_out_positions))
    held = Check("held_out", Level.OK, f"held out {list(task.held_out_positions)} from {list(task.positions)}")
    if overlap:
        held = Check("held_out", Level.OK, f"training skips held-out positions {overlap}")
    return [Check("task_cameras", Level.OK, f"{task.name} cameras match {hardware.name}"), held]


def _kind(hardware: Hardware) -> Check:
    if hardware.kind in KINDS:
        return Check("kind", Level.OK, hardware.kind)
    return Check("kind", Level.FAIL, f"unknown kind {hardware.kind}")


def _joints(hardware: Hardware) -> list[Check]:
    bad = [name for name, joint in hardware.joints.items() if joint.min >= joint.max]
    if bad:
        return [Check("joint_limits", Level.FAIL, f"min must be below max for {bad}")]
    return [Check("joint_limits", Level.OK, f"{len(hardware.joints)} joints")]


def _servo_ids(hardware: Hardware) -> Check:
    ids = [joint.servo_id for joint in hardware.joints.values() if joint.servo_id is not None]
    if len(ids) != len(set(ids)):
        return Check("servo_ids", Level.FAIL, f"duplicate servo ids {ids}")
    return Check("servo_ids", Level.OK, f"{len(ids)} ids")


def _cameras(hardware: Hardware) -> list[Check]:
    checks = []
    for name, camera in hardware.cameras.items():
        good = camera.width > 0 and camera.height > 0 and camera.fps > 0
        detail = f"{name} index {camera.index} {camera.width}x{camera.height}@{camera.fps}"
        checks.append(Check(f"camera:{name}", Level.OK if good else Level.FAIL, detail))
    if hardware.kind == "so101" and not hardware.cameras:
        checks.append(Check("cameras", Level.FAIL, "so101 hardware needs at least one camera"))
    return checks


def _ports(hardware: Hardware) -> list[Check]:
    if hardware.kind == "sim":
        level = Level.OK if hardware.port == "sim" else Level.FAIL
        return [Check("port", level, f"sim port is {hardware.port}")]
    if hardware.kind == "serial":
        return [_device("port", hardware.port)]
    return [
        _device("follower_port", hardware.follower_port),
        _device("leader_port", hardware.leader_port),
    ]


def _device(name: str, port: str | None) -> Check:
    if not port:
        return Check(name, Level.FAIL, "missing port")
    if port == "sim":
        return Check(name, Level.OK, "sim")
    if Path(port).exists():
        return Check(name, Level.OK, port)
    return Check(name, Level.FAIL, f"{port} is not present")


def _supply(hardware: Hardware) -> Check:
    if hardware.supply_nominal_v is None:
        level = Level.OK if hardware.kind == "sim" else Level.WARN
        return Check("supply", level, "nominal voltage not set")
    if hardware.supply_nominal_v <= 0:
        return Check("supply", Level.FAIL, "nominal voltage must be positive")
    if hardware.supply_measured_v is None:
        detail = f"nominal {hardware.supply_nominal_v} V, not measured yet: measure it and set supply_measured_v"
        return Check("supply", Level.WARN, detail)
    if hardware.supply_measured_v < BROWNOUT_RATIO * hardware.supply_nominal_v:
        detail = f"measured {hardware.supply_measured_v} V is low against {hardware.supply_nominal_v} V"
        return Check("supply", Level.FAIL, detail)
    return Check("supply", Level.OK, f"measured {hardware.supply_measured_v} V")


def _calibration(hardware: Hardware) -> Check:
    if not hardware.calibration_dir:
        level = Level.WARN if hardware.kind == "so101" else Level.OK
        return Check("calibration", level, "calibration dir not set")
    path = Path(hardware.calibration_dir).expanduser()
    if path.is_dir():
        return Check("calibration", Level.OK, str(path))
    return Check("calibration", Level.FAIL, f"{path} is not a directory")


def _arm_ids(hardware: Hardware) -> Check:
    if hardware.kind != "so101":
        return Check("arm_ids", Level.OK, "not so101 hardware")
    if not hardware.follower_id or not hardware.leader_id:
        return Check("arm_ids", Level.FAIL, "follower_id and leader_id are required")
    if hardware.follower_id == hardware.leader_id:
        return Check("arm_ids", Level.FAIL, "follower and leader ids must differ")
    return Check("arm_ids", Level.OK, f"{hardware.follower_id} / {hardware.leader_id}")
