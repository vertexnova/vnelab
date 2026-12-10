# ----------------------------------------------------------------------
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
# ----------------------------------------------------------------------

"""Telemetry parsing and statistics that the 02_serial_plot logger relies on."""

from __future__ import annotations

import logging
import math
from pathlib import Path

import pytest

from vertexnova.lab.telemetry import (
    BOARD_CLOCK,
    TIME_COLUMN,
    Run,
    channel_stats,
    collect,
    format_csv,
    format_line,
    load_csv,
    parse_line,
    rate_hz,
)

ROOT = Path(__file__).resolve().parents[1]
SAMPLE_RUNS = sorted((ROOT / "samples").glob("*/*/data/run.csv"))


def test_parses_a_normal_line() -> None:
    assert parse_line("sine:0.59,button:0,a1_v:2.51,vcc_v:4.88") == {
        "sine": 0.59,
        "button": 0.0,
        "a1_v": 2.51,
        "vcc_v": 4.88,
    }


def test_strips_the_line_ending() -> None:
    assert parse_line("a:1\r\n") == {"a": 1.0}
    assert parse_line("a:1\n") == {"a": 1.0}


def test_negative_signed_and_exponent_values() -> None:
    assert parse_line("a:-0.5,b:+2,c:1e-3,d:.5,e:3.") == {"a": -0.5, "b": 2.0, "c": 0.001, "d": 0.5, "e": 3.0}


@pytest.mark.parametrize(
    "line",
    [
        "",
        "   \r\n",
        "sine",  # no colon
        "sine:",  # no value
        ":1",  # no label
        "sine: 1",  # space after the colon
        "si ne:1",  # space in the label
        "123:1",  # label of only digits
        "a:1,,b:2",  # empty part
        "a:1,b",  # cut off mid-way
        "a:1,b:2.5.1",  # garbage value
        "a:nan",
        "a:inf",
        "a:1_0",
        "a:1,a:2",  # duplicate label
        "\x00\xff:\x80",  # wrong baud rate
        "a:\u0663",  # an Arabic-Indic digit: float() would accept it
        "\u00e9t\u00e9:1",  # a non-ASCII label
    ],
)
def test_rejects_bad_lines(line: str) -> None:
    with pytest.raises(ValueError):
        parse_line(line)


def test_rate_from_timestamps() -> None:
    assert rate_hz([0.0, 0.02, 0.04, 0.06, 0.08, 0.10]) == pytest.approx(50.0)


@pytest.mark.parametrize("times", [[], [1.0], [1.0, 1.0], [2.0, 1.0], [0.0, 2.0, 1.0, 3.0]])
def test_rate_needs_increasing_timestamps(times: list[float]) -> None:
    # The last case runs forward from first to last but goes backwards in the middle.
    with pytest.raises(ValueError):
        rate_hz(times)


def test_rate_allows_equal_neighbours() -> None:
    # Two lines can share a clock tick. Only going backwards is wrong.
    assert rate_hz([0.0, 0.0, 1.0]) == pytest.approx(2.0)


def test_channel_stats() -> None:
    stats = channel_stats([{"a": 1.0, "b": 0.0}, {"a": 3.0, "b": 1.0}])
    assert (stats["a"].minimum, stats["a"].maximum, stats["a"].mean) == (1.0, 3.0, 2.0)
    assert stats["b"].mean == 0.5


def test_channel_stats_rejects_empty_and_ragged_rows() -> None:
    with pytest.raises(ValueError):
        channel_stats([])
    with pytest.raises(ValueError):
        channel_stats([{"a": 1.0}, {"b": 1.0}])
    with pytest.raises(ValueError):
        channel_stats([{"a": 1.0}, {"a": 1.0, "b": 2.0}])


def test_load_csv() -> None:
    run = load_csv(f"{TIME_COLUMN},a,b\n0.0,1,2\n0.02,3,4\n")
    assert run.times_s == [0.0, 0.02]
    assert run.rows == [{"a": 1.0, "b": 2.0}, {"a": 3.0, "b": 4.0}]
    assert run.bad_lines is None  # A CSV keeps only the good lines.


@pytest.mark.parametrize(
    "text",
    [
        "",
        f"{TIME_COLUMN},a\n",
        "t,a\n0,1\n",
        f"{TIME_COLUMN}\n0\n",
        f"{TIME_COLUMN},a\n0,1,2\n",
        f"{TIME_COLUMN},a\n0,abc\n",
        f"{TIME_COLUMN},a\n0,nan\n",
        f"{TIME_COLUMN},a\ninf,1\n",
        f"{TIME_COLUMN},a,a\n0,1,2\n",  # duplicate channel
        f"{TIME_COLUMN},{TIME_COLUMN}\n0,1\n",  # the time column named twice
    ],
)
def test_load_csv_rejects_bad_files(text: str) -> None:
    with pytest.raises(ValueError):
        load_csv(text)


class _FakePort:
    """A scripted serial port: each readline advances a fake clock by `step_s`."""

    def __init__(self, lines: list[str], step_s: float = 0.02) -> None:
        self.lines = list(lines)
        self.now_s = 0.0
        self.step_s = step_s

    def clock(self) -> float:
        return self.now_s

    def readline(self) -> str | None:
        self.now_s += self.step_s
        return self.lines.pop(0) if self.lines else ""


def test_collect_drops_the_first_line_and_counts_bad_ones() -> None:
    port = _FakePort(["a:1,b:2\r\n", "a:1,b:2\r\n", "garbage\r\n", "a:3,b:4\r\n", "a:5\r\n", "a:6,b:7\r\n"])
    run = collect(port.readline, port.clock, seconds=0.1)
    assert [row["a"] for row in run.rows] == [1.0, 3.0, 6.0]
    assert run.bad_lines == 2  # the garbage line, and the line with different labels
    assert run.times_s[0] == 0.0
    assert run.times_s == sorted(run.times_s)


def test_collect_counts_a_line_cut_off_by_a_timeout_as_bad_and_skips_its_tail() -> None:
    # "a:1,b:4.8" has no newline: the read timed out mid-line, and "4.8" may be the start of "4.88".
    # Its tail "8\n" is not a line of its own either.
    port = _FakePort(["a:1\n", "a:1,b:4.8", "8\n", "a:1,b:2\n", "a:2,b:3\n"])
    run = collect(port.readline, port.clock, seconds=0.1)
    assert [row["b"] for row in run.rows] == [2.0, 3.0]
    assert run.bad_lines == 1


def test_collect_tail_that_looks_valid_cannot_set_the_labels() -> None:
    # The tail "z:3,w:4\n" parses on its own. It must not become the schema for the run.
    port = _FakePort(["a:1\n", "x:1,y:2", "z:3,w:4\n", "a:1,b:2\n", "a:2,b:3\n"])
    run = collect(port.readline, port.clock, seconds=0.1)
    assert [set(row) for row in run.rows] == [{"a", "b"}, {"a", "b"}]
    assert run.bad_lines == 1


def test_collect_cut_off_first_line_skips_its_tail_too() -> None:
    # The first read is a fragment. It is dropped without counting as bad, and so is its valid-looking tail.
    port = _FakePort(["sine:0.5,butt", "on:0,a1_v:1\n", "sine:0.6,button:1,a1_v:2\n", "sine:0.7,button:0,a1_v:3\n"])
    run = collect(port.readline, port.clock, seconds=0.1)
    assert [row["a1_v"] for row in run.rows] == [2.0, 3.0]
    assert run.bad_lines == 0


def test_collect_tail_can_be_cut_off_again() -> None:
    port = _FakePort(["a:1\n", "a:1,b", "b:", "2\n", "a:1,b:3\n", "a:1,b:4\n"])
    run = collect(port.readline, port.clock, seconds=0.1)
    assert [row["b"] for row in run.rows] == [3.0, 4.0]
    assert run.bad_lines == 1


def test_collect_blank_line_after_a_cut_off_one_ends_the_skip() -> None:
    # The line was cut just before its newline: the tail is only "\n", and the next line is good.
    port = _FakePort(["a:1\n", "a:1,b:2", "\n", "a:1,b:3\n", "a:1,b:4\n"])
    run = collect(port.readline, port.clock, seconds=0.1)
    assert [row["b"] for row in run.rows] == [3.0, 4.0]


def test_collect_stops_after_the_requested_time() -> None:
    port = _FakePort(["a:1\n"] * 500)
    run = collect(port.readline, port.clock, seconds=1.0)
    assert 0.98 <= run.times_s[-1] <= 1.04
    assert len(run.rows) == pytest.approx(50, abs=2)


def test_collect_gives_up_on_a_silent_board() -> None:
    port = _FakePort([])
    run = collect(port.readline, port.clock, seconds=1.0, give_up_s=0.5)
    assert run.rows == []
    assert run.bad_lines == 0


@pytest.mark.parametrize("bad", [0.0, -1.0, math.nan, math.inf, -math.inf])
def test_collect_rejects_bad_durations(bad: float) -> None:
    port = _FakePort([])
    with pytest.raises(ValueError):
        collect(port.readline, port.clock, seconds=bad)
    with pytest.raises(ValueError):
        collect(port.readline, port.clock, seconds=1, give_up_s=bad)


def test_load_csv_error_names_the_line() -> None:
    with pytest.raises(ValueError, match="line 3"):
        load_csv(f"{TIME_COLUMN},a\n0,1\n0.02,oops\n")


def test_format_csv_round_trips_through_load_csv() -> None:
    times = [0.0, 0.02, 0.0401]
    rows = [{"a": 1.0, "b": -0.5}, {"a": 2.25, "b": 0.0}, {"a": 3.0, "b": 1e-3}]
    text = format_csv(Run(times, rows))
    assert text.splitlines()[0] == f"{TIME_COLUMN},a,b"
    assert load_csv(text) == Run(times, rows, bad_lines=None)


def test_format_csv_rejects_mismatched_input() -> None:
    with pytest.raises(ValueError):
        format_csv(Run([0.0], []))
    with pytest.raises(ValueError):
        format_csv(Run([], []))
    with pytest.raises(ValueError):
        format_csv(Run([0.0, 1.0], [{"a": 1.0}, {"b": 1.0}]))


def test_format_csv_rejects_the_reserved_time_label() -> None:
    with pytest.raises(ValueError, match="reserved"):
        format_csv(Run([0.0], [{"host_s": 1.0, "a": 2.0}]))


def test_format_csv_keeps_every_digit_of_a_large_value() -> None:
    # A board clock passes 1e6 ms after 17 minutes; six significant digits would round it to 10 ms steps.
    rows = [{BOARD_CLOCK: 999999.0, "us": 1234.5}, {BOARD_CLOCK: 1234567.0, "us": 2500001.0}]
    text = format_csv(Run([0.0, 0.02], rows))
    assert text.splitlines()[2] == "0.0200,1234567,2500001"
    assert load_csv(text).rows == rows


@pytest.mark.parametrize(("value", "text"), [(5.0, "5"), (-0.0, "-0"), (0.1, "0.1"), (2.5e-7, "2.5e-07"), (-3.0, "-3")])
def test_format_csv_writes_the_shortest_exact_number(value: float, text: str) -> None:
    assert format_csv(Run([0.0], [{"v": value}])).splitlines()[1] == f"0.0000,{text}"


@pytest.mark.parametrize("csv", SAMPLE_RUNS, ids=lambda path: path.parent.parent.name)
def test_rewriting_a_committed_run_keeps_its_values(csv: Path) -> None:
    run = load_csv(csv.read_text(encoding="ascii"))
    assert load_csv(format_csv(run)) == run


def test_format_line_round_trips_through_parse_line() -> None:
    values = {BOARD_CLOCK: 1234567.0, "volts": 2.5, "dt_us": -12.0, "x": 0.1}
    line = format_line(values)
    assert line == "t_ms:1234567,volts:2.5,dt_us:-12,x:0.1"
    assert parse_line(line) == values


@pytest.mark.parametrize(
    "values", [{}, {"has space": 1.0}, {"1st": 1.0}, {"caf\u00e9": 1.0}, {"v": math.nan}, {"v": math.inf}]
)
def test_format_line_rejects_what_the_parser_would(values: dict[str, float]) -> None:
    with pytest.raises(ValueError):
        format_line(values)


def test_run_gives_labels_columns_and_a_selection() -> None:
    run = Run([0.0, 0.02], [{"a": 1.0, "b": 2.0}, {"a": 3.0, "b": 4.0}], bad_lines=1, bad_examples=("x",))
    assert run.labels == ["a", "b"]
    assert run.column("b") == [2.0, 4.0]
    picked = run.select(["b"])
    assert picked.rows == [{"b": 2.0}, {"b": 4.0}]
    assert (picked.times_s, picked.bad_lines, picked.bad_examples) == (run.times_s, 1, ("x",))
    with pytest.raises(KeyError, match="c"):
        run.column("c")
    with pytest.raises(KeyError, match="c"):
        run.select(["b", "c"])
    assert Run([], []).labels == []


def test_run_clock_is_the_board_clock_when_the_board_sends_it() -> None:
    host = [0.0, 0.001, 0.0402]  # USB delivered the first two lines in one burst.
    board = Run(
        host, [{BOARD_CLOCK: 5000.0, "v": 1.0}, {BOARD_CLOCK: 5020.0, "v": 1.0}, {BOARD_CLOCK: 5040.0, "v": 1.0}]
    )
    assert board.clock_s() == [5.0, 5.02, 5.04]
    assert Run(host, [{"v": 1.0}] * 3).clock_s() == host


def test_collect_keeps_the_first_bad_lines_and_warns_about_them(caplog: pytest.LogCaptureFixture) -> None:
    junk = ["\x00\xff\n", "a:1,b:x\n", "a:1\n", "zz\n", "yy\n"]
    port = _FakePort(["a:1,b:2\n", "a:1,b:2\n", *junk, "a:2,b:3\n"])
    with caplog.at_level(logging.DEBUG, logger="vertexnova"):
        run = collect(port.readline, port.clock, seconds=0.2)
    assert run.bad_lines == 5
    assert run.bad_examples == ("\x00\xff", "a:1,b:x", "a:1")
    warnings = [record for record in caplog.records if record.levelno == logging.WARNING]
    assert len(warnings) == 3
    assert "labels differ" in warnings[2].getMessage()


def test_collect_stops_at_the_end_of_a_stream() -> None:
    lines: list[str | None] = ["a:1\n", "a:2\n", "a:3\n", None]
    run = collect(lambda: lines.pop(0), iter(range(100)).__next__, seconds=50)
    assert run.column("a") == [2.0, 3.0]


def test_collect_keeps_the_rows_when_stopped_with_ctrl_c() -> None:
    port = _FakePort(["a:1\n", "a:2\n", "a:3\n"])

    def readline() -> str | None:
        if not port.lines:
            raise KeyboardInterrupt
        return port.readline()

    run = collect(readline, port.clock, seconds=10)
    assert run.column("a") == [2.0, 3.0]


def test_collect_hands_each_good_row_to_on_row() -> None:
    port = _FakePort(["a:1\n", "a:2\n", "junk\n", "a:3\n"])
    seen: list[tuple[float, dict[str, float]]] = []
    run = collect(port.readline, port.clock, seconds=0.2, on_row=lambda time_s, row: seen.append((time_s, row)))
    assert seen == list(zip(run.times_s, run.rows, strict=True))
    assert [row["a"] for _, row in seen] == [2.0, 3.0]


def test_format_line_takes_integers_as_round_gives_them() -> None:
    # round() returns an int, and int.is_integer() does not exist before Python 3.12.
    line = format_line({BOARD_CLOCK: round(1234.6), "on": True, "v": 2.5})
    assert line == "t_ms:1235,on:1,v:2.5"
    assert parse_line(line) == {BOARD_CLOCK: 1235.0, "on": 1.0, "v": 2.5}
