# ----------------------------------------------------------------------
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
# ----------------------------------------------------------------------

"""Telemetry lines from a board: `label:value,label:value`, the format the Arduino Serial Plotter reads.

Parsing, logging, and statistics, with no serial port: the port is passed in as a function. Host timestamps
carry USB and operating system jitter, so a rate computed from them is the rate the host saw, not the rate
the board kept.
"""

from __future__ import annotations

import math
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass

TIME_COLUMN = "host_s"  # First column of a logged CSV: host seconds since the first line.
BOARD_CLOCK = "t_ms"  # The board's own clock, ms since boot. Timing is read from it when a board sends it.
_NUMBER = re.compile(r"[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?", re.ASCII)  # ASCII digits only.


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

    if value.is_integer() and abs(value) < 1e15:
        return f"{value:.0f}"  # Exact below 1e15, and keeps the sign of -0.
    return repr(float(value))


@dataclass(frozen=True)
class Capture:
    """What a logging run saw: host seconds since the first good line, the parsed rows, and the bad-line count."""

    times_s: list[float]
    rows: list[dict[str, float]]
    bad_lines: int


def collect(readline: Callable[[], str], clock: Callable[[], float], seconds: float, give_up_s: float = 5.0) -> Capture:
    """Read lines until `seconds` have passed since the first good line.

    `readline` returns one line, or an empty string on a read timeout. The first non-empty line is dropped,
    because a port opened mid-line starts with a cut-off one. A line that does not parse, or whose labels differ
    from the first good line, counts as bad. A line without its newline was cut off by a read timeout: it counts
    as bad (it could end in the middle of a number), and so is everything up to the next newline, because the
    tail of a cut-off line can look like a valid one and must not set the labels. The same applies when the
    dropped first line is itself cut off. Gives up after `give_up_s` with no good line, so a silent board ends
    the run instead of hanging it.
    """

    for name, value in (("seconds", seconds), ("give_up_s", give_up_s)):
        if not (math.isfinite(value) and value > 0):
            raise ValueError(f"{name} must be a finite number > 0, got {value}")
    started_s = clock()
    first_s: float | None = None
    labels: set[str] | None = None
    dropped = False
    skip_tail = False  # The next piece is the tail of a cut-off line.
    times_s: list[float] = []
    rows: list[dict[str, float]] = []
    bad_lines = 0
    while True:
        now_s = clock()
        if first_s is None and now_s - started_s > give_up_s:
            break
        if first_s is not None and now_s - first_s >= seconds:
            break
        line = readline()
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
                bad_lines += 1
            dropped = True
            continue
        if not dropped:
            dropped = True
            continue
        try:
            row = parse_line(line)
        except ValueError:
            bad_lines += 1
            continue
        if labels is None:
            labels = set(row)
        elif set(row) != labels:
            bad_lines += 1
            continue
        stamp_s = clock()
        if first_s is None:
            first_s = stamp_s
        times_s.append(stamp_s - first_s)
        rows.append(row)
    return Capture(times_s, rows, bad_lines)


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


def format_csv(times_s: Sequence[float], rows: Sequence[Mapping[str, float]]) -> str:
    """A logged CSV: `host_s` plus one column per label, in the order of the first row. `load_csv` reads it back."""

    if len(times_s) != len(rows):
        raise ValueError(f"{len(times_s)} timestamps for {len(rows)} rows")
    if not rows:
        raise ValueError("no rows")
    labels = list(rows[0])
    if TIME_COLUMN in labels:
        raise ValueError(f"label {TIME_COLUMN!r} is reserved for the time column")
    lines = [",".join([TIME_COLUMN, *labels])]
    for time_s, row in zip(times_s, rows, strict=True):
        if set(row) != set(labels):
            raise ValueError("rows carry different labels")
        lines.append(f"{time_s:.4f}," + ",".join(_number(row[label]) for label in labels))
    return "\n".join(lines) + "\n"


def load_csv(text: str) -> tuple[list[float], list[dict[str, float]]]:
    """Read a logged CSV (`host_s` plus one column per label) into timestamps and rows."""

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
    return times_s, rows


def _finite(cell: str, line_number: int) -> float:
    """One CSV cell as a finite float, or a ValueError that names the line."""

    try:
        value = float(cell)
    except ValueError:
        raise ValueError(f"line {line_number}: {cell!r} is not a number") from None
    if not math.isfinite(value):
        raise ValueError(f"line {line_number}: {cell!r} is not finite")
    return value
