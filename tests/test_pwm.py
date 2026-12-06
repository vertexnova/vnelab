"""PWM rules that the 04_pwm sketch relies on."""

from __future__ import annotations

import math

import pytest

from vertexnova.lab.pwm import (
    TIMER2_PRESCALERS,
    average_volts,
    duty_from_value,
    pwm_frequency_hz,
    rc_cutoff_hz,
    rc_ripple_v,
)


def test_duty_from_value_ends_and_middle() -> None:
    assert duty_from_value(0) == 0.0
    assert duty_from_value(255) == 1.0
    assert duty_from_value(127.5) == pytest.approx(0.5)
    assert duty_from_value(64) == pytest.approx(64 / 255)


@pytest.mark.parametrize("value", [-1, 256, math.nan, math.inf])
def test_duty_from_value_rejects_values_analogwrite_cannot_take(value: float) -> None:
    with pytest.raises(ValueError):
        duty_from_value(value)


def test_duty_from_value_rejects_a_bad_maximum() -> None:
    with pytest.raises(ValueError):
        duty_from_value(1, max_value=0)


def test_average_volts_is_duty_times_the_high_level() -> None:
    assert average_volts(0.0, 4.9) == 0.0
    assert average_volts(0.5, 4.9) == pytest.approx(2.45)
    assert average_volts(1.0, 4.9) == pytest.approx(4.9)


@pytest.mark.parametrize("duty", [-0.01, 1.01, math.nan])
def test_average_volts_rejects_a_bad_duty(duty: float) -> None:
    with pytest.raises(ValueError):
        average_volts(duty, 5.0)


@pytest.mark.parametrize("high_v", [-1.0, math.nan, math.inf])
def test_average_volts_rejects_a_bad_high_level(high_v: float) -> None:
    with pytest.raises(ValueError):
        average_volts(0.5, high_v)


def test_timer2_default_is_490_hz_and_the_table_matches_the_datasheet_arithmetic() -> None:
    assert pwm_frequency_hz(64) == pytest.approx(490.196, abs=1e-3)
    expected = {1: 31372.5, 8: 3921.57, 32: 980.39, 64: 490.196, 128: 245.098, 256: 122.549, 1024: 30.637}
    for prescaler in TIMER2_PRESCALERS:
        assert pwm_frequency_hz(prescaler) == pytest.approx(expected[prescaler], rel=1e-5)


def test_fast_pwm_counts_up_only() -> None:
    assert pwm_frequency_hz(64, phase_correct=False) == pytest.approx(976.5625)  # Timer0 on D5 and D6.


@pytest.mark.parametrize("prescaler", [0, 2, 4, 16, 2048])
def test_pwm_frequency_rejects_a_prescaler_timer2_does_not_have(prescaler: int) -> None:
    with pytest.raises(ValueError):
        pwm_frequency_hz(prescaler)


def test_pwm_frequency_rejects_a_bad_top() -> None:
    with pytest.raises(ValueError):
        pwm_frequency_hz(64, top=0)


def test_rc_cutoff() -> None:
    assert rc_cutoff_hz(10_000, 10e-6) == pytest.approx(1.5915, rel=1e-4)  # tau = 100 ms.


@pytest.mark.parametrize(("r_ohm", "c_farad"), [(0, 1e-6), (-1, 1e-6), (1e3, 0), (math.nan, 1e-6), (1e3, math.inf)])
def test_rc_cutoff_rejects_bad_parts(r_ohm: float, c_farad: float) -> None:
    with pytest.raises(ValueError):
        rc_cutoff_hz(r_ohm, c_farad)


def test_rc_ripple_falls_as_the_capacitor_grows() -> None:
    small = rc_ripple_v(0.5, 5.0, 490.2, 10_000, 0.1e-6)
    medium = rc_ripple_v(0.5, 5.0, 490.2, 10_000, 1e-6)
    large = rc_ripple_v(0.5, 5.0, 490.2, 10_000, 10e-6)
    assert small > medium > large > 0
    assert large == pytest.approx(5.0 * 0.25 / (490.2 * 10_000 * 10e-6), rel=0.01)  # d(1-d) / (f R C) when small.


def test_rc_ripple_is_largest_at_half_duty_and_zero_at_the_ends() -> None:
    args = (4.9, 30.6, 10_000, 1e-6)
    assert rc_ripple_v(0.0, *args) == 0.0
    assert rc_ripple_v(1.0, *args) == 0.0
    assert rc_ripple_v(0.5, *args) > rc_ripple_v(0.1, *args)
    assert rc_ripple_v(0.5, *args) > rc_ripple_v(0.9, *args)


def test_rc_ripple_without_a_filter_is_the_whole_swing() -> None:
    # A tiny R x C cannot smooth anything: the pin voltage swings the full high level.
    assert rc_ripple_v(0.5, 5.0, 490.2, 1.0, 1e-12) == pytest.approx(5.0, rel=1e-6)


def test_rc_ripple_stays_finite_for_a_huge_time_constant() -> None:
    ripple = rc_ripple_v(0.5, 5.0, 31372.0, 1e6, 1.0)
    assert math.isfinite(ripple) and 0 < ripple < 1e-6


@pytest.mark.parametrize(
    "args",
    [
        (-0.1, 5.0, 490.0, 1e4, 1e-6),
        (0.5, -1.0, 490.0, 1e4, 1e-6),
        (0.5, 5.0, 0.0, 1e4, 1e-6),
        (0.5, 5.0, 490.0, 0.0, 1e-6),
        (0.5, 5.0, 490.0, 1e4, 0.0),
    ],
)
def test_rc_ripple_rejects_bad_arguments(args: tuple[float, float, float, float, float]) -> None:
    with pytest.raises(ValueError):
        rc_ripple_v(*args)
