"""Bench rules for an LED before any arm is powered."""

from dataclasses import dataclass

MIN_RESISTOR_OHMS = 150
MIN_SUPPLY_V = 3.0
MAX_SUPPLY_V = 5.5


@dataclass(frozen=True)
class CircuitResult:
    lit: bool
    fault: str | None


def led_circuit(supply_v: float, resistor_ohms: float | None, short: bool) -> CircuitResult:
    """Return whether a 5 V LED circuit is safe to light.

    A short, a missing resistor, or a resistor under 150 ohm is a fault.
    The supply has to sit between 3 V and 5.5 V.
    """

    if short:
        return CircuitResult(False, "short")
    if resistor_ohms is None or resistor_ohms < MIN_RESISTOR_OHMS:
        return CircuitResult(False, "resistor")
    if supply_v < MIN_SUPPLY_V or supply_v > MAX_SUPPLY_V:
        return CircuitResult(False, "supply")
    return CircuitResult(True, None)
