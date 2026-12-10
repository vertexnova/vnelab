"""01_arduino/09_ultrasonic: replay a logged range session, check the board's filter and LEDs, compare with the tape.

Reads data/run.csv (recorded from the Uno with `vnelab-log`). Each line holds one ping: the raw echo time, the median
the board computed over the last 5 pings, that median in millimetres, and the red and green LEDs. The replay repeats
the filter, the arithmetic and the LED band on every line and requires an exact match (`vertexnova.lab.filters`,
`vertexnova.lab.ultrasonic`). Each stretch of at least 2 s where the reading held still is a hold: the holds are
matched in order to the tape distances of `--marks-cm`. For each the replay reports the noise and the error against
the tape, then the speed of sound that fits them, and how long the median took to follow each move. Accuracy is
reported, not required: it depends on the room and on the target. `--save` writes the plot. It checks a recording.
It does not talk to a board.
"""

from __future__ import annotations

import argparse
import statistics
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from vertexnova.lab.filters import mean_of_valid, median_of_valid
from vertexnova.lab.plot import plot_channels
from vertexnova.lab.telemetry import load_csv
from vertexnova.lab.ultrasonic import (
    BOARD_SPEED_M_S,
    ECHO_TIMEOUT_US,
    FAR_MM,
    NEAR_MM,
    board_mm,
    echo_us_to_mm,
    fit_speed_and_offset,
    obstacle_near,
    speed_of_sound_m_s,
)

DEFAULT_CSV = Path(__file__).resolve().parent / "data" / "run.csv"
EXPECTED_LABELS = ("t", "us", "md", "mm", "rd", "gn")
# 25 cm sits inside the LED band, so it shows red when the target comes from near and green when it comes from far.
DEFAULT_MARKS_CM = (10.0, 25.0, 40.0, 60.0, 80.0, 25.0)
DEFAULT_TEMP_C = 20.0
DEFAULT_WINDOW = 5  # The sketch's kWindow.
MIN_VALID = 3  # kMinValid.
MAX_WINDOW = 31
HOLD_MS = 2000.0  # A hold is at least this long,
HOLD_SPAN_MM = 10  # with the board's mm inside this span the whole time.
MIN_VALID_FRACTION = 0.8  # A hold needs echoes on most of its pings.
SPIKE_MM = 20.0  # A raw reading this far from the median counts as a spike.
MAX_SHOWN = 5


@dataclass(frozen=True)
class Hold:
    first: int  # The first and last line of the hold.
    last: int


def _validate(rows: list[dict[str, float]]) -> str | None:
    """Why the rows cannot be a run of the sketch, or None."""

    previous: dict[str, float] | None = None
    for number, row in enumerate(rows, start=2):
        for label in ("rd", "gn"):
            if row[label] not in (0, 1):
                return f"line {number}: {label} must be 0 or 1, got {row[label]:g}"
        if row["rd"] == row["gn"]:
            return f"line {number}: exactly one LED must be lit, got red {row['rd']:g} and green {row['gn']:g}"
        for label in ("us", "md"):
            if not 0 <= row[label] <= ECHO_TIMEOUT_US or row[label] != int(row[label]):
                return f"line {number}: {label} must be a whole number from 0 to {ECHO_TIMEOUT_US}, got {row[label]:g}"
        if row["mm"] < 0 or row["mm"] != int(row["mm"]):
            return f"line {number}: mm must be a whole number >= 0, got {row['mm']:g}"
        if previous is not None and row["t"] <= previous["t"]:
            return f"line {number}: t did not advance ({row['t']:g} after {previous['t']:g})"
        previous = row
    return None


def find_holds(rows: Sequence[dict[str, float]]) -> list[Hold]:
    """The stretches of at least HOLD_MS where the median was valid and its mm stayed within HOLD_SPAN_MM."""

    holds: list[Hold] = []
    i = 0
    while i < len(rows):
        if rows[i]["md"] == 0:
            i += 1
            continue
        low = high = rows[i]["mm"]
        j = i
        while j + 1 < len(rows) and rows[j + 1]["md"] > 0:
            low, high = min(low, rows[j + 1]["mm"]), max(high, rows[j + 1]["mm"])
            if high - low > HOLD_SPAN_MM:
                break
            j += 1
        if rows[j]["t"] - rows[i]["t"] >= HOLD_MS:
            holds.append(Hold(i, j))
            i = j + 1
        else:
            i += 1
    return holds


def _times(count: int) -> str:
    return "once" if count == 1 else f"{count} times"


def _spread_mm(values_us: Sequence[float]) -> float:
    return echo_us_to_mm(statistics.pstdev(values_us)) if len(values_us) > 1 else 0.0


def _plot(times_s: list[float], rows: list[dict[str, float]], save: Path | None, show: bool) -> int:
    shown = [{"raw_mm": echo_us_to_mm(row["us"]), "median_mm": row["mm"], "red": row["rd"]} for row in rows]
    try:
        plot_channels(times_s, shown, "09_ultrasonic: one logged session", save, show)
    except ImportError:
        print("matplotlib is missing. Run: uv sync --extra plot", file=sys.stderr)
        return 2
    if save is not None:
        print(f"wrote {save}")
    return 0


def run(
    csv_path: Path | None = None,
    plot: bool = False,
    save: Path | None = None,
    marks_cm: Sequence[float] = DEFAULT_MARKS_CM,
    temp_c: float = DEFAULT_TEMP_C,
    window: int = DEFAULT_WINDOW,
) -> int:
    try:
        room_speed = speed_of_sound_m_s(temp_c)
        if len(set(marks_cm)) < 2 or any(not 0 < mark < 500 for mark in marks_cm):
            raise ValueError(f"marks_cm needs at least two different distances from 0 to 500 cm, got {list(marks_cm)}")
        if not MIN_VALID <= window <= MAX_WINDOW or window != int(window):
            raise ValueError(f"window must be a whole number from {MIN_VALID} to {MAX_WINDOW}, got {window}")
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
    if problem is None and len(rows) < window:
        problem = f"it needs at least {window} lines, it has {len(rows)}"
    if problem:
        print(f"{path.name} is not a good run: {problem}", file=sys.stderr)
        return 1

    raw = [int(row["us"]) for row in rows]
    median = [int(row["md"]) for row in rows]
    gaps = [later["t"] - earlier["t"] for earlier, later in zip(rows, rows[1:], strict=False)]
    tick_ms = statistics.median(gaps)
    print(
        f"{path.name}: {len(rows)} lines over {(rows[-1]['t'] - rows[0]['t']) / 1000:.1f} s of board time, "
        f"tick {tick_ms:.1f} ms (largest gap {max(gaps):.0f} ms)"
    )

    # The board's filter, arithmetic and LED band, repeated on every line. The filter skips the first window - 1
    # lines, whose windows reach back before the log began. The LED rule on the first line has no line before it, so
    # inside the band it takes the board's word.
    errors: dict[str, list[str]] = {"median filter": [], "mm rule": [], "LED band": []}
    was_near: bool | None = None
    for i, row in enumerate(rows):
        where = f"line {i + 2}, t={row['t']:.0f} ms"
        if i >= window - 1:
            expected = median_of_valid(raw[i - window + 1 : i + 1], MIN_VALID)
            if median[i] != expected:
                errors["median filter"].append(f"{where}: md {median[i]}, the last {window} readings give {expected}")
        if row["mm"] != board_mm(median[i]):
            errors["mm rule"].append(f"{where}: mm {row['mm']:.0f}, md {median[i]} gives {board_mm(median[i])}")
        near = row["rd"] == 1
        rule = obstacle_near(near if was_near is None else was_near, median[i])
        if near != rule:
            needs = "red" if rule else "green"
            before = "red" if was_near else "green"
            errors["LED band"].append(f"{where}: md {median[i]} ({row['mm']:.0f} mm) after {before} needs {needs}")
        was_near = near
    ok = True
    for name, found in errors.items():
        if found:
            ok = False
            print(f"{len(found)} lines break the {name}:")
            for line in found[:MAX_SHOWN]:
                print(f"  {line}")
        elif name == "median filter":
            print(f"the log keeps the {name} on all {len(rows) - window + 1} lines whose window lies inside it")
        else:
            print(f"the log keeps the {name} on all {len(rows)} lines")
    print(f"no echo on {raw.count(0)} of {len(rows)} pings; the median reported no reading on {median.count(0)} lines")

    # Where the LEDs changed, and why.
    to_green = [i for i in range(1, len(rows)) if rows[i - 1]["rd"] == 1 and rows[i]["rd"] == 0]
    to_red = [i for i in range(1, len(rows)) if rows[i - 1]["rd"] == 0 and rows[i]["rd"] == 1]
    print(f"LEDs: red below {NEAR_MM} mm or with no reading, green above {FAR_MM} mm, unchanged between")
    if to_green:
        where_green = ", ".join(f"{rows[i]['mm']:.0f} mm" for i in to_green[:MAX_SHOWN])
        print(f"  red to green {_times(len(to_green))}, at {where_green}")
    if to_red:
        where_red = ", ".join("no reading" if median[i] == 0 else f"{rows[i]['mm']:.0f} mm" for i in to_red[:MAX_SHOWN])
        print(f"  green to red {_times(len(to_red))}, at {where_red}")
    for found, what in ((to_green, "the LEDs turn from red to green"), (to_red, "the LEDs turn from green to red")):
        if not found:
            print(f"the session never showed {what}")
            ok = False

    holds = find_holds(rows)
    print(f"holds (at least {HOLD_MS / 1000:g} s within {HOLD_SPAN_MM} mm), matched in order to the tape:")
    if len(holds) != len(marks_cm):
        found_at = ", ".join(f"{rows[h.first]['mm']:.0f} mm at {rows[h.first]['t'] / 1000:.1f} s" for h in holds)
        print(
            f"  found {len(holds)} hold{'' if len(holds) == 1 else 's'} for {len(marks_cm)} marks: {found_at or 'none'}"
        )
        print(f"  hold each mark for 3 s, move between marks in under {HOLD_MS / 1000:g} s, and pass --marks-cm")
        return 1

    print(
        f"  {'tape':>8}  {'board':>8}  {'error':>8}  {'raw spread':>10}  {'median spread':>13}  {'mean spread':>11}  "
        f"{'spikes':>6}  {'no echo':>7}  {'LED':>5}"
    )
    fit_d_m: list[float] = []
    fit_us: list[float] = []
    for mark, hold in zip(marks_cm, holds, strict=True):
        # Leave out a window's worth of lines at each end: the median still carries the move there.
        span = range(hold.first + window, hold.last - window + 1)
        valid = [raw[i] for i in span if raw[i] > 0]
        if not span or len(valid) < MIN_VALID_FRACTION * len(span):
            print(f"  {mark * 10:5.0f} mm  echoes on {len(valid)} of {len(span)} pings, not enough to judge the mark")
            ok = False
            continue
        filtered = [median[i] for i in span]
        means = [mean_of_valid(raw[i - window + 1 : i + 1], MIN_VALID) for i in span]
        spikes = sum(1 for i in span if raw[i] > 0 and echo_us_to_mm(abs(raw[i] - median[i])) > SPIKE_MM)
        board = statistics.fmean(rows[i]["mm"] for i in span)
        reds = sum(rows[i]["rd"] for i in span)
        led = "red" if reds == len(span) else "green" if reds == 0 else "both"
        print(
            f"  {mark * 10:5.0f} mm  {board:5.0f} mm  {board - mark * 10:+5.0f} mm  {_spread_mm(valid):7.1f} mm  "
            f"{_spread_mm(filtered):10.1f} mm  {_spread_mm([m for m in means if m > 0]):8.1f} mm  "
            f"{spikes:6d}  {len(span) - len(valid):7d}  {led:>5}"
        )
        fit_d_m.append(mark / 100)
        fit_us.append(statistics.median(valid))

    # The fit is a report, not a rule: if it cannot be made (marks passed in the wrong order, say), say why and go on.
    if len(set(fit_d_m)) >= 2:
        try:
            fit = fit_speed_and_offset(fit_d_m, fit_us)
        except ValueError as exc:
            print(f"fit: not available ({exc}); check that --marks-cm is in the order you held them")
        else:
            print(
                f"fit: sound at {fit.speed_m_s:.1f} m/s and an offset of {fit.offset_us:+.0f} us, "
                f"the marks sit {fit.rms_mm:.1f} mm (rms) off the line"
            )
            print(f"  at {temp_c:g} C the air rule gives {room_speed:.1f} m/s; the board assumes {BOARD_SPEED_M_S} m/s")

    # Each move between holds: how many ticks the median trailed the raw reading across the halfway level. A raw
    # reading counts once it and the next one are both past halfway, so a single spike does not start the clock.
    lags: list[str] = []
    for before, after in zip(holds, holds[1:], strict=False):
        start_us = statistics.median(median[before.first : before.last + 1])
        end_us = statistics.median(median[after.first : after.last + 1])
        half, sign = (start_us + end_us) / 2, 1 if end_us > start_us else -1

        def past(values: list[int], i: int, half: float = half, sign: int = sign) -> bool:
            return values[i] > 0 and (values[i] - half) * sign > 0

        move = range(max(before.last - window, before.first), min(after.first + window, after.last))
        first_raw = next((i for i in move if past(raw, i) and past(raw, i + 1)), None)
        first_median = next((i for i in move if past(median, i)), None)
        if first_raw is not None and first_median is not None:
            lags.append(str(first_median - first_raw))
    if lags:
        expected = (window - 1) // 2
        print(
            f"moves: the median crossed halfway {', '.join(lags)} ticks after the raw reading "
            f"(a median of {window} on a steady move: {expected} ticks, {expected * tick_ms:.0f} ms)"
        )

    if plot or save is not None:
        code = _plot(times_s, rows, save, plot)
        if code:
            return code
    return 0 if ok else 1


def _marks(text: str) -> tuple[float, ...]:
    try:
        return tuple(float(part) for part in text.split(","))
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"marks must be numbers in cm separated by commas, got {text!r}") from exc


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--csv", type=Path, help="a logged CSV (default data/run.csv)")
    parser.add_argument(
        "--marks-cm",
        type=_marks,
        default=DEFAULT_MARKS_CM,
        help="the tape distances, in the order you held them (default 10,25,40,60,80,25)",
    )
    parser.add_argument("--temp-c", type=float, default=DEFAULT_TEMP_C, help="the room's temperature (default 20)")
    parser.add_argument("--window", type=int, default=DEFAULT_WINDOW, help="the sketch's kWindow (default 5)")
    parser.add_argument("--plot", action="store_true", help="open a plot window")
    parser.add_argument("--save", type=Path, help="write the plot to this PNG")
    args = parser.parse_args()
    raise SystemExit(run(args.csv, args.plot, args.save, args.marks_cm, args.temp_c, args.window))
