"""01_arduino/05_fixed_rate_loop: replay a logged run of four loop schedulers and check it against a model, no hardware.

Reads data/run.csv (recorded from the Uno with `vnelab-log`). Every stretch of lines with the same `mode` is one
scheduler running the same fake work. For each it prints the average rate, the jitter, the drift of the error from
the ideal grid, and the rate the host saw. It then checks that the run says what the schedulers should do:
`delay()` runs slow, `last = now` drifts late, `next += period` keeps the rate, and `micros()` is steadier than
`millis()`. `--plot` draws the run and `--save` writes the picture. It checks a recording. It does not talk to a board.
"""

from __future__ import annotations

import argparse
import statistics
import sys
from dataclasses import dataclass
from pathlib import Path

from vertexnova.lab.plot import plot_channels
from vertexnova.lab.telemetry import load_csv
from vertexnova.lab.timing import (
    IntervalStats,
    drift_us_per_tick,
    interval_stats,
    percentile,
    period_us_from_rate_hz,
    rate_hz_from_period_us,
)

DEFAULT_CSV = Path(__file__).resolve().parent / "data" / "run.csv"
EXPECTED_LABELS = ("mode", "dt_us", "err_us", "work_us")
DEFAULT_RATE_HZ = 50.0  # The sketch's kRateHz.
MODE_NAMES = {
    0: "delay()",
    1: "millis, last = now",
    2: "millis, next += period",
    3: "micros, next += period",
}
SKIP_LINES = 2  # The first lines of a mode straddle the switch from the one before.
MIN_LINES = 10  # A stretch shorter than this says too little to judge.
RATE_TOLERANCE = 0.01  # A loop that keeps its rate averages within this fraction of the period.
DRIFT_TOLERANCE_US = 20.0  # A loop that keeps its rate has a drift under this many microseconds per tick.
DRIFT_LATE_US = 50.0  # A loop that loses time on every late tick drifts at least this much per tick.
DELAY_EXTRA_TOLERANCE = 0.25  # delay() adds the work and the printing: at most this fraction of a period more.
HOST_RATE_TOLERANCE = 0.02  # The host counts the same lines: its rate may differ from the board's by this fraction.


@dataclass(frozen=True)
class Stretch:
    """One uninterrupted run of a scheduler: the lines from `start` up to `stop` in the CSV."""

    mode: int
    start: int
    stop: int


def _stretches(rows: list[dict[str, float]]) -> list[Stretch]:
    found: list[Stretch] = []
    for index, row in enumerate(rows):
        mode = int(row["mode"])
        if found and found[-1].mode == mode:
            found[-1] = Stretch(mode, found[-1].start, index + 1)
        else:
            found.append(Stretch(mode, index, index + 1))
    return found


@dataclass(frozen=True)
class Summary:
    mode: int
    lines: int
    stats: IntervalStats
    drift_us: float
    worst_error_us: float
    work_us: float
    board_rate_hz: float  # From the gaps between the kept ticks: the same intervals the host counts.
    host_rate_hz: float
    host_jitter_us: float


def _host_span_s(stretch: Stretch, times_s: list[float]) -> float:
    """Host time from the first kept line of a stretch to its last."""

    return times_s[stretch.stop - 1] - times_s[stretch.start + SKIP_LINES]


def _summarise(stretch: Stretch, times_s: list[float], rows: list[dict[str, float]], period_us: float) -> Summary:
    """The caller has checked that the stretch has more than SKIP_LINES lines and that its host span is positive.

    Raises ValueError if the gaps do not average above zero.
    """

    kept = range(stretch.start + SKIP_LINES, stretch.stop)
    gaps = [rows[i]["dt_us"] for i in kept]
    if statistics.fmean(gaps) <= 0 or statistics.fmean(gaps[1:]) <= 0:
        raise ValueError(f"dt_us must average above zero in the {MODE_NAMES[stretch.mode]} stretch")
    errors = [rows[i]["err_us"] for i in kept]
    host_gaps_us = [(times_s[i] - times_s[i - 1]) * 1e6 for i in list(kept)[1:]]
    return Summary(
        mode=stretch.mode,
        lines=len(gaps),
        stats=interval_stats(gaps, period_us),
        drift_us=drift_us_per_tick(errors),
        worst_error_us=max(abs(e) for e in errors),
        work_us=statistics.fmean(rows[i]["work_us"] for i in kept),
        board_rate_hz=rate_hz_from_period_us(statistics.fmean(gaps[1:])),
        host_rate_hz=(len(gaps) - 1) / _host_span_s(stretch, times_s),
        host_jitter_us=percentile([abs(gap - period_us) for gap in host_gaps_us], 0.90),
    )


def _plot(times_s: list[float], rows: list[dict[str, float]], save: Path | None, show: bool) -> int:
    try:
        plot_channels(times_s, rows, "05_fixed_rate_loop: one logged run", save, show)
    except ImportError:
        print("matplotlib is missing. Run: uv sync --extra plot", file=sys.stderr)
        return 2
    if save is not None:
        print(f"wrote {save}")
    return 0


def _cycles(summaries: list[Summary]) -> list[list[Summary]]:
    """The stretches split into passes through the modes: a new pass starts when the mode does not go up."""

    cycles: list[list[Summary]] = []
    for item in summaries:
        if cycles and cycles[-1][-1].mode < item.mode:
            cycles[-1].append(item)
        else:
            cycles.append([item])
    return cycles


def _check_cycle(cycle: list[Summary], where: str) -> list[str]:
    """The comparisons between modes that ran in one pass."""

    problems: list[str] = []
    by_mode = {item.mode: item for item in cycle}
    if 1 in by_mode and any(mode in by_mode for mode in (2, 3)):
        best = min(by_mode[mode].drift_us for mode in (2, 3) if mode in by_mode)
        if by_mode[1].drift_us < best + DRIFT_LATE_US:
            problems.append(
                f"{MODE_NAMES[1]}{where}: drifts {by_mode[1].drift_us:+.0f} us per tick, it should lose time"
            )
    if 2 in by_mode and 3 in by_mode and by_mode[3].stats.jitter_us >= by_mode[2].stats.jitter_us:
        problems.append(f"micros() is not steadier than millis(){where}: check the clock the sketch schedules from")
    return problems


def _check(summaries: list[Summary], period_us: float) -> list[str]:
    """What the run says that the model does not allow. An empty list is a good run."""

    problems: list[str] = []
    for item in summaries:
        name = MODE_NAMES[item.mode]
        stats = item.stats
        if abs(item.host_rate_hz - item.board_rate_hz) > HOST_RATE_TOLERANCE * item.board_rate_hz:
            problems.append(f"{name}: the host saw {item.host_rate_hz:.1f} Hz, the board {item.board_rate_hz:.1f} Hz")
        if item.mode == 0:
            floor_us = period_us + item.work_us
            if not floor_us * (1 - RATE_TOLERANCE) <= stats.mean_us <= floor_us + DELAY_EXTRA_TOLERANCE * period_us:
                problems.append(
                    f"{name}: mean gap {stats.mean_us:.0f} us, but delay() plus the work should give "
                    f"{floor_us:.0f} us or a little more"
                )
        elif item.mode in (2, 3):
            if abs(stats.mean_us - period_us) > RATE_TOLERANCE * period_us:
                problems.append(f"{name}: mean gap {stats.mean_us:.0f} us is not the period {period_us:.0f} us")
            if abs(item.drift_us) > DRIFT_TOLERANCE_US:
                problems.append(f"{name}: drifts {item.drift_us:+.0f} us per tick, it should keep its grid")
    cycles = _cycles(summaries)
    for number, cycle in enumerate(cycles, start=1):
        problems.extend(_check_cycle(cycle, f" (pass {number})" if len(cycles) > 1 else ""))
    return problems


def run(
    csv_path: Path | None = None,
    plot: bool = False,
    save: Path | None = None,
    rate_hz: float = DEFAULT_RATE_HZ,
) -> int:
    try:
        period_us = period_us_from_rate_hz(rate_hz)
    except ValueError as exc:
        print(f"bad --rate-hz: {exc}", file=sys.stderr)
        return 2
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
    except ValueError as exc:
        print(f"{path.name} is not a good run: {exc}", file=sys.stderr)
        return 1
    span_s = times_s[-1] - times_s[0]
    if span_s <= 0:
        print(f"{path.name} is not a good run: the host times do not advance", file=sys.stderr)
        return 1
    print(f"{path.name}: {len(rows)} lines over {span_s:.1f} s, {(len(rows) - 1) / span_s:.1f} lines/s on the host")
    missing = [label for label in EXPECTED_LABELS if label not in rows[0]]
    if missing:
        print(f"missing channels: {', '.join(missing)}")
        return 1
    if any(row["mode"] not in MODE_NAMES for row in rows):
        print(f"{path.name} is not a good run: mode must be one of {sorted(MODE_NAMES)}", file=sys.stderr)
        return 1

    long_enough = [stretch for stretch in _stretches(rows) if stretch.stop - stretch.start - SKIP_LINES >= MIN_LINES]
    for stretch in long_enough:
        if _host_span_s(stretch, times_s) <= 0:
            print(
                f"{path.name} is not a good run: the host times do not advance in the {MODE_NAMES[stretch.mode]} "
                f"stretch at line {stretch.start + 1}",
                file=sys.stderr,
            )
            return 1
    try:
        summaries = [_summarise(stretch, times_s, rows, period_us) for stretch in long_enough]
    except ValueError as exc:
        print(f"{path.name} is not a good run: {exc}", file=sys.stderr)
        return 1
    if len({item.mode for item in summaries}) < 2:
        print("fewer than 2 schedulers ran long enough to compare: record at least 12 s")
        return 1

    print(f"asked for {rate_hz:g} Hz, a period of {period_us:.0f} us. Times in microseconds.")
    print(" mode  scheduler                lines  mean_dt   rate  jitter    max_dt   drift  worst_err  host_Hz")
    for item in summaries:
        stats = item.stats
        print(
            f"  {item.mode:3d}  {MODE_NAMES[item.mode]:<22} {item.lines:5d}  {stats.mean_us:7.0f}  "
            f"{stats.rate_hz:5.1f}  {stats.jitter_us:6.0f}  {stats.max_us:8.0f}  {item.drift_us:+6.0f}  "
            f"{item.worst_error_us:9.0f}  {item.host_rate_hz:7.2f}"
        )
    print("jitter: 90th percentile of |dt_us - period|. drift: us the error grows per tick.")
    host = max(summaries, key=lambda item: item.mode)
    print(
        f"host view of the {MODE_NAMES[host.mode]} stretch: jitter {host.host_jitter_us:.0f} us from host "
        f"timestamps, {host.stats.jitter_us:.0f} us as the board measured it"
    )

    problems = _check(summaries, period_us)
    for problem in problems:
        print(problem)
    if plot or save is not None:
        code = _plot(times_s, rows, save, plot)
        if code:
            return code
    return 1 if problems else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--csv", type=Path, help="a logged CSV (default data/run.csv)")
    parser.add_argument("--rate-hz", type=float, default=DEFAULT_RATE_HZ, help="the sketch's kRateHz (default 50)")
    parser.add_argument("--plot", action="store_true", help="open a plot window")
    parser.add_argument("--save", type=Path, help="write the plot to this PNG")
    args = parser.parse_args()
    raise SystemExit(run(args.csv, args.plot, args.save, args.rate_hz))
