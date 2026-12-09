"""The command rule and supply conversion that the 07_servo sketch and its replay rely on."""

from __future__ import annotations

import math

import pytest

from vertexnova.lab.servo import deg_from_pulse_us, slew_us, supply_volts, target_us_from_counts


def test_target_spans_the_pulse_range_and_rounds_down_like_the_uno() -> None:
    assert target_us_from_counts(0) == 700
    assert target_us_from_counts(1023) == 2300
    assert target_us_from_counts(512) == 700 + 512 * 1600 // 1023 == 1500
    assert target_us_from_counts(1) == 701


@pytest.mark.parametrize("counts", [-1, 1024, 1.5])
def test_target_rejects_a_value_the_adc_cannot_give(counts: float) -> None:
    with pytest.raises(ValueError):
        target_us_from_counts(counts)  # type: ignore[arg-type]


def test_slew_limits_the_step_and_ignores_the_deadband() -> None:
    assert slew_us(1000, 2000) == 1036
    assert slew_us(2000, 1000) == 1964
    assert slew_us(1000, 1020) == 1020  # Closer than a step: arrives.
    assert slew_us(1000, 1008) == 1000  # Inside the deadband.
    assert slew_us(1000, 992) == 1000
    assert slew_us(1000, 1009) == 1009
    assert slew_us(1000, 2000, max_step_us=5000) == 2000


def test_slew_rejects_a_step_that_cannot_move() -> None:
    with pytest.raises(ValueError):
        slew_us(1000, 2000, max_step_us=0)
    with pytest.raises(ValueError):
        slew_us(1000, 2000, deadband_us=-1)


def test_degrees_on_the_nominal_scale() -> None:
    assert deg_from_pulse_us(600) == 0
    assert deg_from_pulse_us(1500) == 90
    assert deg_from_pulse_us(2400) == 180
    with pytest.raises(ValueError):
        deg_from_pulse_us(math.nan)


def test_supply_volts_undoes_the_divider() -> None:
    assert supply_volts(1023, ref_v=5.0) == pytest.approx(10.0)
    assert supply_volts(511.5, ref_v=5.0) == pytest.approx(5.0)
    assert supply_volts(500, ref_v=4.8) == pytest.approx(500 * 4.8 / 1023 * 2)
    with pytest.raises(ValueError):
        supply_volts(500, ref_v=0.0)
    with pytest.raises(ValueError):
        supply_volts(500, divider=0.5)
    with pytest.raises(ValueError):
        supply_volts(2000)
