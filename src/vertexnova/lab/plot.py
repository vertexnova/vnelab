# ----------------------------------------------------------------------
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
# ----------------------------------------------------------------------

"""``vnelab-plot`` summarizes a CSV logged by ``vnelab-log`` and draws it: one panel per channel on a shared time axis.

    uv run vnelab-plot samples/01_arduino/08_dc_motor_hbridge/data/run.csv
    uv run --extra plot vnelab-plot run.csv --channels ph,en,lo --save run.png

It prints the line count, the span, the rate the host saw, and each channel's minimum, maximum and mean. The time
axis is the board's clock (`t_ms`) when the board sends one, otherwise host time. matplotlib is the `plot` extra,
needed only for --save and --show. `vnelab-diagnose run.csv` says what in the run looks wrong.

Exit codes: 0 a good run, 1 a file that is not a good run or a channel it does not carry, 2 a missing file, bad
arguments, or matplotlib missing for a plot.
"""

from __future__ import annotations

import argparse
import logging
import sys
from collections.abc import Sequence
from pathlib import Path

from vertexnova.lab.log import setup_logging
from vertexnova.lab.telemetry import BOARD_CLOCK, Run, channel_stats, load_csv, rate_hz

logger = logging.getLogger(__name__)

MIN_SPAN = 1.0  # A panel shows at least this much range, so a flat channel does not fill it with its own noise.


def plot_run(
    run: Run,
    channels: Sequence[str] = (),
    title: str = "",
    save: Path | None = None,
    show: bool = False,
) -> None:
    """Draw `channels` of `run` (default: all but the board clock) on its time axis. Save a PNG, show a window, or both.

    Raises ImportError when matplotlib is not installed (`uv sync --extra plot`), KeyError for a channel the run
    does not carry, and ValueError when there is nothing to draw.
    """

    times_s, axis_label = _time_axis(run)
    labels = list(channels) or [label for label in run.labels if label != BOARD_CLOCK]
    if not run.rows or not labels:
        raise ValueError("nothing to plot")
    columns = [run.column(label) for label in labels]
    import matplotlib

    if not show:
        matplotlib.use("Agg")  # Draw to a file without opening a window.
    import matplotlib.pyplot as plt

    figure, grid = plt.subplots(len(labels), 1, sharex=True, squeeze=False, figsize=(8, 1.6 * len(labels) + 0.8))
    axes = list(grid[:, 0])
    for axis, label, values in zip(axes, labels, columns, strict=True):
        axis.plot(times_s, values, linewidth=1.2)
        low, high = min(values), max(values)
        if high - low < MIN_SPAN:
            middle = (low + high) / 2
            axis.set_ylim(middle - MIN_SPAN / 2, middle + MIN_SPAN / 2)
        axis.set_ylabel(label)
        axis.grid(True, alpha=0.3)
    axes[-1].set_xlabel(axis_label)
    figure.suptitle(title)
    figure.tight_layout()
    if save is not None:
        figure.savefig(save, dpi=120)
    if show:
        plt.show()
    plt.close(figure)


def _time_axis(run: Run) -> tuple[list[float], str]:
    """The board's clock when it sends one and it never went back, else host time; and the axis label."""

    if BOARD_CLOCK in run.labels:
        board_s = run.clock_s()
        if all(later >= earlier for earlier, later in zip(board_s, board_s[1:], strict=False)):
            return board_s, f"board time (s, from {BOARD_CLOCK})"
        logger.warning("%s went back (the board restarted): the plot uses host time", BOARD_CLOCK)
    return list(run.times_s), "host time (s)"


def plot_file(
    csv: Path,
    channels: Sequence[str] = (),
    save: Path | None = None,
    show: bool = False,
    title: str | None = None,
) -> int:
    """Check the logged CSV `csv`, print its summary, and draw it if `save` or `show`. Returns the exit code."""

    try:
        text = csv.read_text(encoding="ascii")
    except FileNotFoundError:
        logger.error("%s not found. Record a run first with vnelab-log (see the sample README).", csv)
        return 2
    except UnicodeDecodeError as exc:
        logger.error("%s is not a good run: not ASCII text (%s)", csv.name, exc.reason)
        return 1
    try:
        run = load_csv(text)
        rate = rate_hz(run.times_s)
    except ValueError as exc:
        logger.error("%s is not a good run: %s", csv.name, exc)
        return 1
    try:
        shown = run.select(channels) if channels else run
    except KeyError as exc:
        logger.error("%s has no channel %r. It has: %s", csv.name, exc.args[0], ", ".join(run.labels))
        return 1

    print(f"{csv.name}: {len(run.rows)} lines over {run.times_s[-1] - run.times_s[0]:.1f} s, {rate:.1f} lines/s")
    for label, stats in channel_stats(shown.rows).items():
        print(f"  {label:8} min {stats.minimum:9.2f}  max {stats.maximum:9.2f}  mean {stats.mean:9.2f}")

    if save is None and not show:
        return 0
    if not channels and run.labels == [BOARD_CLOCK]:  # Nothing to draw against the clock unless --channels asks.
        logger.error("%s has no channel to draw but %s. Pick one with --channels.", csv.name, BOARD_CLOCK)
        return 1
    try:
        plot_run(run, channels, title or str(csv), save, show)
    except ImportError:
        logger.error("matplotlib is missing. Run: uv sync --extra plot")
        return 2
    if save is not None:
        print(f"wrote {save}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check a CSV logged by vnelab-log, and plot it.")
    parser.add_argument("csv", type=Path, help="a CSV written by vnelab-log, for example data/run.csv")
    parser.add_argument("--channels", help="comma-separated channels to keep, in this order (default: all)")
    parser.add_argument("--save", type=Path, help="write the plot to this PNG")
    parser.add_argument("--show", action="store_true", help="open a plot window")
    parser.add_argument("--title", help="plot title (default: the CSV path)")
    parser.add_argument("-v", "--verbose", action="store_true", help="show debug messages")
    args = parser.parse_args(argv)
    channels = [channel.strip() for channel in args.channels.split(",")] if args.channels else []
    if any(not channel for channel in channels) or len(set(channels)) != len(channels):
        parser.error("--channels takes distinct names separated by commas, for example ph,en,lo")
    setup_logging(args.verbose)
    return plot_file(args.csv, channels, args.save, args.show, args.title)


if __name__ == "__main__":
    sys.exit(main())
