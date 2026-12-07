"""Loop timing as the 05_fixed_rate_loop sketch reports it: the gap between ticks, how far a tick is from its
place on an ideal grid, and what a run of them says about jitter and drift.

Jitter is the spread of the gap around the period. Drift is error that keeps growing, so the loop's average rate
is not the rate it was asked for. They are different faults with different fixes. The numbers must come from a
clock on the board: gaps between host timestamps include USB and operating system jitter.
"""

from __future__ import annotations

import math
import statistics
from collections.abc import Sequence
from dataclasses import dataclass

JITTER_PERCENTILE = 0.90  # Of |gap - period|. Low enough to ignore the occasional stall, high enough to see a wobble.


@dataclass(frozen=True)
class IntervalStats:
    """What a list of tick gaps says. All times in microseconds."""

    count: int
    mean_us: float
    std_us: float
    min_us: float
    max_us: float
    jitter_us: float  # 90th percentile of |gap - period|: the usual wobble, not the worst stall.

    @property
    def rate_hz(self) -> float:
        """The loop's average rate, from the mean gap."""

        return rate_hz_from_period_us(self.mean_us)


def _check_finite(values: Sequence[float], name: str) -> None:
    if not values:
        raise ValueError(f"{name} is empty")
    if any(not math.isfinite(value) for value in values):
        raise ValueError(f"{name} has a value that is not finite")


def period_us_from_rate_hz(rate_hz: float) -> float:
    """The period of a loop that runs at `rate_hz`."""

    if not (math.isfinite(rate_hz) and rate_hz > 0):
        raise ValueError(f"rate_hz must be a finite number > 0, got {rate_hz}")
    return 1_000_000.0 / rate_hz


def rate_hz_from_period_us(period_us: float) -> float:
    """The rate of a loop whose ticks are `period_us` apart."""

    if not (math.isfinite(period_us) and period_us > 0):
        raise ValueError(f"period_us must be a finite number > 0, got {period_us}")
    return 1_000_000.0 / period_us


def percentile(values: Sequence[float], fraction: float) -> float:
    """The value at `fraction` (0 to 1) of the sorted list, linearly interpolated between neighbours."""

    _check_finite(values, "values")
    if not 0 <= fraction <= 1:
        raise ValueError(f"fraction must be within 0 to 1, got {fraction}")
    ordered = sorted(values)
    if fraction == 0:
        return ordered[0]
    if fraction == 1:
        return ordered[-1]
    position = fraction * (len(ordered) - 1)
    low = math.floor(position)
    high = math.ceil(position)
    weight = position - low
    below, above = ordered[low], ordered[high]
    if (below < 0) == (above < 0):
        return (
            below + (above - below) * weight
        )  # Same sign: the difference cannot overflow, and equal values stay exact.
    return (
        below * (1 - weight) + above * weight
    )  # Opposite signs: the difference could overflow, a weighted sum cannot.


def interval_stats(gaps_us: Sequence[float], period_us: float) -> IntervalStats:
    """Mean, spread, extremes and jitter of the gaps between ticks, judged against the period asked for."""

    _check_finite(gaps_us, "gaps_us")
    if not (math.isfinite(period_us) and period_us > 0):
        raise ValueError(f"period_us must be a finite number > 0, got {period_us}")
    deviations = [abs(gap - period_us) for gap in gaps_us]
    return IntervalStats(
        count=len(gaps_us),
        mean_us=statistics.fmean(gaps_us),
        std_us=statistics.pstdev(gaps_us),
        min_us=min(gaps_us),
        max_us=max(gaps_us),
        jitter_us=percentile(deviations, JITTER_PERCENTILE),
    )


def drift_us_per_tick(errors_us: Sequence[float]) -> float:
    """The trend of the error from the ideal grid, in microseconds per tick: a least-squares slope.

    Zero for a loop that keeps its rate, however much each tick wobbles. A loop that adds 4 ms to every tick
    reads 4000.
    """

    _check_finite(errors_us, "errors_us")
    if len(errors_us) < 2:
        raise ValueError("need at least two errors to find a trend")
    return statistics.linear_regression(range(len(errors_us)), errors_us).slope
