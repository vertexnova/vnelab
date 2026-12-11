# ----------------------------------------------------------------------
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
# ----------------------------------------------------------------------

"""Checks on a run of telemetry and on hardware, and vnelab-diagnose picking the right ones for its target."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from vertexnova.lab import cli
from vertexnova.lab.diagnostics import BAD_LINES_FAIL, STALL_FACTOR, Check, Level, check_run, diagnose
from vertexnova.lab.hardware import Hardware
from vertexnova.lab.telemetry import Run, load_csv

ROOT = Path(__file__).resolve().parents[1]
SAMPLE_RUNS = sorted((ROOT / "samples").glob("*/*/data/run.csv"))


def _board(clock_ms: list[float], **extra: list[float]) -> Run:
    """A run from a board that sends t_ms, received by the host 20 ms apart."""

    rows = [{"t_ms": ms, **{label: values[i] for label, values in extra.items()}} for i, ms in enumerate(clock_ms)]
    return Run([0.02 * i for i in range(len(rows))], rows)


def _by_name(checks: list[Check]) -> dict[str, Check]:
    return {check.name: check for check in checks}


def test_a_steady_board_is_all_ok() -> None:
    checks = check_run(_board([1000 + 20 * i for i in range(50)], v=[float(i % 7) for i in range(50)]))
    assert [check.name for check in checks] == ["lines", "bad_lines", "clock", "resets", "rate", "stalls", "constant"]
    assert all(check.level is Level.OK for check in checks)
    assert _by_name(checks)["rate"].detail == "50.0 lines/s, one every 20.0 ms (board clock t_ms)"


def test_without_a_board_clock_it_warns_and_times_by_the_host() -> None:
    checks = _by_name(check_run(Run([0.0, 0.1, 0.2, 0.3], [{"v": 1.0}, {"v": 2.0}, {"v": 3.0}, {"v": 4.0}])))
    assert checks["clock"].level is Level.WARN
    assert "resets" not in checks
    assert checks["rate"].detail == "10.0 lines/s, one every 100.0 ms (host time)"


def test_fewer_than_two_lines_fails_and_stops_there() -> None:
    checks = check_run(Run([0.0], [{"t_ms": 5.0}]))
    assert [(check.name, check.level) for check in checks] == [("lines", Level.FAIL), ("bad_lines", Level.OK)]


@pytest.mark.parametrize(("bad", "good", "level"), [(1, 99, Level.WARN), (2, 98, Level.FAIL)])
def test_bad_lines_warn_up_to_one_percent_and_fail_above(bad: int, good: int, level: Level) -> None:
    run = _board([20.0 * i for i in range(good)])
    run = Run(run.times_s, run.rows, bad_lines=bad, bad_examples=("zz",))
    assert BAD_LINES_FAIL == 0.01
    assert _by_name(check_run(run))["bad_lines"].level is level


@pytest.mark.parametrize(
    ("example", "hint"),
    [
        ("\x00\xff\xfe", "check the baud rate"),
        ("debug:1", "a debug print, or a second program"),
        ("motor started", "break the format"),
    ],
)
def test_bad_lines_name_the_likely_cause(example: str, hint: str) -> None:
    run = _board([20.0 * i for i in range(10)])
    detail = _by_name(check_run(Run(run.times_s, run.rows, 1, (example,))))["bad_lines"].detail
    assert hint in detail
    assert repr(example) in detail


def test_a_run_read_from_a_csv_warns_that_bad_lines_were_not_recorded() -> None:
    run = load_csv("host_s,t_ms,v\n0,0,1\n0.02,20,2\n0.04,40,3\n")
    bad = _by_name(check_run(run))["bad_lines"]
    assert bad.level is Level.WARN
    assert "not recorded" in bad.detail


def test_clock_values_too_far_apart_fail_instead_of_crashing() -> None:
    checks = _by_name(check_run(_board([1e308, -1e308, 1e308])))
    assert checks["clock"].level is Level.FAIL
    assert "rate" not in checks


def test_a_board_clock_that_goes_back_is_a_reset_not_a_stall() -> None:
    checks = _by_name(check_run(_board([5000, 5020, 5040, 5060, 12, 32, 52, 72])))
    assert checks["resets"].level is Level.FAIL
    assert "first at host 0.1 s" in checks["resets"].detail
    assert checks["stalls"].level is Level.OK


def test_a_stall_is_an_interval_over_twice_the_usual() -> None:
    usual = [20.0 * i for i in range(20)]
    at_limit = [*usual, usual[-1] + 20 * STALL_FACTOR]
    over = [*usual, usual[-1] + 20 * STALL_FACTOR + 1, usual[-1] + 20 * STALL_FACTOR + 21]
    assert _by_name(check_run(_board(at_limit)))["stalls"].level is Level.OK
    stalls = _by_name(check_run(_board(over)))["stalls"]
    assert stalls.level is Level.WARN
    assert stalls.detail == "1 over 40 ms, worst 41 ms at 0.4 s"


def test_constant_lists_the_channels_that_never_changed_but_not_the_clock() -> None:
    run = _board([20.0 * i for i in range(5)], addr=[39.0] * 5, v=[1.0, 2.0, 1.0, 2.0, 1.0])
    constant = _by_name(check_run(run))["constant"]
    assert (constant.level, constant.detail) == (Level.OK, "never changed: addr=39")


def test_a_check_prints_as_one_line() -> None:
    assert str(Check("stalls", Level.WARN, "1 over 40 ms")) == "warn stalls: 1 over 40 ms"
    assert str(Check("resets", Level.FAIL, "t_ms went back")) == "FAIL resets: t_ms went back"
    assert not Check("x", Level.FAIL, "").ok
    assert Check("x", Level.WARN, "").ok


@pytest.mark.parametrize("csv", SAMPLE_RUNS, ids=lambda path: path.parent.parent.name)
def test_no_committed_run_fails(csv: Path) -> None:
    checks = check_run(load_csv(csv.read_text(encoding="ascii")))
    assert [check for check in checks if not check.ok] == []


def test_the_06_run_shows_its_lcd_stalls() -> None:
    run = load_csv((ROOT / "samples/01_arduino/06_estop_lcd/data/run.csv").read_text(encoding="ascii"))
    assert _by_name(check_run(run))["stalls"].level is Level.WARN


def _hardware(kind: str, **fields: Any) -> Hardware:
    return Hardware(name="h", kind=kind, angle_unit="deg", joints={}, cameras={}, **fields)


def test_a_value_not_measured_yet_warns() -> None:
    serial = _by_name(diagnose(_hardware("serial", port="sim", supply_nominal_v=5.0)))
    assert serial["supply"].level is Level.WARN
    assert "set supply_measured_v" in serial["supply"].detail
    assert _by_name(diagnose(_hardware("sim", port="sim")))["supply"].level is Level.OK
    assert _by_name(diagnose(_hardware("serial", port="sim")))["supply"].level is Level.WARN
    so101 = _by_name(diagnose(_hardware("so101", follower_port="sim", leader_port="sim")))
    assert so101["calibration"].level is Level.WARN


def test_diagnose_a_hardware_file(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main([str(ROOT / "configs" / "bench.yaml")]) == 0
    assert "ok   kind: sim" in capsys.readouterr().out


def test_diagnose_a_logged_run(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main([str(ROOT / "samples/01_arduino/06_estop_lcd/data/run.csv")]) == 0
    printed = capsys.readouterr().out
    assert "ok   rate: 50.0 lines/s, one every 20.0 ms (board clock t_ms)" in printed
    assert "warn stalls:" in printed


def test_diagnose_a_file_that_is_not_a_run(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    bad = tmp_path / "run.csv"
    bad.write_text("host_s,a\n0,oops\n", encoding="ascii")
    assert cli.main([str(bad)]) == 1
    assert "FAIL file: run.csv is not a good run: line 2" in capsys.readouterr().out


@pytest.mark.parametrize("name", ["missing.csv", "missing.yaml"])
def test_diagnose_exits_2_for_a_missing_file(name: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main([str(tmp_path / name)]) == 2
    assert capsys.readouterr().err.startswith("error: cannot read")


def test_diagnose_a_live_board(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    asked: list[tuple[str, float, int, float]] = []

    def read_board(port: str, seconds: float, baud: int, reset_wait_s: float) -> Run:
        asked.append((port, seconds, baud, reset_wait_s))
        return _board([5000, 5020, 5040, 12, 32])

    monkeypatch.setattr(cli, "read_board", read_board)
    assert cli.main(["/dev/fake", "--reset-wait", "0"]) == 1  # The board restarted while we listened.
    assert asked == [("/dev/fake", 3.0, 115200, 0.0)]
    assert "FAIL resets:" in capsys.readouterr().out


def test_diagnose_exits_2_when_the_board_cannot_be_read(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def read_board(port: str, seconds: float, baud: int, reset_wait_s: float) -> Run:
        raise RuntimeError("cannot open /dev/fake: busy")

    monkeypatch.setattr(cli, "read_board", read_board)
    assert cli.main(["/dev/fake"]) == 2
    assert "error: cannot open /dev/fake: busy" in capsys.readouterr().err
