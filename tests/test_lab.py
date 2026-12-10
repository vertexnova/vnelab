# ----------------------------------------------------------------------
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
# ----------------------------------------------------------------------

"""Lab behavior that has to stay true for the next piece of hardware."""

from __future__ import annotations

import importlib.util
import sys
import types
from pathlib import Path

import pytest

from vertexnova.lab import serial_log
from vertexnova.lab.cli import main
from vertexnova.lab.diagnostics import diagnose, failed
from vertexnova.lab.eval.run import evaluate
from vertexnova.lab.hardware import Hardware, JointLimit, load_hardware
from vertexnova.lab.observation import Action, Image
from vertexnova.lab.policies.act import GoalPolicy, train_argv
from vertexnova.lab.robots.serial_joint import format_joint_command
from vertexnova.lab.robots.sim import SimRobot
from vertexnova.lab.safety.limits import clamp_action
from vertexnova.lab.sensors.cube_detector import detect_red
from vertexnova.lab.tasks.spec import Task, load_task

ROOT = Path(__file__).resolve().parents[1]


def test_sim_hardware_passes_and_real_ports_are_reported() -> None:
    sim = diagnose(load_hardware(ROOT / "configs" / "so101_sim.yaml"))
    assert failed(sim) == []
    real = load_hardware(ROOT / "configs" / "so101.yaml")
    assert real.follower_id != real.leader_id
    assert real.fingerprint() != load_hardware(ROOT / "configs" / "so101_sim.yaml").fingerprint()


def test_brownout_and_duplicate_ids() -> None:
    sag = Hardware(
        name="sag",
        kind="sim",
        angle_unit="deg",
        joints={},
        cameras={},
        port="sim",
        supply_nominal_v=5.0,
        supply_measured_v=3.0,
    )
    assert any(check.name == "supply" and not check.ok for check in diagnose(sag))
    dup = Hardware(
        name="dup",
        kind="sim",
        angle_unit="deg",
        joints={
            "a": JointLimit(0, 1, servo_id=1),
            "b": JointLimit(0, 1, servo_id=1),
        },
        cameras={},
        port="sim",
    )
    assert any(check.name == "servo_ids" and not check.ok for check in diagnose(dup))


def test_clamp_and_serial_command() -> None:
    hardware = load_hardware(ROOT / "configs" / "servo.yaml")
    action, limited = clamp_action(Action(joints={"joint": 999}), hardware)
    assert limited
    assert action.joints["joint"] == 180
    assert format_joint_command("joint", 90) == b"joint 90.00\n"


def test_eval_tags() -> None:
    hardware = load_hardware(ROOT / "configs" / "so101_sim.yaml")
    task = load_task(ROOT / "configs" / "tasks" / "pick_cube.yaml")
    robot = SimRobot(hardware)
    robot.connect()
    goal = {name: 15.0 for name in hardware.joints}
    ok = evaluate(robot, GoalPolicy(goal), task, trials=1, steps=16)
    assert ok[0].tag == "ok"

    start = {name: joint.min for name, joint in hardware.joints.items()}
    miss = evaluate(robot, GoalPolicy(goal), task, trials=1, steps=1, start=start)
    assert miss[0].tag == "policy_miss"

    limited = evaluate(robot, GoalPolicy({name: 1000.0 for name in hardware.joints}), task, trials=1, steps=1)
    assert limited[0].tag == "limit"

    robot.estop.trip()
    stopped = evaluate(robot, GoalPolicy(goal), task, trials=1, steps=4, estop=robot.estop)
    assert stopped[0].tag == "estop"
    robot.estop.reset()

    blind = Task(
        name="blind",
        sentence="look",
        episode_s=1,
        reset_s=1,
        cameras=("not-mounted",),
        success="",
        positions=("A",),
        held_out_positions=(),
    )
    moved = evaluate(robot, GoalPolicy(goal), blind, trials=1, steps=4)
    assert moved[0].tag == "camera_moved"


def test_detector_and_train_command() -> None:
    image = Image(width=2, height=1, pixels=((255, 0, 0), (0, 0, 0)))
    box = detect_red(image)
    assert box is not None and (box.x, box.width) == (0, 1)
    argv = train_argv("vertexnova/pick-cube", "outputs/train/act")
    assert "--policy.type=act" in argv
    assert main([str(ROOT / "configs" / "so101_sim.yaml")]) == 0


def test_image_rejects_a_short_buffer() -> None:
    with pytest.raises(ValueError):
        Image(width=2, height=2, pixels=((0, 0, 0),))


# Samples whose main.py runs without hardware. Add a sample here when its main.py can run in CI. The 01_arduino
# samples have none: vnelab-plot checks their runs, and tests/test_plot.py loads every committed one.
SAMPLES = [
    "03_perception/02_color_segmentation",
    "04_follower/03_diagnostics",
    "04_follower/04_calibrate",
    "04_follower/06_forward_kinematics",
    "05_teleop/03_cameras",
    "06_imitation/00_record_dataset",
    "06_imitation/02_train_act",
    "06_imitation/03_eval_rollouts",
    "06_imitation/04_held_out",
    "06_imitation/06_second_task",
]


@pytest.mark.parametrize("sample", SAMPLES)
def test_sample(sample: str) -> None:
    module = _load_sample(sample)
    assert module.run() == 0, sample


def _load_sample(sample: str, filename: str = "main.py"):
    path = ROOT / "samples" / sample / filename
    spec = importlib.util.spec_from_file_location(f"{sample}/{filename}".replace("/", "_"), path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # A dataclass looks its own module up here.
    spec.loader.exec_module(module)
    return module


def test_serial_logger_exits_1_when_a_label_cannot_be_written(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    class FakeSerial:
        def __init__(self, *args: object, **kwargs: object) -> None:
            pass

        def __enter__(self) -> FakeSerial:
            return self

        def __exit__(self, *exc: object) -> None:
            pass

        def reset_input_buffer(self) -> None:
            pass

        def readline(self) -> bytes:
            return b"host_s:1,a:2\n"  # Parses as telemetry, but host_s is the CSV's own time column.

    fake = types.ModuleType("serial")
    fake.__dict__.update(Serial=FakeSerial, SerialException=type("SerialException", (OSError,), {}))
    monkeypatch.setitem(sys.modules, "serial", fake)
    monkeypatch.setattr(serial_log.time, "sleep", lambda seconds: None)

    out = tmp_path / "run.csv"
    assert serial_log.log("/dev/fake", 0.05, out) == 1
    assert "reserved" in capsys.readouterr().err
    assert not out.exists()


def test_serial_logger_exits_2_and_closes_the_port_when_it_vanishes(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    termios = pytest.importorskip("termios")  # POSIX only: pyserial leaves termios.error unwrapped there.
    closed: list[bool] = []

    class FakeSerial:
        def __init__(self, *args: object, **kwargs: object) -> None:
            pass

        def __enter__(self) -> FakeSerial:
            return self

        def __exit__(self, *exc: object) -> None:
            closed.append(True)

        def reset_input_buffer(self) -> None:
            raise termios.error(5, "Input/output error")  # The Uno was unplugged during the reset wait.

    fake = types.ModuleType("serial")
    fake.__dict__.update(Serial=FakeSerial, SerialException=type("SerialException", (OSError,), {}))
    monkeypatch.setitem(sys.modules, "serial", fake)
    monkeypatch.setattr(serial_log.time, "sleep", lambda seconds: None)

    out = tmp_path / "run.csv"
    assert serial_log.log("/dev/fake", 1.0, out) == 2
    assert closed == [True]
    assert not out.exists()
