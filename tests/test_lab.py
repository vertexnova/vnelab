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
from vertexnova.lab.filters import median_of_valid
from vertexnova.lab.hardware import Hardware, JointLimit, load_hardware
from vertexnova.lab.motor import ramp_pwm
from vertexnova.lab.observation import Action, Image
from vertexnova.lab.policies.act import GoalPolicy, train_argv
from vertexnova.lab.pwm import duty_from_value, pwm_frequency_hz
from vertexnova.lab.robots.serial_joint import format_joint_command
from vertexnova.lab.robots.sim import SimRobot
from vertexnova.lab.safety import StopLatch
from vertexnova.lab.safety.limits import clamp_action
from vertexnova.lab.sensors.cube_detector import detect_red
from vertexnova.lab.servo import slew_us, target_us_from_counts
from vertexnova.lab.tasks.spec import Task, load_task
from vertexnova.lab.telemetry import format_csv
from vertexnova.lab.ultrasonic import board_mm, obstacle_near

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
    "01_arduino/05_fixed_rate_loop",
    "01_arduino/06_estop_lcd",
    "01_arduino/07_servo",
    "01_arduino/08_dc_motor_hbridge",
    # Disabled for now: 09 has no data/run.csv yet, because no session with tape-measured holds has been recorded.
    # Record one (see its README), commit it with the plot and main.py's output, then uncomment this line. Until
    # then its replay rules are still tested below on synthetic sessions (the test_range_replay_* tests).
    # "01_arduino/09_ultrasonic",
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


LOOP_PERIOD_US = 20_000
LOOP_TICKS_PER_MODE = 250


def _loop_run(
    modes: tuple[int, ...] = (0, 1, 2, 3),
    delay_runs_on_time: bool = False,
    mode1_keeps_up: bool = False,
    mode2_drift_us: float = 0.0,
    mode3_wobble_us: float = 5.0,
    host_scale: float = 1.0,
):
    """Four 5 s stretches of a 50 Hz loop with a late tick every 20th, as the 05_fixed_rate_loop sketch logs them.

    Mode 0 adds 5 ms to every gap, mode 1 never repays a late tick, modes 2 and 3 return to their grid. Each knob
    breaks one of those.
    """

    times_s: list[float] = []
    rows: list[dict[str, float]] = []
    clock_s = 0.0
    for mode in modes:
        wobble_us = {2: 500.0, 3: mode3_wobble_us}.get(mode, 0.0)
        error_us = 0.0
        for tick in range(LOOP_TICKS_PER_MODE):
            late = tick % 20 == 0 and tick > 0
            work_us = 4000.0 + (25_000.0 if tick % 20 == 19 else 0.0)
            if mode == 0:
                gap_us = LOOP_PERIOD_US + (0.0 if delay_runs_on_time else work_us + 1000.0)
            elif mode == 1:
                gap_us = LOOP_PERIOD_US + (10_000.0 if late and not mode1_keeps_up else 0.0)
            else:
                target_us = (10_000.0 if late else 0.0) + (wobble_us if tick % 2 else -wobble_us)
                target_us += mode2_drift_us * tick if mode == 2 else 0.0
                gap_us = LOOP_PERIOD_US + target_us - error_us
            error_us = error_us + gap_us - LOOP_PERIOD_US
            clock_s += gap_us * host_scale / 1e6
            times_s.append(clock_s)
            rows.append({"mode": float(mode), "dt_us": gap_us, "err_us": error_us, "work_us": work_us})
    return times_s, rows


def test_fixed_rate_loop_replay_accepts_a_good_run(tmp_path: Path) -> None:
    module = _load_sample("01_arduino/05_fixed_rate_loop")
    good = tmp_path / "good.csv"
    good.write_text(format_csv(*_loop_run()))
    assert module.run(good) == 0
    assert module.run(good, rate_hz=40.0) == 1  # The sketch asked for 50 Hz, not 40.
    two_modes = tmp_path / "two_modes.csv"
    two_modes.write_text(format_csv(*_loop_run(modes=(2, 3))))
    assert module.run(two_modes) == 0


def test_fixed_rate_loop_replay_rejects_runs_that_contradict_the_model(tmp_path: Path) -> None:
    module = _load_sample("01_arduino/05_fixed_rate_loop")

    def write(name: str, times_s: list[float], rows: list[dict[str, float]]) -> Path:
        path = tmp_path / name
        path.write_text(format_csv(times_s, rows))
        return path

    assert module.run(write("fast_delay.csv", *_loop_run(delay_runs_on_time=True))) == 1  # delay() must lose time.
    assert module.run(write("no_drift_1.csv", *_loop_run(mode1_keeps_up=True))) == 1  # last = now must lose time.
    assert module.run(write("drift_2.csv", *_loop_run(mode2_drift_us=50.0))) == 1  # next += period must not.
    assert module.run(write("micros_noisy.csv", *_loop_run(mode3_wobble_us=3000.0))) == 1  # Steadier than millis.
    assert module.run(write("host_disagrees.csv", *_loop_run(host_scale=1.1))) == 1  # Host and board differ 10 percent.
    times_s, rows = _loop_run()
    assert module.run(write("one_mode.csv", times_s[:250], rows[:250])) == 1
    assert module.run(write("short_stretches.csv", times_s[:8] + times_s[250:258], rows[:8] + rows[250:258])) == 1
    no_work = [{k: v for k, v in row.items() if k != "work_us"} for row in rows]
    assert module.run(write("no_work.csv", times_s, no_work)) == 1
    rows[5]["mode"] = 7.0
    assert module.run(write("bad_mode.csv", times_s, rows)) == 1
    non_ascii = tmp_path / "non_ascii.csv"
    non_ascii.write_bytes(b"host_s,mode\n0,\xff\n1,2\n")
    assert module.run(non_ascii) == 1


def test_fixed_rate_loop_replay_judges_every_pass_and_rejects_a_stretch_with_no_host_time(tmp_path: Path) -> None:
    module = _load_sample("01_arduino/05_fixed_rate_loop")
    noisy_times, noisy_rows = _loop_run(modes=(2, 3), mode3_wobble_us=3000.0)
    good_times, good_rows = _loop_run(modes=(2, 3))
    shifted = [t + noisy_times[-1] + 0.02 for t in good_times]
    both = tmp_path / "both.csv"
    both.write_text(format_csv(noisy_times + shifted, noisy_rows + good_rows))
    assert module.run(both) == 1  # The later good pass must not hide the first noisy one.
    flat = tmp_path / "flat.csv"
    times_s, rows = _loop_run()
    times_s[250:500] = [times_s[250]] * 250  # The host clock stands still for the whole second stretch.
    flat.write_text(format_csv(times_s, rows))
    assert module.run(flat) == 1
    times_s, rows = _loop_run()
    for row in rows[250:500]:
        row["dt_us"] = 0.0  # A stretch whose gaps average zero cannot give a rate.
    zero_gaps = tmp_path / "zero_gaps.csv"
    zero_gaps.write_text(format_csv(times_s, rows))
    assert module.run(zero_gaps) == 1


def test_fixed_rate_loop_replay_reports_usage_errors_with_exit_2(tmp_path: Path) -> None:
    module = _load_sample("01_arduino/05_fixed_rate_loop")
    good = tmp_path / "good.csv"
    good.write_text(format_csv(*_loop_run()))
    assert module.run(tmp_path / "missing.csv") == 2
    assert module.run(good, rate_hz=0.0) == 2
    assert module.run(good, rate_hz=float("nan")) == 2


ESTOP_EVENTS = (
    ("estop", 500, 1500),  # Pressed, then released: the stop stays.
    ("reset", 600, 700),  # Reset with the estop open: no effect.
    ("reset", 2000, 2400),  # Held 400 ms with the estop closed: too short.
    ("reset", 3000, 4100),  # Held more than 1 s: clears.
)


def _estop_run(
    events: tuple[tuple[str, int, int], ...] = ESTOP_EVENTS,
    board_hold_ms: float = 1000.0,
    pulse_at_ms: int | None = None,
    total_ms: int = 6000,
    hold_from_trip_tick: bool = False,
):
    """A 50 Hz session of the 06_estop_lcd sketch: the board's state is `StopLatch` fed the inputs, so a run with
    `board_hold_ms` other than 1000 is a board that does not follow the rule."""

    latch = StopLatch(board_hold_ms, hold_from_trip_tick=hold_from_trip_tick)
    stops = 0
    times_s: list[float] = []
    rows: list[dict[str, float]] = []
    for tick in range(total_ms // 20):
        now_ms = tick * 20
        estop = any(kind == "estop" and start <= now_ms < stop for kind, start, stop in events)
        reset = any(kind == "reset" and start <= now_ms < stop for kind, start, stop in events)
        trips = 1 if pulse_at_ms == now_ms else 0
        was_latched = latch.latched
        state = latch.update(now_ms, estop, reset, trips)
        if state and not was_latched:
            stops += 1
        times_s.append(tick * 0.02)
        rows.append(
            {
                "t_ms": float(now_ms),
                "state": float(state),
                "estop": float(estop),
                "reset": float(reset),
                "stops": float(stops),
                "lcd_us": 31200.0,
                "lcd_addr": 39.0,
            }
        )
    return times_s, rows


def test_estop_replay_accepts_a_good_session(tmp_path: Path) -> None:
    module = _load_sample("01_arduino/06_estop_lcd")
    good = tmp_path / "good.csv"
    good.write_text(format_csv(*_estop_run()))
    assert module.run(good) == 0
    assert module.run(good, hold_ms=1000.0) == 0
    pulse = tmp_path / "pulse.csv"  # A trip shorter than a sample is seen only through the stops count.
    events = (("reset", 2000, 2400), ("reset", 3000, 4100))
    pulse.write_text(format_csv(*_estop_run(events=events, pulse_at_ms=500)))
    assert module.run(pulse) == 1  # It latched and cleared, but never showed a release that did not clear.


def test_estop_replay_measures_a_hold_from_the_trip_and_accepts_either_trip_tick(tmp_path: Path) -> None:
    module = _load_sample("01_arduino/06_estop_lcd")
    # Reset is already held, armed, when a trip too short to see lands at 8000 ms. The hold starts after the trip: it
    # must not be counted back into the armed rows (that would read as a 2 s hold).
    events = (*ESTOP_EVENTS, ("reset", 7000, 10500))
    for hold_from_trip_tick in (False, True):  # The board may have looked at its inputs before or after the trip.
        path = tmp_path / f"trip_{hold_from_trip_tick}.csv"
        path.write_text(
            format_csv(
                *_estop_run(events, pulse_at_ms=8000, total_ms=12000, hold_from_trip_tick=hold_from_trip_tick),
            )
        )
        assert module.run(path) == 0


def test_estop_replay_does_not_mix_the_two_trip_tick_readings(tmp_path: Path) -> None:
    module = _load_sample("01_arduino/06_estop_lcd")
    # An unseen trip at 8000 ms with reset held until 9010 ms. Read one way the stop clears at 9000 ms, the other way
    # it never clears. A board that is STOP at 9000 ms and ARMED at 9020 ms matches neither reading on its own, only a
    # mix of them, and reset was already up at 9020 ms.
    events = (*ESTOP_EVENTS, ("reset", 7000, 9010))
    times_s, rows = _estop_run(events, pulse_at_ms=8000, total_ms=12000)
    for row in rows:
        if row["t_ms"] >= 9020:
            row["state"] = 0.0
    mixed = tmp_path / "mixed.csv"
    mixed.write_text(format_csv(times_s, rows))
    assert module.run(mixed) == 1


def test_estop_replay_rejects_a_file_with_fewer_than_two_lines(tmp_path: Path) -> None:
    module = _load_sample("01_arduino/06_estop_lcd")
    times_s, rows = _estop_run()
    one = tmp_path / "one_line.csv"
    one.write_text(format_csv(times_s[:1], rows[:1]))
    assert module.run(one) == 1


def test_estop_replay_rejects_boards_that_break_the_rule(tmp_path: Path) -> None:
    module = _load_sample("01_arduino/06_estop_lcd")

    def write(name: str, times_s: list[float], rows: list[dict[str, float]]) -> Path:
        path = tmp_path / name
        path.write_text(format_csv(times_s, rows))
        return path

    assert module.run(write("short_hold.csv", *_estop_run(board_hold_ms=300.0))) == 1  # Clears a 400 ms hold.
    assert module.run(write("long_hold.csv", *_estop_run(board_hold_ms=2000.0))) == 1  # Never clears at 1 s.
    assert module.run(write("good.csv", *_estop_run()), hold_ms=500.0) == 1  # The rule at 500 ms clears sooner.
    times_s, rows = _estop_run()
    rows[30]["state"] = 0.0  # One line where the latch is not there.
    assert module.run(write("one_bad_line.csv", times_s, rows)) == 1
    only_estop = (("estop", 500, 1500),)
    assert module.run(write("never_cleared.csv", *_estop_run(events=only_estop))) == 1
    no_short = (("estop", 500, 1500), ("reset", 3000, 4100))
    assert module.run(write("no_short_reset.csv", *_estop_run(events=no_short))) == 1
    assert module.run(write("no_trip.csv", *_estop_run(events=()))) == 1


def test_estop_replay_rejects_bad_files(tmp_path: Path) -> None:
    module = _load_sample("01_arduino/06_estop_lcd")

    def write(name: str, times_s: list[float], rows: list[dict[str, float]]) -> Path:
        path = tmp_path / name
        path.write_text(format_csv(times_s, rows))
        return path

    times_s, rows = _estop_run()
    assert module.run(write("no_stops.csv", times_s, [{k: v for k, v in r.items() if k != "stops"} for r in rows])) == 1
    bad_state = [dict(r) for r in rows]
    bad_state[4]["state"] = 2.0
    assert module.run(write("bad_state.csv", times_s, bad_state)) == 1
    backwards = [dict(r) for r in rows]
    backwards[10]["t_ms"] = backwards[9]["t_ms"]
    assert module.run(write("time_stalls.csv", times_s, backwards)) == 1
    falling = [dict(r) for r in rows]
    for later in falling[40:]:
        later["stops"] = 0.0  # The trip count cannot go down.
    assert module.run(write("stops_fall.csv", times_s, falling)) == 1
    non_ascii = tmp_path / "non_ascii.csv"
    non_ascii.write_bytes(b"host_s,t_ms\n0,\xff\n1,2\n")
    assert module.run(non_ascii) == 1


def test_estop_replay_reports_usage_errors_with_exit_2(tmp_path: Path) -> None:
    module = _load_sample("01_arduino/06_estop_lcd")
    good = tmp_path / "good.csv"
    good.write_text(format_csv(*_estop_run()))
    assert module.run(tmp_path / "missing.csv") == 2
    assert module.run(good, hold_ms=0.0) == 2
    assert module.run(good, hold_ms=float("nan")) == 2


def _servo_run(
    estop: tuple[int, int] = (1500, 2500),
    reset: tuple[tuple[int, int], ...] = ((3000, 4200),),
    knob: tuple[tuple[int, int], ...] = ((0, 200), (1000, 900), (2800, 1000), (5000, 300)),
    total_ms: int = 7000,
    max_step_us: int = 36,
):
    """A 50 Hz session of the 07_servo sketch. `knob` is (from_ms, counts) steps. The estop opens once, while the
    servo is still moving toward the knob."""

    latch = StopLatch()
    stops = edges = 0
    command = target_us_from_counts(knob[0][1])
    times_s: list[float] = []
    rows: list[dict[str, float]] = []
    was_open = False
    for tick in range(total_ms // 20):
        now_ms = tick * 20
        pot = [counts for start, counts in knob if start <= now_ms][-1]
        is_open = estop[0] <= now_ms < estop[1]
        held = any(start <= now_ms < stop for start, stop in reset)
        trips = 1 if is_open and not was_open else 0
        was_open = is_open
        edges += trips
        was_latched = latch.latched
        state = latch.update(now_ms, is_open, held, trips)
        stops += state and not was_latched
        if not state:
            command = slew_us(command, target_us_from_counts(pot), max_step_us)
        moving = bool(rows) and rows[-1]["us"] != command
        times_s.append(tick * 0.02)
        rows.append(
            {
                "t": float(now_ms),
                "st": float(state),
                "es": float(is_open),
                "rs": float(held),
                "n": float(stops),
                "ed": float(edges),
                "pot": float(pot),
                "us": float(command),
                "on": float(not state),
                "lo": 470.0 if moving else 505.0,
                "av": 510.0,
            }
        )
    return times_s, rows


def test_servo_replay_accepts_a_good_session_and_reports_the_dip(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    module = _load_sample("01_arduino/07_servo")
    good = tmp_path / "good.csv"
    good.write_text(format_csv(*_servo_run(estop=(1100, 2500))))
    assert module.run(good) == 0
    out = capsys.readouterr().out
    assert "STOP   while moving" in out
    assert "us away" in out  # The knob moved on while stopped, and the pulse still resumed from where it was.
    assert "a dip of 391 mV" in out  # (510 - 470) counts at 5 V behind a divider by two.
    fast = tmp_path / "fast.csv"
    fast.write_text(format_csv(*_servo_run(estop=(1040, 2500), max_step_us=100)))
    assert module.run(fast, max_step_us=100) == 0
    assert module.run(fast) == 1  # The default 36 us rule does not allow 100 us steps.


def test_servo_supply_report_uses_whole_windows_and_a_steady_rest(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    module = _load_sample("01_arduino/07_servo")
    times_s, rows = _servo_run(estop=(1100, 2500))
    cut = [i for i in range(1, len(rows)) if rows[i - 1]["on"] != rows[i]["on"]]
    for i in cut:
        rows[i]["lo"] = 100.0  # Windows that a stop or a re-arm cut in two: not counted.
    path = tmp_path / "cut.csv"
    path.write_text(format_csv(times_s, rows))
    assert len(cut) == 2
    assert module.run(path) == 0
    assert "a dip of 391 mV" in capsys.readouterr().out

    # A command that leaves and comes back inside half a second is not rest, so its mean is not counted.
    steady = [{"on": 1.0, "us": 1500.0, "av": 500.0, "lo": 500.0, "t": i * 20.0} for i in range(60)]
    steady[40].update(us=1536.0, av=100.0)
    module._supply_report(steady, 5.0)
    assert "4.89 V at rest" in capsys.readouterr().out


def test_servo_replay_accepts_a_recording_that_begins_latched(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    module = _load_sample("01_arduino/07_servo")
    times_s, rows = _servo_run(estop=(1100, 2500))
    path = tmp_path / "late_start.csv"
    path.write_text(format_csv(times_s[130:], rows[130:]))  # From 2600 ms: latched, the estop already released.
    assert module.run(path) == 1  # It never showed a stop while moving.
    assert "matches the stop rule on all" in capsys.readouterr().out


def test_servo_replay_rejects_boards_that_break_the_rules(tmp_path: Path) -> None:
    module = _load_sample("01_arduino/07_servo")

    def check(name: str, times_s: list[float], rows: list[dict[str, float]]) -> int:
        path = tmp_path / name
        path.write_text(format_csv(times_s, rows))
        return module.run(path)

    def session():
        return _servo_run(estop=(1100, 2500))

    times_s, rows = session()
    for row in rows:
        if row["st"] == 1:
            row["on"] = 1.0  # Pulses that keep coming through a stop.
    assert check("pulses_in_stop.csv", times_s, rows) == 1
    times_s, rows = session()
    first_armed_again = next(i for i in range(1, len(rows)) if rows[i - 1]["st"] == 1 and rows[i]["st"] == 0)
    rows[first_armed_again]["us"] = float(target_us_from_counts(int(rows[first_armed_again]["pot"])))  # A jump.
    assert check("jump_on_rearm.csv", times_s, rows) == 1
    times_s, rows = session()
    rows[100]["st"] = 0.0
    rows[100]["on"] = 1.0
    assert check("armed_during_stop.csv", times_s, rows) == 1
    times_s, rows = session()
    rows[10]["us"] = 2400.0
    assert check("out_of_range.csv", times_s, rows) == 1


def test_servo_replay_requires_each_case_and_good_files(tmp_path: Path) -> None:
    module = _load_sample("01_arduino/07_servo")

    def check(name: str, times_s: list[float], rows: list[dict[str, float]]) -> int:
        path = tmp_path / name
        path.write_text(format_csv(times_s, rows))
        return module.run(path)

    assert check("stop_at_rest.csv", *_servo_run(estop=(2000, 2500))) == 1  # The command had arrived.
    assert check("never_rearmed.csv", *_servo_run(estop=(1100, 2500), reset=())) == 1
    one_way = ((0, 200), (1000, 900))
    assert check("only_rising.csv", *_servo_run(estop=(1100, 2500), knob=one_way)) == 1
    times_s, rows = _servo_run(estop=(1100, 2500))
    assert check("one_line.csv", times_s[:1], rows[:1]) == 1
    assert check("no_ed.csv", times_s, [{k: v for k, v in r.items() if k != "ed"} for r in rows]) == 1
    for label, value in (("on", 2.0), ("pot", 2000.0), ("lo", 900.0), ("t", 0.0)):
        bad = [dict(r) for r in rows]
        bad[5][label] = value
        assert check(f"bad_{label}.csv", times_s, bad) == 1
    good = tmp_path / "good.csv"
    good.write_text(format_csv(times_s, rows))
    assert module.run(tmp_path / "missing.csv") == 2
    assert module.run(good, ref_v=0.0) == 2
    assert module.run(good, hold_ms=0.0) == 2
    assert module.run(good, max_step_us=0) == 2


def _motor_run(
    presses: tuple[tuple[int, int], ...] = ((500, 700), (8000, 8200)),
    estop: tuple[int, int] = (4000, 5000),
    reset: tuple[tuple[int, int], ...] = ((5200, 6400),),
    total_ms: int = 14000,
    phase_ms: int = 1500,
    skip_brake: bool = False,
):
    """A 50 Hz session of the 08_dc_motor_hbridge sketch. `presses` are the D4 intervals and `estop` opens once.
    By default the first run is stopped in the middle of reverse, a reset re-arms, and a second press starts again."""

    forward, brake_a, reverse, brake_b, idle, stopped = range(6)
    pins = {forward: (1, 0), brake_a: (1, 1), reverse: (0, 1), brake_b: (1, 1), idle: (0, 0)}
    next_phase = {forward: reverse, reverse: brake_b, brake_b: forward} if skip_brake else None
    latch = StopLatch()
    phase, phase_start, pwm, edges = idle, 0, 0, 0
    was_latched = was_open = was_start = False
    times_s: list[float] = []
    rows: list[dict[str, float]] = []
    for tick in range(total_ms // 20):
        now_ms = tick * 20
        is_open = estop[0] <= now_ms < estop[1]
        held = any(start <= now_ms < stop for start, stop in reset)
        start_held = any(start <= now_ms < stop for start, stop in presses)
        start_edge = start_held and not was_start
        was_start = start_held
        trips = 1 if is_open and not was_open else 0
        was_open = is_open
        edges += trips
        latched = latch.update(now_ms, is_open, held, trips)
        if latched:
            phase, pwm = idle, 0
        else:
            if phase == idle:
                if start_edge and not was_latched:
                    phase, phase_start, pwm = forward, now_ms, 0
            elif now_ms - phase_start >= phase_ms:
                phase = next_phase[phase] if next_phase and phase in next_phase else (phase + 1) % 4
                phase_start, pwm = now_ms, 0
            if phase in (forward, reverse):
                pwm = ramp_pwm(pwm, 160)
            elif phase in (brake_a, brake_b):
                pwm = 255
            else:
                pwm = 0
        was_latched = latched
        in1, in2 = (0, 0) if latched else pins[phase]
        average = 600 if pwm else 614
        times_s.append(tick * 0.02)
        rows.append(
            {
                "t": float(now_ms),
                "st": float(latched),
                "es": float(is_open),
                "rs": float(held),
                "ed": float(edges),
                "ph": float(stopped if latched else phase),
                "d1": float(in1),
                "d2": float(in2),
                "en": float(pwm),
                "bt": float(start_held),
                "lo": float(560 if pwm else 614),
                "av": float(average),
            }
        )
    return times_s, rows


def test_motor_replay_accepts_a_good_session_and_reports_the_supply(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    module = _load_sample("01_arduino/08_dc_motor_hbridge")
    good = tmp_path / "good.csv"
    good.write_text(format_csv(*_motor_run()))
    assert module.run(good) == 0
    out = capsys.readouterr().out
    assert out.count("START") == 2
    assert "STOP   from reverse at duty 160" in out
    assert "ARMED  idle, the motor stays released" in out
    assert "6.00 V at idle" in out
    assert "forward" in out and "a dip of 528 mV against idle" in out  # 614 against 560 counts, behind a divider by 2.
    fast = tmp_path / "fast.csv"
    fast.write_text(
        format_csv(
            *_motor_run(
                presses=((500, 700), (7000, 7200)),
                estop=(3000, 4000),
                reset=((4200, 5400),),
                total_ms=12000,
                phase_ms=1000,
            )
        )
    )
    assert module.run(fast, phase_ms=1000.0) == 0
    assert module.run(fast) == 1  # The default 1500 ms phase does not allow 1000 ms.


def test_motor_replay_ignores_a_press_during_a_stop_and_on_the_re_arm_tick(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    module = _load_sample("01_arduino/08_dc_motor_hbridge")
    path = tmp_path / "pressed_in_stop.csv"
    presses = ((500, 700), (5300, 5400), (6200, 6400), (8000, 8200))  # While stopped, on the re-arm tick, and a start.
    path.write_text(format_csv(*_motor_run(presses=presses)))
    assert module.run(path) == 0
    assert capsys.readouterr().out.count("START") == 2  # Neither press moved the motor.


def test_motor_replay_rejects_boards_that_break_the_rules(tmp_path: Path) -> None:
    module = _load_sample("01_arduino/08_dc_motor_hbridge")

    def check(name: str, times_s: list[float], rows: list[dict[str, float]]) -> int:
        path = tmp_path / name
        path.write_text(format_csv(times_s, rows))
        return module.run(path)

    def first(rows: list[dict[str, float]], phase: float, after: float | None = None) -> int:
        return next(
            i for i in range(1, len(rows)) if rows[i]["ph"] == phase and (after is None or rows[i - 1]["ph"] == after)
        )

    assert check("direct_reversal.csv", *_motor_run(skip_brake=True)) == 1
    times_s, rows = _motor_run()
    rows[first(rows, 4) + 10].update(en=100.0)  # The driver on while idle.
    assert check("motion_in_idle.csv", times_s, rows) == 1
    times_s, rows = _motor_run()
    rows[first(rows, 0, after=4)]["bt"] = 0.0  # A run with no D4 press behind it.
    assert check("start_without_press.csv", times_s, rows) == 1
    times_s, rows = _motor_run()
    rows[first(rows, 0) + 5]["en"] += 3  # Off the ramp.
    assert check("off_the_ramp.csv", times_s, rows) == 1
    times_s, rows = _motor_run()
    rows[first(rows, 5) + 3].update(d1=1.0, en=100.0)  # Driving through a stop.
    assert check("motion_in_stop.csv", times_s, rows) == 1
    times_s, rows = _motor_run()
    rows[first(rows, 1)]["en"] = 200.0  # A brake with the enable not fully on.
    assert check("weak_brake.csv", times_s, rows) == 1
    times_s, rows = _motor_run()
    rows[first(rows, 5)]["st"] = 0.0  # The state says armed while the phase says stopped.
    assert check("state_phase_mismatch.csv", times_s, rows) == 1


def test_motor_replay_requires_each_case_and_good_files(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    module = _load_sample("01_arduino/08_dc_motor_hbridge")

    def check(name: str, times_s: list[float], rows: list[dict[str, float]]) -> int:
        path = tmp_path / name
        path.write_text(format_csv(times_s, rows))
        return module.run(path)

    assert check("stop_while_braking.csv", *_motor_run(estop=(2500, 3000), reset=((3200, 4400),))) == 1
    assert "a stop while the motor was running" in capsys.readouterr().out
    assert check("never_rearmed.csv", *_motor_run(reset=())) == 1
    assert check("one_start.csv", *_motor_run(presses=((500, 700),))) == 1
    assert "a start after a stop" in capsys.readouterr().out
    assert check("only_forward.csv", *_motor_run(estop=(1000, 1100), total_ms=1200)) == 1
    times_s, rows = _motor_run()
    assert check("one_line.csv", times_s[:1], rows[:1]) == 1
    assert check("no_bt.csv", times_s, [{k: v for k, v in r.items() if k != "bt"} for r in rows]) == 1
    for label, value in (("d1", 2.0), ("ph", 7.0), ("en", 300.0), ("lo", 1000.0), ("t", 0.0), ("ed", -1.0)):
        bad = [dict(r) for r in rows]
        bad[5][label] = value
        assert check(f"bad_{label}.csv", times_s, bad) == 1
    good = tmp_path / "good.csv"
    good.write_text(format_csv(times_s, rows))
    assert module.run(tmp_path / "missing.csv") == 2
    assert module.run(good, ref_v=0.0) == 2
    assert module.run(good, hold_ms=0.0) == 2
    assert module.run(good, phase_ms=0.0) == 2
    assert module.run(good, ramp_step=0) == 2
    assert module.run(good, run_pwm=300) == 2


RANGE_MARKS_MM = (100, 250, 400, 600, 800, 250)


def _range_run(
    marks_mm: tuple[int, ...] = RANGE_MARKS_MM,
    hold_ms: int = 3000,
    move_ms: int = 500,
    spikes_ms: tuple[int, ...] = (1500, 5000, 8500),
    silent_ms: tuple[int, int] = (21500, 23500),
    total_ms: int = 24000,
):
    """A 16 Hz session of the 09_ultrasonic sketch: the target holds each mark for `hold_ms` and moves to the next in
    `move_ms`. Sound at 343 m/s, a 20 us module offset, a few microseconds of noise, one spike at each of `spikes_ms`,
    and no echo at all in `silent_ms`. The LEDs follow the sketch's band."""

    knots: list[tuple[float, float]] = []
    for k, mark in enumerate(marks_mm):
        knots += [(k * (hold_ms + move_ms), mark), (k * (hold_ms + move_ms) + hold_ms, mark)]
    noise = (0, 3, -2, 1, -1, 2)
    ring = [0] * 5
    near = True
    times_s: list[float] = []
    rows: list[dict[str, float]] = []
    for tick in range(int(total_ms / 62.5)):
        now_ms = int(tick * 62.5)
        if now_ms >= knots[-1][0]:
            distance = knots[-1][1]
        else:
            (t0, d0), (t1, d1) = next((a, b) for a, b in zip(knots, knots[1:], strict=False) if a[0] <= now_ms <= b[0])
            distance = d0 + (d1 - d0) * (now_ms - t0) / (t1 - t0)
        echo = round(distance * 2000 / 343 + 20) + noise[tick % len(noise)]
        if any(spike <= now_ms < spike + 62 for spike in spikes_ms):
            echo += 700  # A late echo from something else in the room.
        if silent_ms[0] <= now_ms < silent_ms[1]:
            echo = 0
        ring[tick % 5] = echo
        median = median_of_valid(ring)
        near = obstacle_near(near, median)
        times_s.append(tick * 0.0625)
        rows.append(
            {
                "t": float(now_ms),
                "us": float(echo),
                "md": float(median),
                "mm": float(board_mm(median)),
                "rd": float(near),
                "gn": float(not near),
            }
        )
    return times_s, rows


def test_range_replay_accepts_a_good_session_and_reports_the_fit(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    module = _load_sample("01_arduino/09_ultrasonic")
    good = tmp_path / "good.csv"
    good.write_text(format_csv(*_range_run()))
    assert module.run(good) == 0
    out = capsys.readouterr().out
    for rule in ("median filter", "mm rule", "LED band"):
        assert f"the log keeps the {rule}" in out
    assert "fit: sound at 343.0 m/s and an offset of +21 us" in out  # 20 us, and the noise pattern's mean of 0.5.
    assert "crossed halfway 2, 2, 2, 2, 2 ticks after the raw reading" in out  # The median of 5 lags 2 pings.
    assert "red to green once, at 309 mm" in out and "green to red once, at no reading" in out
    rows_250 = [line for line in out.splitlines() if line.strip().startswith("250 mm")]
    assert [line.split()[-1] for line in rows_250] == ["red", "green"]  # Same distance, from near and from far.
    assert module.run(good, temp_c=30.0) == 0  # The temperature changes the comparison, not the verdict.
    capsys.readouterr()
    backwards = (80.0, 60.0, 40.0, 25.0, 10.0, 60.0)  # Farther marks with shorter echoes: no line can fit them.
    assert module.run(good, marks_cm=backwards) == 0  # The fit is a report: its failure does not fail the session.
    assert "fit: not available (the echo time must grow with distance" in capsys.readouterr().out


def test_range_replay_rejects_a_board_that_breaks_the_filter_the_arithmetic_or_the_leds(tmp_path: Path) -> None:
    module = _load_sample("01_arduino/09_ultrasonic")

    def check(name: str, times_s: list[float], rows: list[dict[str, float]]) -> int:
        path = tmp_path / name
        path.write_text(format_csv(times_s, rows))
        return module.run(path)

    times_s, rows = _range_run()
    rows[40]["md"] += 1  # Off by one microsecond, with mm still consistent with it: only the filter is wrong.
    rows[40]["mm"] = float(board_mm(int(rows[40]["md"])))
    assert check("off_by_one.csv", times_s, rows) == 1
    times_s, rows = _range_run(spikes_ms=())
    rows[20]["us"] += 700  # A spike that the board let through to md.
    rows[20]["md"] = rows[20]["us"]
    rows[20]["mm"] = float(board_mm(int(rows[20]["md"])))
    assert check("spike_through.csv", times_s, rows) == 1
    times_s, rows = _range_run()
    rows[50]["mm"] += 1  # Rounded up, not down.
    assert check("rounded_up.csv", times_s, rows) == 1
    times_s, rows = _range_run()
    green = next(i for i in range(1, len(rows)) if rows[i - 1]["rd"] == 0 and rows[i]["rd"] == 0)
    rows[green].update(rd=1.0, gn=0.0)  # Red with a clear reading above the band: a flicker.
    assert check("flicker.csv", times_s, rows) == 1
    times_s, rows = _range_run()
    silent = next(i for i, row in enumerate(rows) if row["md"] == 0 and i > 100)
    rows[silent].update(rd=0.0, gn=1.0)  # Green with no reading: not fail-safe.
    assert check("green_on_no_reading.csv", times_s, rows) == 1


def test_range_replay_needs_a_hold_per_mark_and_both_led_turns(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    module = _load_sample("01_arduino/09_ultrasonic")

    def check(name: str, times_s: list[float], rows: list[dict[str, float]], **options: object) -> int:
        path = tmp_path / name
        path.write_text(format_csv(times_s, rows))
        return module.run(path, **options)

    assert check("five_marks.csv", *_range_run(), marks_cm=(10.0, 25.0, 40.0, 60.0, 80.0)) == 1
    assert "found 6 holds for 5 marks" in capsys.readouterr().out
    assert check("short_holds.csv", *_range_run(hold_ms=1500)) == 1
    assert "found 1 hold for 6 marks: 253 mm at 10.1 s" in capsys.readouterr().out  # Only the last, which never ends.
    assert check("still_target.csv", *_range_run(marks_mm=(400,) * 6)) == 1
    assert "found 1 hold for 6 marks" in capsys.readouterr().out
    assert check("no_silence.csv", *_range_run(silent_ms=(30000, 30000))) == 1
    assert "the session never showed the LEDs turn from green to red" in capsys.readouterr().out
    assert check("silent_mark.csv", *_range_run(silent_ms=(17500, 21000), total_ms=21000)) == 1
    assert "found 5 holds for 6 marks" in capsys.readouterr().out


def test_range_replay_rejects_bad_files_and_options(tmp_path: Path) -> None:
    module = _load_sample("01_arduino/09_ultrasonic")
    times_s, rows = _range_run()
    for label, value in (("rd", 2.0), ("gn", 1.0), ("us", -1.0), ("md", 30001.0), ("mm", 1.5), ("t", 0.0)):
        bad = [dict(r) for r in rows]
        bad[5][label] = value
        path = tmp_path / f"bad_{label}.csv"
        path.write_text(format_csv(times_s, bad))
        assert module.run(path) == 1
    no_gn = tmp_path / "no_gn.csv"
    no_gn.write_text(format_csv(times_s, [{k: v for k, v in r.items() if k != "gn"} for r in rows]))
    assert module.run(no_gn) == 1
    short = tmp_path / "short.csv"
    short.write_text(format_csv(times_s[:3], rows[:3]))
    assert module.run(short) == 1
    good = tmp_path / "good.csv"
    good.write_text(format_csv(times_s, rows))
    assert module.run(tmp_path / "missing.csv") == 2
    assert module.run(good, temp_c=100.0) == 2
    assert module.run(good, window=2) == 2
    assert module.run(good, marks_cm=(10.0, 10.0)) == 2
    assert module.run(good, marks_cm=(10.0, -5.0)) == 2
    assert module._marks("10,20.5") == (10.0, 20.5)
    with pytest.raises(argparse.ArgumentTypeError):
        module._marks("10,a")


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
