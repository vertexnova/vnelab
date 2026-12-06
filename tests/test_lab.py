"""Lab behavior that has to stay true for the next piece of hardware."""

from __future__ import annotations

import argparse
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
from vertexnova.lab.pwm import duty_from_value, pwm_frequency_hz
from vertexnova.lab.robots.serial_joint import format_joint_command
from vertexnova.lab.robots.sim import SimRobot
from vertexnova.lab.safety.limits import clamp_action
from vertexnova.lab.sensors.cube_detector import detect_red
from vertexnova.lab.tasks.spec import Task, load_task
from vertexnova.lab.telemetry import format_csv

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


# Samples whose main.py runs without hardware. Add a sample here when its main.py can run in CI.
SAMPLES = [
    "01_arduino/00_blink",
    "01_arduino/01_button",
    "01_arduino/02_serial_plot",
    "01_arduino/03_analog_pot",
    "01_arduino/04_pwm",
    "01_arduino/07_servo",
    "04_perception/02_color_segmentation",
    "05_follower/03_diagnostics",
    "05_follower/04_calibrate",
    "05_follower/06_forward_kinematics",
    "06_teleop/03_cameras",
    "07_imitation/00_record_dataset",
    "07_imitation/02_train_act",
    "07_imitation/03_eval_rollouts",
    "07_imitation/04_held_out",
    "07_imitation/06_second_task",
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
    spec.loader.exec_module(module)
    return module


def test_serial_plot_replay_rejects_bad_csv_files(tmp_path: Path) -> None:
    module = _load_sample("01_arduino/02_serial_plot")
    non_ascii = tmp_path / "non_ascii.csv"
    non_ascii.write_bytes(b"host_s,sine\n0,\xff\n1,2\n")
    assert module.run(non_ascii) == 1
    assert module.run(tmp_path / "missing.csv") == 2


POT_LABELS = ("raw", "avg", "volts", "deg", "shown")


def _pot_run(seconds: float, low: float, high: float, labels: tuple[str, ...] = POT_LABELS):
    """A 50 Hz run: the knob rises from `low` to `high` counts and falls back over the first 80 percent of the
    time, then holds still at the middle."""

    count = round(seconds * 50)
    times_s = [i / 50 for i in range(count)]
    rows = []
    for i in range(count):
        fraction = i / (count - 1)
        triangle = 1 - abs(2 * fraction / 0.8 - 1)
        base = low + (high - low) * triangle if fraction < 0.8 else (low + high) / 2
        counts = round(base) + (i % 3 - 1)  # A small deterministic wobble.
        values = {
            "raw": float(counts),
            "avg": float(counts),
            "volts": counts * 5 / 1023,
            "deg": counts * 270 / 1023,
            "shown": counts * 270 / 1023,
        }
        rows.append({label: values[label] for label in labels})
    return times_s, rows


def test_analog_pot_replay_accepts_a_full_sweep_and_rejects_bad_runs(tmp_path: Path) -> None:
    module = _load_sample("01_arduino/03_analog_pot")
    good = tmp_path / "good.csv"
    good.write_text(format_csv(*_pot_run(10.0, 5.0, 1015.0)))
    assert module.run(good) == 0
    short_sweep = tmp_path / "short_sweep.csv"
    short_sweep.write_text(format_csv(*_pot_run(10.0, 100.0, 600.0)))
    assert module.run(short_sweep) == 1
    too_short = tmp_path / "too_short.csv"
    too_short.write_text(format_csv(*_pot_run(0.5, 5.0, 1015.0)))
    assert module.run(too_short) == 1
    just_under = tmp_path / "just_under.csv"  # 50 rows at 50 Hz span 0.98 s: the row count alone would pass.
    just_under.write_text(format_csv(*_pot_run(1.0, 5.0, 1015.0)))
    assert module.run(just_under) == 1
    exactly_one_second = tmp_path / "exactly_one_second.csv"
    exactly_one_second.write_text(format_csv(*_pot_run(1.02, 5.0, 1015.0)))
    assert module.run(exactly_one_second) == 0
    times_s, rows = _pot_run(10.0, 5.0, 1015.0)
    rows[10]["avg"] = 1100.0  # A count the ADC cannot produce: the calibration must refuse it.
    out_of_range = tmp_path / "out_of_range.csv"
    out_of_range.write_text(format_csv(times_s, rows))
    assert module.run(out_of_range) == 1
    no_shown = tmp_path / "no_shown.csv"
    no_shown.write_text(format_csv(*_pot_run(10.0, 5.0, 1015.0, ("raw", "avg", "volts", "deg"))))
    assert module.run(no_shown) == 1
    assert module.run(tmp_path / "missing.csv") == 2


def _pwm_run(prescaler: int = 64, levels: int = 34, duty_shift: float = 0.0, measured: bool = True):
    """A 4 lines a second run of the 04_pwm sketch: a staircase 1 s per level, up and back down."""

    period_us = 1e6 / pwm_frequency_hz(prescaler)
    times_s: list[float] = []
    rows: list[dict[str, float]] = []
    for tick in range(levels * 4):
        level = (tick // 4) % 34
        value = level * 15 if level <= 17 else (34 - level) * 15
        duty = duty_from_value(value)
        row = {"pwm": float(value), "duty": duty, "freq_hz": 0.0, "high_us": 0.0, "low_us": 0.0}
        if 0 < value < 255 and measured:
            row.update(
                duty=duty + duty_shift,
                freq_hz=1e6 / period_us,
                high_us=round(duty * period_us),
                low_us=round((1 - duty) * period_us),
            )
        times_s.append(tick * 0.25)
        rows.append(row)
    return times_s, rows


def test_pwm_replay_accepts_a_good_run_and_checks_meter_readings(tmp_path: Path) -> None:
    module = _load_sample("01_arduino/04_pwm")
    good = tmp_path / "good.csv"
    good.write_text(format_csv(*_pwm_run()))
    assert module.run(good) == 0
    assert module.run(good, supply_v=4.9, meter=[(128.0, 2.46), (255.0, 4.9), (0.0, 0.0)]) == 0
    assert module.run(good, supply_v=4.9, meter=[(128.0, 1.5)]) == 1  # Far below duty x supply.
    assert module.run(good, supply_v=4.9, meter=[(128.0, 2.46), (64.0, 3.0)]) == 1  # One bad reading is enough.
    # Exactly 0.10 V off is inside the tolerance, though 0.8 - 0.7 is 0.10000000000000009 in floats.
    assert module.run(good, supply_v=0.7, meter=[(255.0, 0.8)]) == 0
    assert module.run(good, supply_v=0.7, meter=[(255.0, 0.6)]) == 0
    assert module.run(good, supply_v=0.7, meter=[(255.0, 0.8001)]) == 1  # Just beyond it.
    assert module.run(good, supply_v=0.7, meter=[(255.0, 0.5999)]) == 1


def test_pwm_replay_rejects_bad_runs(tmp_path: Path) -> None:
    module = _load_sample("01_arduino/04_pwm")

    def write(name: str, times_s: list[float], rows: list[dict[str, float]]) -> Path:
        path = tmp_path / name
        path.write_text(format_csv(times_s, rows))
        return path

    good = write("good.csv", *_pwm_run())
    assert module.run(good, prescaler=1024) == 1  # The frequency is far from the 30.6 Hz model.
    assert module.run(write("shifted.csv", *_pwm_run(duty_shift=0.1))) == 1  # Duty 0.1 above value / 255.
    assert module.run(write("just_over.csv", *_pwm_run(duty_shift=0.03))) == 1  # Over the 0.02 tolerance.
    assert module.run(write("just_under.csv", *_pwm_run(duty_shift=0.015))) == 0  # Inside it.
    assert module.run(write("no_loopback.csv", *_pwm_run(measured=False))) == 1  # No edges seen anywhere.
    times_s, rows = _pwm_run()
    assert module.run(write("few_levels.csv", times_s[:16], rows[:16])) == 1  # Only 4 distinct levels.
    assert module.run(write("no_pwm.csv", times_s, [{k: v for k, v in row.items() if k != "pwm"} for row in rows])) == 1
    rows[3]["pwm"] = 300.0
    assert module.run(write("pwm_out_of_range.csv", times_s, rows)) == 1
    non_ascii = tmp_path / "non_ascii.csv"
    non_ascii.write_bytes(b"host_s,pwm\n0,\xff\n1,2\n")
    assert module.run(non_ascii) == 1


def test_pwm_replay_reports_usage_errors_with_exit_2(tmp_path: Path) -> None:
    module = _load_sample("01_arduino/04_pwm")
    good = tmp_path / "good.csv"
    good.write_text(format_csv(*_pwm_run()))
    assert module.run(tmp_path / "missing.csv") == 2
    assert module.run(good, prescaler=100) == 2
    assert module.run(good, supply_v=0.0) == 2
    assert module.run(good, supply_v=float("nan")) == 2


def test_pwm_meter_argument_parser() -> None:
    module = _load_sample("01_arduino/04_pwm")
    assert module._meter_reading("128=2.41") == (128.0, 2.41)
    assert module._meter_reading("0=0") == (0.0, 0.0)
    for bad in ("128", "300=1", "x=1", "128=y", "128=-1", "-1=1", "128=nan"):
        with pytest.raises(argparse.ArgumentTypeError):
            module._meter_reading(bad)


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
