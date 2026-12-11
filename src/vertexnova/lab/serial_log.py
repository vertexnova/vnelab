# ----------------------------------------------------------------------
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
# ----------------------------------------------------------------------

"""``vnelab-log`` records a board's telemetry lines into a CSV: from a serial port, or from any program's output.

    uv run --extra hardware vnelab-log /dev/cu.usbmodem1101 --seconds 30 --out run.csv
    ssh pi python3 imu.py | uv run vnelab-log - --out run.csv

Close any serial monitor first: the monitor and the logger share the port. Opening the port resets an Uno, so the
logger waits `--reset-wait` seconds (2 by default) for it to boot and throws away what arrived before. A board that
does not reset when the port opens takes `--reset-wait 0`. Ctrl-C stops early and keeps what arrived. Host
timestamps carry USB and operating system jitter; a board that sends `t_ms` is timed by its own clock.

Exit codes: 0 logged, 1 no good lines (or lines that cannot be written as a CSV), 2 bad arguments, or the port
or a library is unusable.
"""

from __future__ import annotations

import argparse
import logging
import math
import os
import select
import sys
import time
from collections.abc import Callable
from pathlib import Path
from types import ModuleType

from vertexnova.lab.diagnostics import check_run
from vertexnova.lab.log import setup_logging
from vertexnova.lab.telemetry import Run, channel_stats, collect, format_csv

BAUD = 115200
RESET_WAIT_S = 2.0  # Opening the port toggles DTR, which resets an Uno and runs its bootloader.
STATUS_EVERY_S = 5.0  # A sign of life during a long run.
PIPE_WAIT_S = 0.1  # How long one read of a pipe waits, so --seconds still ends a run when the pipe goes quiet.

logger = logging.getLogger(__name__)
OnRow = Callable[[float, dict[str, float]], None]


def read_board(
    port: str,
    seconds: float,
    baud: int = BAUD,
    reset_wait_s: float = RESET_WAIT_S,
    on_row: OnRow | None = None,
) -> Run:
    """Read `seconds` of telemetry from the serial `port`, or from stdin when `port` is `-`.

    Raises RuntimeError, with a message for the user, when the port cannot be opened or goes away.
    """

    if port == "-":
        logger.info("reading lines from stdin for %g s (the first line is dropped)", seconds)
        readline = _blocking_stdin_line if os.name == "nt" else PipeLines(sys.stdin.fileno())
        return collect(readline, time.monotonic, seconds, on_row=on_row)
    try:
        import serial
    except ImportError:
        raise RuntimeError("pyserial is missing. Run: uv sync --extra hardware") from None
    try:
        link = serial.Serial(port, baud, timeout=1)
    except serial.SerialException as exc:
        raise RuntimeError(f"cannot open {port}: {exc}") from None
    with link:  # Closes the port on every path out of this block.
        try:
            if reset_wait_s > 0:
                logger.info("opened %s; waiting %g s for the board to reset", port, reset_wait_s)
                time.sleep(reset_wait_s)
            link.reset_input_buffer()  # Drop lines that arrived before or during the reset.
            logger.info("reading at %d baud for %g s (the first line is dropped; Ctrl-C stops)", baud, seconds)
            return collect(
                lambda: link.readline().decode("ascii", errors="replace"), time.monotonic, seconds, on_row=on_row
            )
        except _port_errors(serial) as exc:
            raise RuntimeError(f"lost the port: {exc}") from None


class PipeLines:
    """Lines from a pipe's file descriptor, like a serial port with a read timeout.

    Each call returns one line, an empty string when no full line came within `wait_s`, or None when the program
    writing to the pipe has finished. A quiet pipe therefore cannot hold `collect` past its deadlines.
    """

    def __init__(self, fd: int, wait_s: float = PIPE_WAIT_S) -> None:
        self._fd = fd
        self._wait_s = wait_s
        self._pending = b""
        self._ended = False

    def __call__(self) -> str | None:
        if b"\n" not in self._pending and not self._ended:
            ready, _, _ = select.select([self._fd], [], [], self._wait_s)
            if ready:
                chunk = os.read(self._fd, 4096)
                self._pending += chunk
                self._ended = not chunk  # A read of nothing from a ready pipe: the writer closed it.
        if b"\n" in self._pending:
            line, _, self._pending = self._pending.partition(b"\n")
            return (line + b"\n").decode("ascii", errors="replace")
        if self._ended:
            rest, self._pending = self._pending, b""
            return rest.decode("ascii", errors="replace") if rest else None  # A last line without its newline.
        return ""


def _blocking_stdin_line() -> str | None:
    """Windows cannot select() on a pipe: wait for each line, so --seconds only ends a run while lines arrive."""

    line = sys.stdin.buffer.readline()
    return line.decode("ascii", errors="replace") if line else None


def _port_errors(serial_module: ModuleType) -> tuple[type[BaseException], ...]:
    """What a port that vanished can raise. pyserial does not wrap every POSIX `termios.error`."""

    errors: list[type[BaseException]] = [serial_module.SerialException, OSError]
    try:
        import termios
    except ImportError:  # Windows has no termios.
        pass
    else:
        errors.append(termios.error)
    return tuple(errors)


def status_every(period_s: float) -> OnRow:
    """An `on_row` that logs how many lines have arrived, once every `period_s` seconds."""

    lines = 0
    next_s = period_s

    def on_row(time_s: float, row: dict[str, float]) -> None:
        nonlocal lines, next_s
        lines += 1
        if time_s >= next_s:
            logger.info("%.0f s: %d lines", time_s, lines)
            next_s += period_s

    return on_row


def log(port: str, seconds: float, out: Path, baud: int = BAUD, reset_wait_s: float = RESET_WAIT_S) -> int:
    """Log `seconds` of lines from `port` (or `-` for stdin) into the CSV `out`, print a summary and the checks."""

    try:
        run = read_board(port, seconds, baud, reset_wait_s, on_row=status_every(STATUS_EVERY_S))
    except RuntimeError as exc:
        logger.error("%s", exc)
        return 2
    if not run.rows:
        logger.error(
            "no good lines, %d bad. Check the port, the baud rate, and the program on the board.", run.bad_lines
        )
        return 1
    try:
        text = format_csv(run)
    except ValueError as exc:
        logger.error("cannot write the CSV: %s", exc)
        return 1
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="ascii")

    print(f"wrote {out}: {len(run.rows)} lines")
    for label, stats in channel_stats(run.rows).items():
        print(f"  {label:8} min {stats.minimum:9.2f}  max {stats.maximum:9.2f}  mean {stats.mean:9.2f}")
    for check in check_run(run):
        print(check)
    return 0


def add_board_arguments(parser: argparse.ArgumentParser, seconds: float) -> None:
    """`--seconds`, `--baud` and `--reset-wait`, for a command that reads a board."""

    parser.add_argument("--seconds", type=_positive, default=seconds, help=f"how long to read (default {seconds:g})")
    parser.add_argument("--baud", type=int, default=BAUD, help="baud rate (default 115200, what the sketches use)")
    parser.add_argument(
        "--reset-wait",
        type=_zero_or_more,
        default=RESET_WAIT_S,
        help="seconds for the board to reset after the port opens (default 2; 0 if it does not reset)",
    )


def _positive(text: str) -> float:
    value = float(text)
    if not (math.isfinite(value) and value > 0):
        raise argparse.ArgumentTypeError("must be a finite number above 0")
    return value


def _zero_or_more(text: str) -> float:
    value = float(text)
    if not (math.isfinite(value) and value >= 0):
        raise argparse.ArgumentTypeError("must be a finite number, 0 or more")
    return value


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Record a board's telemetry lines into a CSV.")
    parser.add_argument("port", help="serial port, for example /dev/cu.usbmodem1101 (arduino-cli board list), or -")
    parser.add_argument("--out", type=Path, default=Path("run.csv"), help="CSV to write (default run.csv)")
    add_board_arguments(parser, seconds=20.0)
    parser.add_argument("-v", "--verbose", action="store_true", help="show debug messages")
    args = parser.parse_args(argv)
    setup_logging(args.verbose)
    return log(args.port, args.seconds, args.out, args.baud, args.reset_wait)


if __name__ == "__main__":
    sys.exit(main())
