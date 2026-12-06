"""01_arduino/03_analog_pot: replay a logged potentiometer run, no hardware.

Reads data/run.csv (recorded from the Uno with `vnelab-log`), checks it, and prints what the run says:
the rate, the counts at the two ends of the knob's travel (a calibration to paste into the sketch), degrees per
count, how much averaging and hysteresis bought in the stillest second, and the ADC noise. `--plot` draws it
and `--save` writes the picture. It checks a recorded run. It does not talk to a board.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from vertexnova.lab.analog import ADC_MAX_COUNTS, PotCalibration, noise_std, quietest_window
from vertexnova.lab.plot import plot_channels
from vertexnova.lab.telemetry import channel_stats, load_csv, rate_hz

DEFAULT_CSV = Path(__file__).resolve().parent / "data" / "run.csv"
EXPECTED_LABELS = ("raw", "avg", "volts", "deg", "shown")
FULL_DEG = 270.0  # The sketch's kFullDeg: the knob's travel, to be measured against a protractor.
MIN_SWEEP_FRACTION = 0.8  # The run must cover this share of 0..1023 counts, or the end counts mean little.
STILL_WINDOW_S = 1.0


def _changes(column: list[float]) -> int:
    """How many times a printed value differs from the one before it."""

    return sum(1 for earlier, later in zip(column, column[1:], strict=False) if later != earlier)


def _plot(times_s: list[float], rows: list[dict[str, float]], save: Path | None, show: bool) -> int:
    try:
        plot_channels(times_s, rows, "03_analog_pot: one logged run", save, show)
    except ImportError:
        print("matplotlib is missing. Run: uv sync --extra plot", file=sys.stderr)
        return 2
    if save is not None:
        print(f"wrote {save}")
    return 0


def run(csv_path: Path | None = None, plot: bool = False, save: Path | None = None) -> int:
    path = csv_path or DEFAULT_CSV
    try:
        text = path.read_text(encoding="ascii")
    except FileNotFoundError:
        print(f"{path} not found. Record a run first with vnelab-log (see the README).", file=sys.stderr)
        return 2
    except UnicodeDecodeError as exc:
        print(f"{path.name} is not a good run: not ASCII text ({exc.reason})", file=sys.stderr)
        return 1
    try:
        times_s, rows = load_csv(text)
        stats = channel_stats(rows)
        rate = rate_hz(times_s)
    except ValueError as exc:
        print(f"{path.name} is not a good run: {exc}", file=sys.stderr)
        return 1
    print(f"{path.name}: {len(rows)} lines over {times_s[-1] - times_s[0]:.1f} s, {rate:.1f} lines/s")
    for label, channel in stats.items():
        print(f"  {label:8} min {channel.minimum:8.2f}  max {channel.maximum:8.2f}  mean {channel.mean:8.2f}")

    missing = [label for label in EXPECTED_LABELS if label not in stats]
    if missing:
        print(f"missing channels: {', '.join(missing)}")
        return 1

    avg = [row["avg"] for row in rows]
    low, high = stats["avg"].minimum, stats["avg"].maximum
    if high - low < MIN_SWEEP_FRACTION * ADC_MAX_COUNTS:
        print(
            f"the knob only covered {high - low:.0f} of {ADC_MAX_COUNTS} counts: "
            f"sweep it slowly from one end to the other (need {MIN_SWEEP_FRACTION * ADC_MAX_COUNTS:.0f})"
        )
        return 1
    try:
        calibration = PotCalibration(low, high, FULL_DEG)
    except ValueError as exc:
        print(f"{path.name} is not a good run: {exc}", file=sys.stderr)
        return 1
    print(f"ends seen: {low:.1f} and {high:.1f} counts (ideal 0 and {ADC_MAX_COUNTS})")
    print(f"suggested calibration: counts at the two ends {low:.1f} and {high:.1f}, over {FULL_DEG:g} degrees")
    print(f"  {calibration.deg_per_count:.3f} degrees per count (one step of the ADC)")

    size = round(rate * STILL_WINDOW_S)
    if times_s[-1] - times_s[0] < STILL_WINDOW_S or size < 2 or size > len(rows):
        print(f"the run is shorter than {STILL_WINDOW_S:g} s: record at least 5 s")
        return 1
    try:
        start = quietest_window(avg, size, limits=(0.0, float(ADC_MAX_COUNTS)))
    except ValueError as exc:
        print(f"no still stretch away from the ends of the range: {exc}")
        return 1
    window = slice(start, start + size)
    raw_std = noise_std([row["raw"] for row in rows[window]])
    avg_std = noise_std(avg[window])
    print(
        f"stillest {STILL_WINDOW_S:g} s window (not pinned at an end) starts at {times_s[start]:.1f} s ({size} lines)"
    )
    print(f"  noise (std, counts): raw {raw_std:.2f}, avg {avg_std:.2f}")
    deg_column = [row["deg"] for row in rows]
    shown_column = [row["shown"] for row in rows]
    print(
        f"  changes in that window: deg {_changes(deg_column[window])}, shown {_changes(shown_column[window])} "
        f"of {size - 1} steps"
    )
    print(f"  changes over the whole run: deg {_changes(deg_column)}, shown {_changes(shown_column)}")

    if plot or save is not None:
        return _plot(times_s, rows, save, plot)
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--csv", type=Path, help="a logged CSV (default data/run.csv)")
    parser.add_argument("--plot", action="store_true", help="open a plot window")
    parser.add_argument("--save", type=Path, help="write the plot to this PNG")
    args = parser.parse_args()
    raise SystemExit(run(args.csv, args.plot, args.save))
