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
import sys
import time
from collections.abc import Callable
from pathlib import Path
from types import ModuleType

from vertexnova.lab.log import setup_logging
from vertexnova.lab.telemetry import BOARD_CLOCK, Run, channel_stats, collect, format_csv, rate_hz

BAUD = 115200
RESET_WAIT_S = 2.0  # Opening the port toggles DTR, which resets an Uno and runs its bootloader.
STATUS_EVERY_S = 5.0  # A sign of life during a long run.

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
        return collect(_stdin_line, time.monotonic, seconds, on_row=on_row)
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


def _stdin_line() -> str | None:
    """One line from stdin, or None when the program writing to it has finished."""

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
    """Log `seconds` of lines from `port` (or `-` for stdin) into the CSV `out`, and print a summary."""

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

    print(f"lines: {len(run.rows)}, bad: {run.bad_lines}")
    print(f"rate: {_rate(run)}")
    for label, stats in channel_stats(run.rows).items():
        print(f"  {label:8} min {stats.minimum:7.2f}  max {stats.maximum:7.2f}  mean {stats.mean:7.2f}")
    print(f"wrote {out}")
    return 0


def _rate(run: Run) -> str:
    """Lines per second on the board's clock when it sends one, else as the host saw them."""

    if len(run.rows) < 2:
        return "needs two lines"
    if BOARD_CLOCK in run.labels:
        try:
            return f"{rate_hz(run.clock_s()):.1f} lines/s on the board clock ({BOARD_CLOCK})"
        except ValueError as exc:  # The board clock went backwards: the board restarted during the run.
            return f"{rate_hz(run.times_s):.1f} lines/s as seen by the host ({BOARD_CLOCK}: {exc})"
    return f"{rate_hz(run.times_s):.1f} lines/s as seen by the host (no {BOARD_CLOCK})"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Record a board's telemetry lines into a CSV.")
    parser.add_argument("port", help="serial port, for example /dev/cu.usbmodem1101 (arduino-cli board list), or -")
    parser.add_argument("--seconds", type=float, default=20.0, help="how long to log (default 20)")
    parser.add_argument("--out", type=Path, default=Path("run.csv"), help="CSV to write (default run.csv)")
    parser.add_argument("--baud", type=int, default=BAUD, help="baud rate (default 115200, what the sketches use)")
    parser.add_argument(
        "--reset-wait", type=float, default=RESET_WAIT_S, help="seconds to wait for the board to reset (default 2)"
    )
    parser.add_argument("-v", "--verbose", action="store_true", help="show debug messages")
    args = parser.parse_args(argv)
    if not (math.isfinite(args.seconds) and args.seconds > 0):
        parser.error("--seconds must be a finite number above 0")
    if not (math.isfinite(args.reset_wait) and args.reset_wait >= 0):
        parser.error("--reset-wait must be a finite number, 0 or more")
    setup_logging(args.verbose)
    return log(args.port, args.seconds, args.out, args.baud, args.reset_wait)


if __name__ == "__main__":
    sys.exit(main())
