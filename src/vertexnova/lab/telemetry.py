# ----------------------------------------------------------------------
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
# ----------------------------------------------------------------------

"""Telemetry lines from any board, `t_ms:1234,label:value`, and the `Run` they make (docs/telemetry.md).

    run = collect(readline, clock, seconds)   # from a board: the port is passed in as a function
    run = load_csv(text)                      # from a logged run.csv
    run.labels, run.column("volts"), run.clock_s()

No serial port in here. Host timestamps carry USB and operating system jitter; `clock_s()` uses the board's own
clock (`t_ms`) when the board sends it.
"""

from __future__ import annotations

import logging
import math
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass

TIME_COLUMN = "host_s"  # First column of a logged CSV: host seconds since the first line.
BOARD_CLOCK = "t_ms"  # The board's own clock, ms since boot. Timing is read from it when a board sends it.
_NUMBER = re.compile(r"[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?", re.ASCII)  # ASCII digits only.
SHOWN_BAD_LINES = 3  # Bad lines kept as examples and logged as warnings; the rest are only counted.

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ChannelStats:
    minimum: float
    maximum: float
    mean: float


def parse_line(line: str) -> dict[str, float]:
    """Parse one line such as `sine:0.59,button:0,a1_v:2.51`. Raise ValueError on anything else.

    Labels are identifiers (the Serial Plotter drops labels with spaces or only digits), the value follows the
    colon with no space, and values are finite decimals. A line cut off mid-way, or garbage from a wrong baud
    rate, fails here instead of reaching the data.
    """

    text = line.strip()
    if not text:
        raise ValueError("empty line")
    values: dict[str, float] = {}
    for part in text.split(","):
        label, separator, raw = part.partition(":")
        if not separator:
            raise ValueError(f"missing ':' in {part!r}")
        if not (label.isascii() and label.isidentifier()):
            raise ValueError(f"bad label {label!r} in {part!r}")
        if not _NUMBER.fullmatch(raw):
            raise ValueError(f"bad value {raw!r} for {label!r}")
        value = float(raw)
        if not math.isfinite(value):
            raise ValueError(f"value for {label!r} is not finite")
        if label in values:
            raise ValueError(f"duplicate label {label!r}")
        values[label] = value
    return values


def format_line(values: Mapping[str, float]) -> str:
    """One telemetry line, without the newline: the Python twin of the board's `TelemetryLine`.

    For a board that runs Python (a Pi, MicroPython): `print(format_line({"t_ms": 1234, "volts": 2.5}), flush=True)`.
    The labels and values follow the same rules `parse_line` checks, so a line it writes always parses back.
    """

    if not values:
        raise ValueError("a line needs at least one label")
    parts = []
    for label, value in values.items():
        if not (label.isascii() and label.isidentifier()):
            raise ValueError(f"bad label {label!r}")
        if not math.isfinite(value):
            raise ValueError(f"value for {label!r} is not finite")
        parts.append(f"{label}:{_number(value)}")
    return ",".join(parts)


def _number(value: float) -> str:
    """The shortest text that reads back as exactly `value`: `5` for 5.0, `0.59`, `1234567`.

    A fixed number of significant digits would round a board clock: `{:g}` writes 1234567 as 1.23457e+06.
    """

    if isinstance(value, int):  # round() gives an int, and int.is_integer() only exists from Python 3.12.
        return str(int(value))  # int() also turns a bool into 0 or 1.
    if value.is_integer() and abs(value) < 1e15:
        return f"{value:.0f}"  # Exact below 1e15, and keeps the sign of -0.
    return repr(float(value))


@dataclass(frozen=True)
class Run:
    """Telemetry from one board: host seconds since the first good line, one row per line, and the bad lines.

    Every row carries the same labels. `bad_examples` holds the first few bad lines as received. `bad_lines` is
    None when nobody counted them: a CSV keeps only the good lines.
    """

    times_s: list[float]
    rows: list[dict[str, float]]
    bad_lines: int | None = 0
    bad_examples: tuple[str, ...] = ()

    @property
    def labels(self) -> list[str]:
        """The labels of every row, in the order the board sends them."""

        return list(self.rows[0]) if self.rows else []

    def column(self, label: str) -> list[float]:
        """Every value of `label`, in order. KeyError when the run does not carry it."""

        if label not in self.labels:
            raise KeyError(label)
        return [row[label] for row in self.rows]

    def clock_s(self) -> list[float]:
        """Seconds on the board's clock (`t_ms`) when the board sends it, otherwise host seconds."""

        if BOARD_CLOCK in self.labels:
            return [ms / 1000 for ms in self.column(BOARD_CLOCK)]
        return list(self.times_s)

    def select(self, labels: Sequence[str]) -> Run:
        """The run with only `labels`, in that order. KeyError names the first label it does not carry."""

        for label in labels:
            if label not in self.labels:
                raise KeyError(label)
        rows = [{label: row[label] for label in labels} for row in self.rows]
        return Run(self.times_s, rows, self.bad_lines, self.bad_examples)


def collect(
    readline: Callable[[], str | None],
    clock: Callable[[], float],
    seconds: float,
    give_up_s: float = 5.0,
    on_row: Callable[[float, dict[str, float]], None] | None = None,
) -> Run:
    """Read lines until `seconds` have passed since the first good line, the stream ends, or Ctrl-C.

    `readline` returns one line, an empty string on a read timeout, or None at the end of the stream (a pipe).
    `on_row(time_s, row)` is called for each good line as it arrives: a live view hooks in there. Ctrl-C stops
    the run and keeps what arrived.

    The first non-empty line is dropped, because a port opened mid-line starts with a cut-off one. A line that
    does not parse, or whose labels differ from the first good line, counts as bad. A line without its newline was
    cut off by a read timeout: it counts as bad (it could end in the middle of a number), and so is everything up
    to the next newline, because the tail of a cut-off line can look like a valid one and must not set the
    labels. The same applies when the dropped first line is itself cut off. Gives up after `give_up_s` with no
    good line, so a silent board ends the run instead of hanging it.
    """

    for name, value in (("seconds", seconds), ("give_up_s", give_up_s)):
        if not (math.isfinite(value) and value > 0):
            raise ValueError(f"{name} must be a finite number > 0, got {value}")
    started_s = clock()
    first_s: float | None = None
    labels: set[str] | None = None
    dropped = False
    skip_tail = False  # The next piece is the tail of a cut-off line.
    samples: list[tuple[float, dict[str, float]]] = []  # One append per line, so Ctrl-C cannot split a pair.
    bad_lines = 0
    examples: list[str] = []

    def count_bad(line: str, reason: str) -> None:
        nonlocal bad_lines
        bad_lines += 1
        text = line.strip()[:80]
        if len(examples) < SHOWN_BAD_LINES:
            examples.append(text)
        log = logger.warning if bad_lines <= SHOWN_BAD_LINES else logger.debug
        log("bad line %r: %s", text, reason)

    try:
        while True:
            now_s = clock()
            if first_s is None and now_s - started_s > give_up_s:
                break
            if first_s is not None and now_s - first_s >= seconds:
                break
            line = readline()
            if line is None:
                break  # The end of a pipe or a file.
            if not line:
                continue  # A read timeout with no bytes.
            complete = line.endswith("\n")
            if skip_tail:
                skip_tail = not complete  # The tail can be cut off again.
                continue
            if complete and not line.strip():
                continue  # A blank line.
            if not complete:
                skip_tail = True
                if dropped:
                    count_bad(line, "cut off by a read timeout")
                dropped = True
                continue
            if not dropped:
                dropped = True
                continue
            try:
                row = parse_line(line)
            except ValueError as exc:
                count_bad(line, str(exc))
                continue
            if labels is None:
                labels = set(row)
            elif set(row) != labels:
                count_bad(line, "labels differ from the first line")
                continue
            stamp_s = clock()
            if first_s is None:
                first_s = stamp_s
            samples.append((stamp_s - first_s, row))
            if on_row is not None:
                on_row(*samples[-1])
    except KeyboardInterrupt:
        logger.info("stopped by Ctrl-C; keeping %d lines", len(samples))
    return Run([time_s for time_s, _ in samples], [row for _, row in samples], bad_lines, tuple(examples))


def rate_hz(times_s: Sequence[float]) -> float:
    """Lines per second seen between the first and the last timestamp."""

    if len(times_s) < 2:
        raise ValueError("need at least two timestamps")
    if any(later < earlier for earlier, later in zip(times_s, times_s[1:], strict=False)):
        raise ValueError("timestamps went backwards")
    span_s = times_s[-1] - times_s[0]
    if span_s <= 0:
        raise ValueError("timestamps must increase")
    return (len(times_s) - 1) / span_s


def channel_stats(rows: Sequence[Mapping[str, float]]) -> dict[str, ChannelStats]:
    """Minimum, maximum and mean per label. Every row must carry the same labels."""

    if not rows:
        raise ValueError("no rows")
    labels = list(rows[0])
    if any(set(row) != set(labels) for row in rows):
        raise ValueError("rows carry different labels")
    stats: dict[str, ChannelStats] = {}
    for label in labels:
        column = [row[label] for row in rows]
        stats[label] = ChannelStats(min(column), max(column), sum(column) / len(column))
    return stats


def format_csv(run: Run) -> str:
    """A logged CSV: `host_s` plus one column per label, in the board's order. `load_csv` reads it back."""

    if len(run.times_s) != len(run.rows):
        raise ValueError(f"{len(run.times_s)} timestamps for {len(run.rows)} rows")
    if not run.rows:
        raise ValueError("no rows")
    labels = run.labels
    if TIME_COLUMN in labels:
        raise ValueError(f"label {TIME_COLUMN!r} is reserved for the time column")
    lines = [",".join([TIME_COLUMN, *labels])]
    for time_s, row in zip(run.times_s, run.rows, strict=True):
        if set(row) != set(labels):
            raise ValueError("rows carry different labels")
        lines.append(f"{time_s:.4f}," + ",".join(_number(row[label]) for label in labels))
    return "\n".join(lines) + "\n"


def load_csv(text: str) -> Run:
    """Read a logged CSV (`host_s` plus one column per label) back into a Run."""

    lines = [line for line in text.splitlines() if line.strip()]
    if len(lines) < 2:
        raise ValueError("CSV needs a header and at least one row")
    header = lines[0].split(",")
    if header[0] != TIME_COLUMN or len(header) < 2:
        raise ValueError(f"first column must be {TIME_COLUMN!r} followed by at least one label")
    if len(set(header)) != len(header):
        raise ValueError("duplicate column name in the header")
    times_s: list[float] = []
    rows: list[dict[str, float]] = []
    for number, line in enumerate(lines[1:], start=2):
        cells = line.split(",")
        if len(cells) != len(header):
            raise ValueError(f"line {number}: expected {len(header)} columns, got {len(cells)}")
        times_s.append(_finite(cells[0], number))
        rows.append({label: _finite(cell, number) for label, cell in zip(header[1:], cells[1:], strict=True)})
    return Run(times_s, rows, bad_lines=None)


def _finite(cell: str, line_number: int) -> float:
    """One CSV cell as a finite float, or a ValueError that names the line."""

    try:
        value = float(cell)
    except ValueError:
        raise ValueError(f"line {line_number}: {cell!r} is not a number") from None
    if not math.isfinite(value):
        raise ValueError(f"line {line_number}: {cell!r} is not finite")
    return value
