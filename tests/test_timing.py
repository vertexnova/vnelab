"""Timing rules that the 05_fixed_rate_loop sketch and its replay rely on."""

from __future__ import annotations

import math
import sys

import pytest

from vertexnova.lab.timing import (
    drift_us_per_tick,
    interval_stats,
    percentile,
    period_us_from_rate_hz,
    rate_hz_from_period_us,
)


def test_period_and_rate_are_inverses() -> None:
    assert period_us_from_rate_hz(50) == pytest.approx(20_000)
    assert rate_hz_from_period_us(20_000) == pytest.approx(50)
    assert rate_hz_from_period_us(period_us_from_rate_hz(123.0)) == pytest.approx(123.0)


@pytest.mark.parametrize("value", [0, -1, math.nan, math.inf])
def test_period_and_rate_reject_values_that_are_not_positive_and_finite(value: float) -> None:
    with pytest.raises(ValueError):
        period_us_from_rate_hz(value)
    with pytest.raises(ValueError):
        rate_hz_from_period_us(value)


def test_percentile_interpolates_and_keeps_the_ends() -> None:
    assert percentile([1, 2, 3, 4, 5], 0.0) == 1
    assert percentile([1, 2, 3, 4, 5], 1.0) == 5
    assert percentile([1, 2, 3, 4, 5], 0.5) == 3
    assert percentile([0, 10], 0.25) == pytest.approx(2.5)
    assert percentile([7], 0.9) == 7
    assert percentile([5, 1, 3], 0.5) == 3  # Input order does not matter.


def test_percentile_stays_finite_for_extreme_values() -> None:
    big = sys.float_info.max
    assert percentile([-big, big], 0.0) == -big
    assert percentile([-big, big], 1.0) == big
    assert percentile([-big, big], 0.5) == 0.0
    assert math.isfinite(percentile([-big, big], 0.25))
    assert percentile([big, big, big], 0.3) == big
    assert percentile([0.1, 0.1, 0.1], 0.3) == 0.1  # Equal values stay exact.
    assert percentile([-3.0, -1.0], 0.5) == -2.0


@pytest.mark.parametrize("fraction", [-0.1, 1.1, math.nan])
def test_percentile_rejects_a_fraction_outside_0_to_1(fraction: float) -> None:
    with pytest.raises(ValueError):
        percentile([1, 2, 3], fraction)


def test_percentile_rejects_empty_and_non_finite_lists() -> None:
    with pytest.raises(ValueError):
        percentile([], 0.5)
    with pytest.raises(ValueError):
        percentile([1.0, math.nan], 0.5)


def test_interval_stats_of_a_perfect_loop() -> None:
    stats = interval_stats([20_000.0] * 10, 20_000.0)
    assert stats.count == 10
    assert stats.mean_us == 20_000.0
    assert stats.std_us == 0.0
    assert (stats.min_us, stats.max_us) == (20_000.0, 20_000.0)
    assert stats.jitter_us == 0.0
    assert stats.rate_hz == pytest.approx(50.0)


def test_interval_stats_known_series() -> None:
    stats = interval_stats([19_000.0, 21_000.0, 19_000.0, 21_000.0], 20_000.0)
    assert stats.mean_us == 20_000.0
    assert stats.std_us == pytest.approx(1_000.0)
    assert (stats.min_us, stats.max_us) == (19_000.0, 21_000.0)
    assert stats.jitter_us == pytest.approx(1_000.0)


def test_jitter_ignores_a_rare_stall_but_the_maximum_shows_it() -> None:
    gaps = [20_000.0] * 49 + [45_000.0]  # One late tick in 50: 2 percent of them, under the 90th percentile.
    stats = interval_stats(gaps, 20_000.0)
    assert stats.jitter_us == 0.0
    assert stats.max_us == 45_000.0


def test_a_slow_loop_has_a_low_rate_and_no_jitter() -> None:
    stats = interval_stats([24_000.0] * 20, 20_000.0)
    assert stats.rate_hz == pytest.approx(1e6 / 24_000)
    assert stats.std_us == 0.0
    assert stats.jitter_us == 4_000.0  # Judged against the period asked for, not the one it ran at.


def test_interval_stats_rejects_bad_input() -> None:
    with pytest.raises(ValueError):
        interval_stats([], 20_000.0)
    with pytest.raises(ValueError):
        interval_stats([20_000.0, math.inf], 20_000.0)
    with pytest.raises(ValueError):
        interval_stats([20_000.0], 0.0)
    with pytest.raises(ValueError):
        interval_stats([20_000.0], math.nan)


def test_drift_is_the_slope_of_the_error() -> None:
    assert drift_us_per_tick([0.0, 4_000.0, 8_000.0, 12_000.0]) == pytest.approx(4_000.0)
    assert drift_us_per_tick([-3.0, 5.0, -2.0, 4.0, -4.0, 6.0]) == pytest.approx(0.0, abs=2.0)  # Wobble, no trend.
    assert drift_us_per_tick([100.0, 100.0, 100.0]) == pytest.approx(0.0)  # A constant offset is not drift.


def test_drift_rejects_bad_input() -> None:
    with pytest.raises(ValueError):
        drift_us_per_tick([])
    with pytest.raises(ValueError):
        drift_us_per_tick([1.0])
    with pytest.raises(ValueError):
        drift_us_per_tick([1.0, math.nan])
