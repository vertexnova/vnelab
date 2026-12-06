"""Potentiometer rules that the 03_analog_pot sketch relies on."""

from __future__ import annotations

import math

import pytest

from vertexnova.lab.analog import (
    ADC_MAX_COUNTS,
    Hysteresis,
    PotCalibration,
    counts_to_volts,
    noise_std,
    quietest_window,
)


def test_counts_to_volts_ends_and_middle() -> None:
    assert counts_to_volts(0) == 0.0
    assert counts_to_volts(ADC_MAX_COUNTS) == pytest.approx(5.0)
    assert counts_to_volts(511.5) == pytest.approx(2.5)
    assert counts_to_volts(ADC_MAX_COUNTS, ref_v=4.9) == pytest.approx(4.9)


@pytest.mark.parametrize("counts", [-1, 1024, math.nan, math.inf])
def test_counts_to_volts_rejects_impossible_counts(counts: float) -> None:
    with pytest.raises(ValueError):
        counts_to_volts(counts)


@pytest.mark.parametrize("ref_v", [0.0, -5.0, math.nan])
def test_counts_to_volts_rejects_a_bad_reference(ref_v: float) -> None:
    with pytest.raises(ValueError):
        counts_to_volts(100, ref_v=ref_v)


def test_calibration_ends_middle_and_resolution() -> None:
    cal = PotCalibration(counts_at_zero=10, counts_at_full=1010, full_deg=270)
    assert cal.to_deg(10) == 0.0
    assert cal.to_deg(1010) == pytest.approx(270.0)
    assert cal.to_deg(510) == pytest.approx(135.0)
    assert cal.deg_per_count == pytest.approx(0.27)


def test_calibration_for_a_pot_that_runs_backwards() -> None:
    cal = PotCalibration(counts_at_zero=1015, counts_at_full=8, full_deg=270)
    assert cal.to_deg(1015) == 0.0
    assert cal.to_deg(8) == pytest.approx(270.0)
    assert cal.to_deg(511.5) == pytest.approx(135.0)
    assert cal.deg_per_count > 0


def test_calibration_extrapolates_past_the_ends() -> None:
    cal = PotCalibration(counts_at_zero=10, counts_at_full=1010, full_deg=270)
    assert cal.to_deg(5) < 0
    assert cal.to_deg(1015) > 270


@pytest.mark.parametrize(
    ("zero", "full", "deg"),
    [(500, 500, 270), (0, 1023, 0), (0, 1023, -10), (0, 1023, math.nan), (-1, 1023, 270), (0, 2000, 270)],
)
def test_calibration_rejects_bad_values(zero: float, full: float, deg: float) -> None:
    with pytest.raises(ValueError):
        PotCalibration(counts_at_zero=zero, counts_at_full=full, full_deg=deg)


def test_hysteresis_holds_until_the_band() -> None:
    shown = Hysteresis(band=2.0)
    assert shown.update(100.0) == 100.0  # The first value is shown at once.
    assert shown.update(101.99) == 100.0  # 1.99 away: held.
    assert shown.update(98.01) == 100.0
    assert shown.update(102.0) == 102.0  # 2.00 away: moves.
    assert shown.update(100.0) == 100.0  # 2.00 back: moves.


def test_hysteresis_zero_band_follows_every_change() -> None:
    shown = Hysteresis(band=0.0)
    assert [shown.update(v) for v in (1.0, 1.1, 1.05)] == [1.0, 1.1, 1.05]


@pytest.mark.parametrize("band", [-1.0, math.nan, math.inf])
def test_hysteresis_rejects_a_bad_band(band: float) -> None:
    with pytest.raises(ValueError):
        Hysteresis(band)


def test_hysteresis_rejects_a_non_finite_value() -> None:
    with pytest.raises(ValueError):
        Hysteresis(2.0).update(math.nan)


def test_noise_std() -> None:
    assert noise_std([512.0] * 10) == 0.0
    assert noise_std([511.0, 513.0]) == pytest.approx(1.0)
    with pytest.raises(ValueError):
        noise_std([])


def test_quietest_window_finds_the_still_stretch() -> None:
    turning = [float(v) for v in range(0, 400, 20)]  # 20 samples, moving
    still = [500.0, 501.0, 500.0, 500.0, 501.0, 500.0]  # 6 samples, nearly still
    samples = turning + still + turning
    assert quietest_window(samples, size=5) in (20, 21)


def test_quietest_window_rejects_bad_sizes() -> None:
    with pytest.raises(ValueError):
        quietest_window([1.0, 2.0], size=1)
    with pytest.raises(ValueError):
        quietest_window([1.0, 2.0], size=3)


def test_quietest_window_skips_samples_pinned_at_a_limit() -> None:
    clipped = [0.0] * 10  # Dead quiet, but only because the ADC is pinned at its floor.
    still = [500.0, 500.4, 499.6, 500.2, 499.8]
    moving = [float(100 * i) for i in range(1, 8)]
    samples = clipped + moving + still
    assert quietest_window(samples, size=5) == 0
    assert quietest_window(samples, size=5, limits=(0.0, 1023.0)) == len(clipped) + len(moving)


def test_quietest_window_rejects_a_signal_that_never_leaves_its_limits() -> None:
    with pytest.raises(ValueError, match="limit"):
        quietest_window([0.0] * 10, size=5, limits=(0.0, 1023.0))
