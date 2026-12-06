"""01_arduino/02_serial_plot: replay a logged run, no hardware.

Reads data/run.csv (a run recorded from the Uno with log_serial.py), checks it, and prints the rate and the
per-channel minimum, maximum and mean. `--plot` draws it with matplotlib and `--save` writes the picture.
It verifies the logging pipeline on a recorded run. It does not talk to a board.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from vertexnova.lab.telemetry import channel_stats, load_csv, rate_hz

DEFAULT_CSV = Path(__file__).resolve().parent / "data" / "run.csv"
EXPECTED_LABELS = ("sine", "button", "a1_v", "vcc_v")


def _plot(times_s: list[float], rows: list[dict[str, float]], save: Path | None, show: bool) -> int:
    try:
        import matplotlib

        if not show:
            matplotlib.use("Agg")  # Draw to a file without opening a window.
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib is missing. Run: uv sync --extra plot", file=sys.stderr)
        return 2

    labels = list(rows[0])
    figure, grid = plt.subplots(len(labels), 1, sharex=True, squeeze=False, figsize=(8, 1.6 * len(labels) + 0.8))
    axes = list(grid[:, 0])
    for axis, label in zip(axes, labels, strict=True):
        values = [row[label] for row in rows]
        axis.plot(times_s, values, linewidth=1.2)
        low, high = min(values), max(values)
        if high - low < 1.0:
            # Keep a flat or nearly flat channel from filling the panel with its own noise.
            middle = (low + high) / 2
            axis.set_ylim(middle - 0.5, middle + 0.5)
        axis.set_ylabel(label)
        axis.grid(True, alpha=0.3)
    axes[-1].set_xlabel("host time (s)")
    figure.suptitle("02_serial_plot: one logged run")
    figure.tight_layout()
    if save is not None:
        figure.savefig(save, dpi=120)
        print(f"wrote {save}")
    if show:
        plt.show()
    plt.close(figure)
    return 0


def run(csv_path: Path | None = None, plot: bool = False, save: Path | None = None) -> int:
    path = csv_path or DEFAULT_CSV
    try:
        text = path.read_text(encoding="ascii")
    except FileNotFoundError:
        print(f"{path} not found. Record a run first with log_serial.py (see the README).", file=sys.stderr)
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
        print(f"  {label:8} min {channel.minimum:7.2f}  max {channel.maximum:7.2f}  mean {channel.mean:7.2f}")

    missing = [label for label in EXPECTED_LABELS if label not in stats]
    if missing:
        print(f"missing channels: {', '.join(missing)}")
        return 1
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
