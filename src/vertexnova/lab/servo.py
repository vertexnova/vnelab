"""The command rule of the 07_servo sketch, and the servo supply as the Uno samples it.

A model of the rule, for checking a logged run. It says what pulse the sketch should command. It cannot say where
the servo's horn is: a hobby servo takes a pulse and reports nothing back.
"""

from __future__ import annotations

import math

from vertexnova.lab.analog import ADC_MAX_COUNTS, DEFAULT_REF_V, counts_to_volts

MIN_PULSE_US = 700  # The sketch's kMinPulseUs.
MAX_PULSE_US = 2300  # kMaxPulseUs.
MAX_STEP_US = 36  # kMaxStepUs, per 20 ms tick.
DEADBAND_US = 8  # kDeadbandUs.
# The nominal SG90 scale, for printing degrees. A real part differs: measure it before trusting an angle.
PULSE_AT_0_DEG_US = 600
PULSE_AT_180_DEG_US = 2400
SUPPLY_DIVIDER = 2.0  # Two equal resistors: A1 sees half the servo supply.


def target_us_from_counts(pot_counts: int) -> int:
    """The pulse the knob asks for. Whole-number arithmetic, rounding down, as on the Uno."""

    if not 0 <= pot_counts <= ADC_MAX_COUNTS or pot_counts != int(pot_counts):
        raise ValueError(f"pot_counts must be a whole number from 0 to {ADC_MAX_COUNTS}, got {pot_counts}")
    return MIN_PULSE_US + int(pot_counts) * (MAX_PULSE_US - MIN_PULSE_US) // ADC_MAX_COUNTS


def slew_us(current_us: int, target_us: int, max_step_us: int = MAX_STEP_US, deadband_us: int = DEADBAND_US) -> int:
    """One tick of the command: toward the target by at most `max_step_us`, and not at all inside the deadband."""

    if max_step_us <= 0:
        raise ValueError(f"max_step_us must be > 0, got {max_step_us}")
    if deadband_us < 0:
        raise ValueError(f"deadband_us must be >= 0, got {deadband_us}")
    error = target_us - current_us
    if abs(error) <= deadband_us:
        return current_us
    return current_us + max(-max_step_us, min(max_step_us, error))


def deg_from_pulse_us(pulse_us: float) -> float:
    """The nominal angle for a pulse width."""

    if not math.isfinite(pulse_us):
        raise ValueError(f"pulse_us must be finite, got {pulse_us}")
    return (pulse_us - PULSE_AT_0_DEG_US) * 180.0 / (PULSE_AT_180_DEG_US - PULSE_AT_0_DEG_US)


def supply_volts(counts: float, ref_v: float = DEFAULT_REF_V, divider: float = SUPPLY_DIVIDER) -> float:
    """The servo supply for a reading of the divider. `ref_v` is the Uno's own 5 V, as the meter reads it."""

    if not (math.isfinite(divider) and divider >= 1):
        raise ValueError(f"divider must be a finite number >= 1, got {divider}")
    return counts_to_volts(counts, ref_v) * divider
