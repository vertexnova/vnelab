"""01_arduino/07_servo: replay a logged servo session and check every line against the rules, no hardware.

Reads data/run.csv (recorded from the Uno with `vnelab-log`). Each line holds what the sketch saw and did on one
20 ms tick. It must agree with the stop rule (`LatchTracker`), send pulses only while armed, and move the commanded
pulse by the slew rule (`vertexnova.lab.servo`), so a re-arm cannot jump. It also checks that the session tried each
case, and reports how far the servo supply dipped. `--save` writes the plot. It checks a recording. It does not
talk to a board, and it cannot know where the horn was: the servo reports nothing.
"""

from __future__ import annotations

import argparse
import statistics
import sys
from pathlib import Path

from vertexnova.lab.plot import plot_channels
from vertexnova.lab.safety import LatchTracker
from vertexnova.lab.servo import (
    MAX_PULSE_US,
    MAX_STEP_US,
    MIN_PULSE_US,
    deg_from_pulse_us,
    slew_us,
    supply_volts,
    target_us_from_counts,
)
from vertexnova.lab.telemetry import load_csv

DEFAULT_CSV = Path(__file__).resolve().parent / "data" / "run.csv"
EXPECTED_LABELS = ("t", "st", "es", "rs", "n", "ed", "pot", "us", "on", "lo", "av")
DEFAULT_HOLD_MS = 1000.0  # The sketch's kResetHoldMs.
DEFAULT_REF_V = 5.0
LOW_SUPPLY_V = 4.4  # Below this a 5 V servo is being starved: worth saying, not a failure.
MAX_SHOWN = 5
MOVING_LOOKBACK_TICKS = 5  # 100 ms: a stop this soon after a command change caught the servo moving.


def _validate(rows: list[dict[str, float]]) -> str | None:
    """Why the rows cannot be a run of the sketch, or None."""

    previous: dict[str, float] | None = None
    for number, row in enumerate(rows, start=2):
        for label in ("st", "es", "rs", "on"):
            if row[label] not in (0, 1):
                return f"line {number}: {label} must be 0 or 1, got {row[label]:g}"
        for label in ("n", "ed", "pot", "us", "lo", "av"):
            if row[label] < 0 or row[label] != int(row[label]):
                return f"line {number}: {label} must be a whole number >= 0, got {row[label]:g}"
        for label in ("pot", "lo", "av"):
            if row[label] > 1023:
                return f"line {number}: {label} is an ADC reading and cannot be {row[label]:g}"
        if row["lo"] > row["av"]:
            return f"line {number}: the lowest supply sample {row['lo']:g} is above the mean {row['av']:g}"
        if previous is not None:
            if row["t"] <= previous["t"]:
                return f"line {number}: t did not advance ({row['t']:g} after {previous['t']:g})"
            for label in ("n", "ed"):
                if row[label] < previous[label]:
                    return f"line {number}: {label} went down from {previous[label]:g} to {row[label]:g}"
        previous = row
    return None


def _plot(times_s: list[float], rows: list[dict[str, float]], ref_v: float, save: Path | None, show: bool) -> int:
    shown = [
        {
            "state": row["st"],
            "estop": row["es"],
            "knob_us": float(target_us_from_counts(int(row["pot"]))),
            "pulse_us": row["us"],
            "supply_low_v": supply_volts(row["lo"], ref_v),
        }
        for row in rows
    ]
    try:
        plot_channels(times_s, shown, "07_servo: one logged session", save, show)
    except ImportError:
        print("matplotlib is missing. Run: uv sync --extra plot", file=sys.stderr)
        return 2
    if save is not None:
        print(f"wrote {save}")
    return 0


def _moving(rows: list[dict[str, float]], i: int) -> bool:
    """Whether the sketch changed the pulse on line `i`, with pulses on."""

    return i > 0 and rows[i]["on"] == 1 and rows[i]["us"] != rows[i - 1]["us"]


def _supply_report(rows: list[dict[str, float]], ref_v: float) -> None:
    # At rest: pulses on and the command unchanged on every line for half a second.
    rest = [
        rows[i]["av"]
        for i in range(25, len(rows))
        if all(rows[k]["on"] == 1 and rows[k]["us"] == rows[i]["us"] for k in range(i - 24, i + 1))
    ]
    # `lo` and `av` on a line were sampled in the 20 ms before it, and `on` is the state at the line itself. So a
    # window had pulses throughout only if the line before it and the line itself are both on: this leaves out the
    # windows that a stop or a re-arm cut in two. It does not leave out windows where the command was unchanged: the
    # horn lags the command, so the current peak can come after the command has settled.
    driven = [row for before, row in zip(rows, rows[1:], strict=False) if before["on"] == 1 and row["on"] == 1]
    if not rest or not driven:
        print("supply: the session has no rest to compare")
        return
    rest_v = supply_volts(statistics.fmean(rest), ref_v)
    lowest = min(driven, key=lambda row: row["lo"])
    low_v = supply_volts(lowest["lo"], ref_v)
    print(
        f"supply: {rest_v:.2f} V at rest (mean), {low_v:.2f} V the lowest sample with pulses on "
        f"(in the window ending t={lowest['t']:.0f} ms), a dip of {(rest_v - low_v) * 1000:.0f} mV "
        f"(one ADC count is {supply_volts(1, ref_v) * 1000:.0f} mV)"
    )
    if low_v < LOW_SUPPLY_V:
        print(f"the supply fell below {LOW_SUPPLY_V} V: the servo was short of current")


def run(
    csv_path: Path | None = None,
    plot: bool = False,
    save: Path | None = None,
    ref_v: float = DEFAULT_REF_V,
    hold_ms: float = DEFAULT_HOLD_MS,
    max_step_us: int = MAX_STEP_US,
) -> int:
    try:
        tracker = LatchTracker(hold_ms)
        supply_volts(0, ref_v)
        slew_us(0, 0, max_step_us)
    except ValueError as exc:
        print(f"bad option: {exc}", file=sys.stderr)
        return 2
    path = csv_path or DEFAULT_CSV
    try:
        text = path.read_text(encoding="ascii")
    except FileNotFoundError:
        print(f"{path} not found. Record a session first with vnelab-log (see the README).", file=sys.stderr)
        return 2
    except UnicodeDecodeError as exc:
        print(f"{path.name} is not a good run: not ASCII text ({exc.reason})", file=sys.stderr)
        return 1
    try:
        times_s, rows = load_csv(text)
    except ValueError as exc:
        print(f"{path.name} is not a good run: {exc}", file=sys.stderr)
        return 1
    missing = [label for label in EXPECTED_LABELS if label not in rows[0]]
    if missing:
        print(f"missing channels: {', '.join(missing)}")
        return 1
    problem = _validate(rows)
    if problem is None and len(rows) < 2:
        problem = f"it needs at least 2 lines, it has {len(rows)}"
    if problem:
        print(f"{path.name} is not a good run: {problem}", file=sys.stderr)
        return 1

    gaps = [later["t"] - earlier["t"] for earlier, later in zip(rows, rows[1:], strict=False)]
    print(
        f"{path.name}: {len(rows)} lines over {(rows[-1]['t'] - rows[0]['t']) / 1000:.1f} s of board time, "
        f"tick {statistics.median(gaps):.0f} ms (largest gap {max(gaps):.0f} ms)"
    )

    stop_errors: list[str] = []
    pulse_errors: list[str] = []
    previous_edges = rows[0]["ed"]
    for i, row in enumerate(rows):
        where = f"line {i + 2}, t={row['t']:.0f} ms"
        trips = int(row["ed"] - previous_edges)
        previous_edges = row["ed"]
        agrees, rule = tracker.check(row["t"], row["es"] == 1, row["rs"] == 1, trips, row["st"] == 1)
        if not agrees:
            stop_errors.append(f"{where}: board state {row['st']:.0f}, rule says {int(rule)}")
        if row["on"] == row["st"]:
            pulse_errors.append(f"{where}: pulses {'on' if row['on'] else 'off'} while state is {row['st']:.0f}")
        if not MIN_PULSE_US <= row["us"] <= MAX_PULSE_US:
            pulse_errors.append(f"{where}: pulse {row['us']:.0f} us is outside {MIN_PULSE_US} to {MAX_PULSE_US}")
        if i == 0:
            continue
        before = int(rows[i - 1]["us"])
        target = target_us_from_counts(int(row["pot"]))
        expected = before if row["st"] == 1 else slew_us(before, target, max_step_us)
        if row["us"] != expected:
            pulse_errors.append(f"{where}: pulse {row['us']:.0f} us, the rule gives {expected} us")

    print("transitions:")
    stops_while_moving = rearms = 0
    for i in range(1, len(rows)):
        before_row, row = rows[i - 1], rows[i]
        if before_row["st"] == 0 and row["st"] == 1:
            # A slow turn changes the command on some ticks only, so look back a short way, not at one line.
            was_moving = any(_moving(rows, k) for k in range(max(1, i - MOVING_LOOKBACK_TICKS), i))
            stops_while_moving += was_moving
            print(
                f"  t={row['t']:8.0f} ms  STOP   {'while moving' if was_moving else 'at rest'}, "
                f"pulse held at {row['us']:.0f} us ({deg_from_pulse_us(row['us']):.0f} deg), pulses off"
            )
        if before_row["st"] == 1 and row["st"] == 0:
            rearms += 1
            asked = target_us_from_counts(int(row["pot"]))
            print(
                f"  t={row['t']:8.0f} ms  ARMED  pulses back at {row['us']:.0f} us, the knob asks {asked} us "
                f"({asked - before_row['us']:+.0f} us away)"
            )

    ok = True
    for errors, what, good in (
        (stop_errors, "the stop rule", f"the board's state matches the stop rule on all {len(rows)} lines"),
        (pulse_errors, "the pulse rules", f"the pulse follows the command rules on all {len(rows)} lines"),
    ):
        if errors:
            ok = False
            print(f"{len(errors)} lines break {what}:")
            for line in errors[:MAX_SHOWN]:
                print(f"  {line}")
        else:
            print(good)

    steps = [rows[i]["us"] - rows[i - 1]["us"] for i in range(1, len(rows)) if _moving(rows, i)]
    for count, what in (
        (sum(step > 0 for step in steps), "the pulse rising"),
        (sum(step < 0 for step in steps), "the pulse falling"),
        (stops_while_moving, "a stop while the servo was moving"),
        (rearms, "a re-arm"),
    ):
        if count == 0:
            print(f"the session never showed {what}")
            ok = False

    on = [row["us"] for row in rows if row["on"] == 1]
    if on:
        print(
            f"commanded: {min(on):.0f} to {max(on):.0f} us, about {deg_from_pulse_us(min(on)):.0f} to "
            f"{deg_from_pulse_us(max(on)):.0f} degrees on the nominal scale"
        )
    _supply_report(rows, ref_v)

    if plot or save is not None:
        code = _plot(times_s, rows, ref_v, save, plot)
        if code:
            return code
    return 0 if ok else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--csv", type=Path, help="a logged CSV (default data/run.csv)")
    parser.add_argument("--ref-v", type=float, default=DEFAULT_REF_V, help="the Uno's 5V as the meter reads it")
    parser.add_argument(
        "--hold-ms", type=float, default=DEFAULT_HOLD_MS, help="the sketch's kResetHoldMs (default 1000)"
    )
    parser.add_argument("--max-step-us", type=int, default=MAX_STEP_US, help="the sketch's kMaxStepUs (default 36)")
    parser.add_argument("--plot", action="store_true", help="open a plot window")
    parser.add_argument("--save", type=Path, help="write the plot to this PNG")
    args = parser.parse_args()
    raise SystemExit(run(args.csv, args.plot, args.save, args.ref_v, args.hold_ms, args.max_step_us))
