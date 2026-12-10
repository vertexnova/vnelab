"""The filters that the sketches run and their replays repeat."""

from __future__ import annotations

import pytest

from vertexnova.lab.filters import mean_of_valid, median_of_valid


def test_the_median_ignores_one_wild_reading_and_the_mean_does_not() -> None:
    window = [1160, 1162, 4000, 1161, 1163]
    assert median_of_valid(window) == 1162
    assert mean_of_valid(window) == pytest.approx(1729.2)


def test_missing_readings_are_left_out_and_too_few_give_no_reading() -> None:
    assert median_of_valid([1160, 0, 1170, 1165, 0]) == 1165  # Three valid: the middle one.
    assert median_of_valid([1160, 0, 1170, 1165, 1180]) == 1165  # Four valid: the lower middle, a real reading.
    assert median_of_valid([1160, 0, 0, 1165, 0]) == 0  # Two valid of five: not enough.
    assert median_of_valid([1160, 0, 0, 1165, 0], min_valid=2) == 1160
    assert median_of_valid([0, 0, 0, 0, 0]) == 0
    assert mean_of_valid([1160, 0, 1170, 1165, 0]) == pytest.approx(1165.0)
    assert mean_of_valid([1160, 0, 0, 0, 0]) == 0.0


def test_the_median_trails_a_steady_ramp_by_half_the_window() -> None:
    ramp = list(range(1000, 1200, 10))
    medians = [median_of_valid(ramp[i - 4 : i + 1]) for i in range(4, len(ramp))]
    assert medians == ramp[2:-2]  # Two readings behind the newest one.


@pytest.mark.parametrize(
    ("window", "min_valid"),
    [([], 1), ([1, 2, 3], 0), ([1, 2, 3], 4), ([1, -2, 3], 1), ([1, 2.5, 3], 1), ([1, 2, 3], 1.5)],
)
def test_filters_reject_bad_input(window: list[float], min_valid: float) -> None:
    with pytest.raises(ValueError):
        median_of_valid(window, min_valid)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        mean_of_valid(window, min_valid)  # type: ignore[arg-type]
