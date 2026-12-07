"""01_arduino/06_estop_lcd: replay a logged estop session and check every line against the stop rule, no hardware.

Reads data/run.csv (recorded from the Uno with `vnelab-log`). Each line holds the inputs the sketch saw on one 20 ms
tick (`estop`, `reset`, and `stops`, how many times the stop has latched) and the state it reported. `StopLatch` is
fed the same inputs and must give the same state on every line: a trip latches, releasing does not clear, and only
the estop closed plus reset held for the full time does. It also checks that the session tried each case, and prints
each transition. `--save` writes the plot. It checks a recording. It does not talk to a board.
"""

from __future__ import annotations

import argparse
import copy
import statistics
import sys
from pathlib import Path

from vertexnova.lab.plot import plot_channels
from vertexnova.lab.safety import StopLatch
from vertexnova.lab.telemetry import load_csv

DEFAULT_CSV = Path(__file__).resolve().parent / "data" / "run.csv"
EXPECTED_LABELS = ("t_ms", "state", "estop", "reset", "stops", "lcd_us", "lcd_addr")
DEFAULT_HOLD_MS = 1000.0  # The sketch's kResetHoldMs.
MAX_SHOWN_MISMATCHES = 5
HOLD_SLACK_TICKS = 3  # The board clears on the first 20 ms tick at or after the hold, so a little over is normal.


def _flag(row: dict[str, float], label: str) -> bool | None:
    """A 0 or 1 channel as a bool, or None for any other value."""

    value = row[label]
    if value == 0:
        return False
    if value == 1:
        return True
    return None


def _validate(rows: list[dict[str, float]]) -> str | None:
    """Why the rows cannot be a run of the sketch, or None."""

    previous_ms: float | None = None
    previous_stops: float | None = None
    for number, row in enumerate(rows, start=2):
        for label in ("state", "estop", "reset"):
            if _flag(row, label) is None:
                return f"line {number}: {label} must be 0 or 1, got {row[label]:g}"
        if previous_ms is not None and row["t_ms"] <= previous_ms:
            return f"line {number}: t_ms did not advance ({row['t_ms']:g} after {previous_ms:g})"
        if previous_stops is not None and not 0 <= row["stops"] - previous_stops <= 1000:
            return f"line {number}: stops went from {previous_stops:g} to {row['stops']:g}"
        if row["stops"] < 0 or row["stops"] != int(row["stops"]):
            return f"line {number}: stops must be a whole number >= 0, got {row['stops']:g}"
        previous_ms, previous_stops = row["t_ms"], row["stops"]
    return None


def _plot(times_s: list[float], rows: list[dict[str, float]], save: Path | None, show: bool) -> int:
    shown = [{label: row[label] for label in ("state", "estop", "reset", "stops", "lcd_us")} for row in rows]
    try:
        plot_channels(times_s, shown, "06_estop_lcd: one logged session", save, show)
    except ImportError:
        print("matplotlib is missing. Run: uv sync --extra plot", file=sys.stderr)
        return 2
    if save is not None:
        print(f"wrote {save}")
    return 0


def _hold_run(rows: list[dict[str, float]], end: int) -> int:
    """The index where the reset hold that ended at row `end` began: the earliest row of the unbroken run of
    reset held with the estop closed that ends at `end`."""

    start = end
    while start > 0:
        before = rows[start - 1]
        # The hold runs only while the stop is latched, and a new trip restarts it: do not reach back into armed rows
        # or past a change of the trip count.
        if before["reset"] != 1 or before["estop"] != 0 or before["state"] != 1:
            break
        if before["stops"] != rows[start]["stops"]:
            break
        start -= 1
    return start


def run(
    csv_path: Path | None = None, plot: bool = False, save: Path | None = None, hold_ms: float = DEFAULT_HOLD_MS
) -> int:
    try:
        latch = StopLatch(hold_ms)
    except ValueError as exc:
        print(f"bad --hold-ms: {exc}", file=sys.stderr)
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
    if problem:
        print(f"{path.name} is not a good run: {problem}", file=sys.stderr)
        return 1

    if len(rows) < 2:
        print(f"{path.name} is not a good run: it needs at least 2 lines, it has {len(rows)}", file=sys.stderr)
        return 1
    span_ms = rows[-1]["t_ms"] - rows[0]["t_ms"]
    gaps = [later["t_ms"] - earlier["t_ms"] for earlier, later in zip(rows, rows[1:], strict=False)]
    print(
        f"{path.name}: {len(rows)} lines over {span_ms / 1000:.1f} s of board time, "
        f"tick {statistics.median(gaps):.0f} ms (largest gap {max(gaps):.0f} ms)"
    )

    # A trip too short to see in the sample may have landed before or after the board looked at its inputs, so the
    # board may or may not have started its hold on that tick. Keep every history that is still possible: a fresh
    # choice at each such trip, and a history that a line contradicts is dropped for good.
    candidates = [latch]
    mismatches: list[str] = []
    previous_stops = rows[0]["stops"]
    for number, row in enumerate(rows, start=2):
        trips = int(row["stops"] - previous_stops)
        previous_stops = row["stops"]
        estop_open, reset_held = row["estop"] == 1, row["reset"] == 1
        updated: list[StopLatch] = []
        for model in candidates:
            if trips > 0 and not estop_open and reset_held:
                other = copy.copy(model)
                other.hold_from_trip_tick = True
                other.update(row["t_ms"], estop_open, reset_held, trips)
                other.hold_from_trip_tick = False
                updated.append(other)
            model.update(row["t_ms"], estop_open, reset_held, trips)
            updated.append(model)
        agreeing = [model for model in updated if model.latched == (row["state"] == 1)]
        if not agreeing:
            mismatches.append(
                f"line {number}, t={row['t_ms']:.0f} ms: board state {row['state']:.0f}, rule says "
                f"{int(updated[-1].latched)} (estop {row['estop']:.0f}, reset {row['reset']:.0f}, "
                f"stops {row['stops']:.0f})"
            )
            agreeing = updated  # Keep going from the rule's own histories, so each later line is judged on its own.
        unique = {(model.latched, model.hold_start_ms): model for model in agreeing}
        candidates = list(unique.values())

    # Transitions, and what each case of the session looked like.
    print("transitions:")
    trips_seen = clears = released_waits = short_resets = reset_while_open = 0
    hold_times: list[float] = []
    for i in range(1, len(rows)):
        before, row = rows[i - 1], rows[i]
        if before["state"] == 0 and row["state"] == 1:
            trips_seen += 1
            how = "estop open" if row["estop"] == 1 else "a press between two samples"
            print(f"  t={row['t_ms']:8.0f} ms  STOP   latched by {how}")
        if before["state"] == 1 and row["state"] == 0:
            clears += 1
            held = row["t_ms"] - rows[_hold_run(rows, i)]["t_ms"]
            hold_times.append(held)
            print(f"  t={row['t_ms']:8.0f} ms  ARMED  reset held {held:.0f} ms with the estop closed")
        if row["state"] == 1 and row["estop"] == 0 and before["estop"] == 1:
            released_waits += 1
            print(f"  t={row['t_ms']:8.0f} ms  still STOP after the estop was released")
        if row["state"] == 1 and row["estop"] == 1 and row["reset"] == 1 and before["reset"] == 0:
            reset_while_open += 1
            print(f"  t={row['t_ms']:8.0f} ms  reset pressed with the estop open: no effect")
        # A hold with the estop closed that ended before the full time, with the stop still latched.
        if (
            before["state"] == 1
            and before["estop"] == 0
            and before["reset"] == 1
            and row["reset"] == 0
            and row["state"] == 1
        ):
            held = before["t_ms"] - rows[_hold_run(rows, i - 1)]["t_ms"]
            if held < hold_ms:
                short_resets += 1
                print(f"  t={row['t_ms']:8.0f} ms  reset let go after {held:.0f} ms: still STOP")

    ok = True
    if mismatches:
        ok = False
        print(f"the board and the rule disagree on {len(mismatches)} of {len(rows)} lines:")
        for text_line in mismatches[:MAX_SHOWN_MISMATCHES]:
            print(f"  {text_line}")
    else:
        print(f"the board's state matches the rule on all {len(rows)} lines")

    for count, what in (
        (trips_seen, "a trip"),
        (released_waits, "a release that did not clear the stop"),
        (short_resets, f"a reset let go before {hold_ms:.0f} ms"),
        (clears, f"a reset held for {hold_ms:.0f} ms with the estop closed"),
    ):
        if count == 0:
            print(f"the session never showed {what}")
            ok = False
    if hold_times and max(hold_times) > hold_ms + HOLD_SLACK_TICKS * statistics.median(gaps):
        print(
            f"a clear took {max(hold_times):.0f} ms of hold, more than {hold_ms:.0f} ms plus {HOLD_SLACK_TICKS} ticks"
        )
        ok = False

    addresses = sorted({int(row["lcd_addr"]) for row in rows})
    redraws = [rows[i]["lcd_us"] for i in range(len(rows)) if i == 0 or rows[i]["lcd_us"] != rows[i - 1]["lcd_us"]]
    shown = f"0x{addresses[0]:02X}" if addresses == [addresses[0]] and addresses[0] else "no display"
    print(
        f"LCD: {shown}, {len(redraws)} redraws, median {statistics.median(redraws):.0f} us "
        f"(largest {max(redraws):.0f} us) against a {statistics.median(gaps) * 1000:.0f} us tick"
    )

    if plot or save is not None:
        code = _plot(times_s, rows, save, plot)
        if code:
            return code
    return 0 if ok else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--csv", type=Path, help="a logged CSV (default data/run.csv)")
    parser.add_argument(
        "--hold-ms", type=float, default=DEFAULT_HOLD_MS, help="the sketch's kResetHoldMs (default 1000)"
    )
    parser.add_argument("--plot", action="store_true", help="open a plot window")
    parser.add_argument("--save", type=Path, help="write the plot to this PNG")
    args = parser.parse_args()
    raise SystemExit(run(args.csv, args.plot, args.save, args.hold_ms))
