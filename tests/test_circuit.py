"""LED circuit rules: Ohm's law, the current limits, and bad input."""

from __future__ import annotations

import math

import pytest

from vertexnova.lab.circuit import (
    MAX_CURRENT_MA,
    MIN_VISIBLE_MA,
    led_circuit,
    led_current_ma,
)


@pytest.mark.parametrize(
    ("supply_v", "resistor_ohms", "forward_v", "expected_ma"),
    [
        (5.0, 1000, 2.0, 3.0),
        (5.0, 220, 2.0, 13.636),
        (5.0, 10_000, 2.0, 0.3),
        (5.0, 220, 3.0, 9.091),  # blue or white LED
        (3.0, 1000, 3.0, 0.0),  # supply equals the LED drop: no current
        (2.0, 1000, 3.0, 0.0),  # supply below the LED drop: clamped to zero
    ],
)
def test_led_current_is_ohms_law(supply_v: float, resistor_ohms: float, forward_v: float, expected_ma: float) -> None:
    assert led_current_ma(supply_v, resistor_ohms, forward_v) == pytest.approx(expected_ma, abs=0.001)


def test_good_circuits_are_lit_and_report_their_current() -> None:
    for ohms in (330, 1000):
        result = led_circuit(5.0, ohms, short=False)
        assert result.lit
        assert result.fault is None
        assert result.current_ma is not None
        assert MIN_VISIBLE_MA <= result.current_ma <= MAX_CURRENT_MA


def test_resistor_boundary_is_20_ma() -> None:
    at_limit = led_circuit(5.0, 150, short=False)
    assert at_limit.lit
    assert at_limit.current_ma == 20.0
    over = led_circuit(5.0, 149, short=False)
    assert not over.lit
    assert over.fault == "overcurrent"
    assert over.current_ma is not None
    assert over.current_ma > MAX_CURRENT_MA


@pytest.mark.parametrize("ohms", [10_000, 220_000])
def test_a_large_resistor_is_dim_not_lit(ohms: float) -> None:
    result = led_circuit(5.0, ohms, short=False)
    assert not result.lit
    assert result.fault == "dim"
    assert result.current_ma is not None
    assert result.current_ma < MIN_VISIBLE_MA


def test_missing_or_zero_ohm_resistor_is_a_resistor_fault() -> None:
    assert led_circuit(5.0, None, short=False).fault == "resistor"
    assert led_circuit(5.0, 0, short=False).fault == "resistor"


def test_a_short_wins_over_every_other_fault() -> None:
    assert led_circuit(12.0, None, short=True).fault == "short"
    assert led_circuit(5.0, 220, short=True).fault == "short"


def test_supply_outside_3_to_5_5_v_is_a_supply_fault() -> None:
    assert led_circuit(12.0, 220, short=False).fault == "supply"
    assert led_circuit(2.9, 1000, short=False).fault == "supply"
    assert led_circuit(5.6, 1000, short=False).fault == "supply"
    assert led_circuit(3.0, 220, short=False, forward_v=2.0).lit
    assert led_circuit(5.5, 1000, short=False).lit


def test_supply_equal_to_the_led_drop_is_dim() -> None:
    result = led_circuit(3.0, 1000, short=False, forward_v=3.0)
    assert result.fault == "dim"
    assert result.current_ma == 0.0


@pytest.mark.parametrize(
    "kwargs",
    [
        {"supply_v": math.nan, "resistor_ohms": 1000},
        {"supply_v": math.inf, "resistor_ohms": 1000},
        {"supply_v": 5.0, "resistor_ohms": -1},
        {"supply_v": 5.0, "resistor_ohms": math.nan},
        {"supply_v": 5.0, "resistor_ohms": 1000, "forward_v": 0},
        {"supply_v": 5.0, "resistor_ohms": 1000, "forward_v": -2.0},
        {"supply_v": -5.0, "resistor_ohms": 1000},
        {"supply_v": -5.0, "resistor_ohms": None},
    ],
)
def test_bad_numbers_raise_value_error(kwargs: dict[str, float]) -> None:
    with pytest.raises(ValueError):
        led_circuit(short=False, **kwargs)


def test_zero_supply_is_a_supply_fault_not_an_error() -> None:
    assert led_circuit(0.0, 1000, short=False).fault == "supply"


def test_current_rejects_a_negative_supply_or_forward_voltage() -> None:
    with pytest.raises(ValueError):
        led_current_ma(-5.0, 1000)
    with pytest.raises(ValueError):
        led_current_ma(5.0, 1000, forward_v=-2.0)


def test_current_rejects_a_non_positive_resistor() -> None:
    with pytest.raises(ValueError):
        led_current_ma(5.0, 0)
    with pytest.raises(ValueError):
        led_current_ma(5.0, -10)
