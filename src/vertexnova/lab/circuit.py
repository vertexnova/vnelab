"""Bench rules for an LED and a series resistor on a 5 V board pin: safe to power, and visible?

A model, not a measurement. It applies Ohm's law to the numbers it is given. Whether the real LED
lights is something only the hardware can show.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

MIN_SUPPLY_V = 3.0
MAX_SUPPLY_V = 5.5
MAX_CURRENT_MA = 20.0  # An Uno pin is good for about 20 mA, 40 mA absolute.
MIN_VISIBLE_MA = 0.5  # Rule of thumb: below this a standard LED is hard to see.
DEFAULT_FORWARD_V = 2.0  # Red LED. Green is about 2 to 3 V, blue and white about 3 V.


@dataclass(frozen=True)
class CircuitResult:
    """`lit` is True when the circuit is safe to power and the LED should be visible.

    `fault` is None, or one of: short, resistor, supply, overcurrent, dim.
    `current_ma` is set once the current could be computed.
    """

    lit: bool
    fault: str | None
    current_ma: float | None = None


def led_current_ma(supply_v: float, resistor_ohms: float, forward_v: float = DEFAULT_FORWARD_V) -> float:
    """Current through an LED and a series resistor, in milliamps. Zero if the supply is under the LED drop."""

    _require_finite(supply_v=supply_v, resistor_ohms=resistor_ohms, forward_v=forward_v)
    if supply_v < 0:
        raise ValueError(f"supply_v must not be negative, got {supply_v}")
    if forward_v < 0:
        raise ValueError(f"forward_v must not be negative, got {forward_v}")
    if resistor_ohms <= 0:
        raise ValueError(f"resistor_ohms must be positive, got {resistor_ohms}")
    return max(0.0, 1000.0 * (supply_v - forward_v) / resistor_ohms)


def led_circuit(
    supply_v: float,
    resistor_ohms: float | None,
    short: bool,
    forward_v: float = DEFAULT_FORWARD_V,
) -> CircuitResult:
    """Decide whether the circuit is safe to power, and whether the LED should be visible.

    Checked in order, the first problem wins:
    short, a missing or 0 ohm resistor, a supply outside 3 to 5.5 V, a current above 20 mA
    (overcurrent), a current below 0.5 mA (dim). `short` is a fact you supply, for example from a
    continuity test. Negative or non-finite numbers raise ValueError.
    """

    _require_finite(supply_v=supply_v, forward_v=forward_v)
    if supply_v < 0:
        raise ValueError(f"supply_v must not be negative, got {supply_v}")
    if forward_v <= 0:
        raise ValueError(f"forward_v must be positive, got {forward_v}")
    if resistor_ohms is not None:
        _require_finite(resistor_ohms=resistor_ohms)
        if resistor_ohms < 0:
            raise ValueError(f"resistor_ohms must not be negative, got {resistor_ohms}")

    if short:
        return CircuitResult(False, "short")
    if resistor_ohms is None or resistor_ohms == 0:
        return CircuitResult(False, "resistor")
    if supply_v < MIN_SUPPLY_V or supply_v > MAX_SUPPLY_V:
        return CircuitResult(False, "supply")

    current_ma = led_current_ma(supply_v, resistor_ohms, forward_v)
    if current_ma > MAX_CURRENT_MA:
        return CircuitResult(False, "overcurrent", current_ma)
    if current_ma < MIN_VISIBLE_MA:
        return CircuitResult(False, "dim", current_ma)
    return CircuitResult(True, None, current_ma)


def _require_finite(**values: float) -> None:
    for name, value in values.items():
        if not math.isfinite(value):
            raise ValueError(f"{name} must be a finite number, got {value}")
