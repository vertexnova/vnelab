"""01_arduino/02_serial_plot: log the Uno's telemetry to a CSV.

    uv run --extra hardware python samples/01_arduino/02_serial_plot/log_serial.py <port> --seconds 20 --out run.csv

Close any serial monitor first: the monitor and this script share the port. Opening the port resets the
Uno, so the script waits two seconds for it to boot and throws away anything received before that,
including lines left over from an earlier session. Timestamps are host time when each line arrived, so
they carry USB and operating system jitter.

Exit codes: 0 logged, 1 no good lines, 2 the port or a library is unusable.
"""

from __future__ import annotations

import argparse
import math
import sys
import time
from pathlib import Path
from types import ModuleType

from vertexnova.lab.telemetry import TIME_COLUMN, channel_stats, collect, rate_hz

BAUD = 115200
RESET_WAIT_S = 2.0  # Opening the port toggles DTR, which resets the Uno and runs its bootloader.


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


def log(port: str, seconds: float, out: Path, baud: int = BAUD) -> int:
    try:
        import serial
    except ImportError:
        print("pyserial is missing. Run: uv sync --extra hardware", file=sys.stderr)
        return 2

    try:
        link = serial.Serial(port, baud, timeout=1)
    except serial.SerialException as exc:
        print(f"cannot open {port}: {exc}", file=sys.stderr)
        return 2

    with link:  # Closes the port on every path out of this block.
        try:
            print(f"opened {port}; waiting {RESET_WAIT_S:g} s for the Uno to reset")
            time.sleep(RESET_WAIT_S)
            link.reset_input_buffer()  # Drop lines that arrived before or during the reset.
            print(f"logging at {baud} baud for {seconds:g} s (the first line is dropped)")
            capture = collect(lambda: link.readline().decode("ascii", errors="replace"), time.monotonic, seconds)
        except _port_errors(serial) as exc:
            print(f"lost the port: {exc}", file=sys.stderr)
            return 2

    if not capture.rows:
        print(f"no good lines, {capture.bad_lines} bad. Check the port, the baud rate, and that the sketch is 02.")
        return 1

    labels = list(capture.rows[0])
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="ascii") as handle:
        handle.write(",".join([TIME_COLUMN, *labels]) + "\n")
        for time_s, row in zip(capture.times_s, capture.rows, strict=True):
            handle.write(f"{time_s:.4f}," + ",".join(f"{row[label]:g}" for label in labels) + "\n")

    print(f"lines: {len(capture.rows)}, bad: {capture.bad_lines}")
    if len(capture.rows) >= 2:
        print(f"rate: {rate_hz(capture.times_s):.1f} lines/s as seen by the host")
    for label, stats in channel_stats(capture.rows).items():
        print(f"  {label:8} min {stats.minimum:7.2f}  max {stats.maximum:7.2f}  mean {stats.mean:7.2f}")
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("port", help="for example /dev/cu.usbmodem11401 (arduino-cli board list)")
    parser.add_argument("--seconds", type=float, default=20.0, help="how long to log (default 20)")
    parser.add_argument("--out", type=Path, default=Path("run.csv"), help="CSV to write (default run.csv)")
    parser.add_argument("--baud", type=int, default=BAUD, help="baud rate (default 115200, what the sketch uses)")
    args = parser.parse_args()
    if not (math.isfinite(args.seconds) and args.seconds > 0):
        parser.error("--seconds must be a finite number above 0")
    raise SystemExit(log(args.port, args.seconds, args.out, args.baud))
