"""PWM as the 04_pwm sketch uses it: duty from an `analogWrite` value, the Timer2 frequency, average volts, and
the ripple of an RC filter.

A model of the rules, for checking a logged run and a meter reading. How the pin really behaves is something
only the run and the meter show.
"""

from __future__ import annotations

import math

PWM_MAX_VALUE = 255  # `analogWrite` takes 0 to 255.
CPU_HZ = 16_000_000  # The Uno's clock.
TIMER2_PRESCALERS = (1, 8, 32, 64, 128, 256, 1024)  # Timer2 drives D3 and D11.


def _check_positive(value: float, name: str) -> None:
    if not (math.isfinite(value) and value > 0):
        raise ValueError(f"{name} must be a finite number > 0, got {value}")


def _check_duty(duty: float) -> None:
    if not (math.isfinite(duty) and 0 <= duty <= 1):
        raise ValueError(f"duty must be within 0 to 1, got {duty}")


def duty_from_value(value: float, max_value: int = PWM_MAX_VALUE) -> float:
    """The fraction of each period the pin is high for an `analogWrite` value: `value / max_value`.

    The real pin is within one step of this. At 0 and `max_value` the pin is held low or high: no edges.
    """

    if max_value <= 0:
        raise ValueError(f"max_value must be > 0, got {max_value}")
    if not (math.isfinite(value) and 0 <= value <= max_value):
        raise ValueError(f"value must be within 0 to {max_value}, got {value}")
    return value / max_value


def average_volts(duty: float, high_v: float) -> float:
    """The mean pin voltage a slow meter shows: the high level times the duty. Ideal, with no load sag."""

    _check_duty(duty)
    if not (math.isfinite(high_v) and high_v >= 0):
        raise ValueError(f"high_v must be a finite number >= 0, got {high_v}")
    return duty * high_v


def pwm_frequency_hz(prescaler: int, top: int = PWM_MAX_VALUE, phase_correct: bool = True) -> float:
    """The PWM frequency of an 8-bit Timer2 pin at a clock prescaler.

    Arduino sets Timer2 to phase-correct PWM, which counts up and then down: the period is 2 x `top` counts,
    so prescaler 64 gives 16 MHz / (64 x 510) = 490.2 Hz. Fast PWM counts up only (`top` + 1 counts per period).
    """

    if prescaler not in TIMER2_PRESCALERS:
        raise ValueError(f"prescaler must be one of {TIMER2_PRESCALERS}, got {prescaler}")
    if top <= 0:
        raise ValueError(f"top must be > 0, got {top}")
    counts_per_period = 2 * top if phase_correct else top + 1
    return CPU_HZ / (prescaler * counts_per_period)


def rc_cutoff_hz(r_ohm: float, c_farad: float) -> float:
    """The corner frequency of an RC low-pass: 1 / (2 pi R C)."""

    _check_positive(r_ohm, "r_ohm")
    _check_positive(c_farad, "c_farad")
    return 1 / (2 * math.pi * r_ohm * c_farad)


def rc_ripple_v(duty: float, high_v: float, freq_hz: float, r_ohm: float, c_farad: float) -> float:
    """Peak-to-peak ripple on an unloaded RC filter fed by a PWM pin, once it has settled.

    The capacitor charges toward `high_v` for `duty` of a period and discharges toward 0 for the rest. With
    a = exp(-duty T / tau) and b = exp(-(1 - duty) T / tau), the ripple is `high_v` x (1 - a)(1 - b) / (1 - ab).
    It falls as R x C grows. Anything that draws current from the filter (a meter on a low range, an LED)
    changes it.
    """

    _check_duty(duty)
    if not (math.isfinite(high_v) and high_v >= 0):
        raise ValueError(f"high_v must be a finite number >= 0, got {high_v}")
    _check_positive(freq_hz, "freq_hz")
    _check_positive(r_ohm, "r_ohm")
    _check_positive(c_farad, "c_farad")
    period_s = 1 / freq_hz
    tau_s = r_ohm * c_farad
    # expm1 keeps the small differences exact when tau is much longer than the period.
    charge = -math.expm1(-duty * period_s / tau_s)
    discharge = -math.expm1(-(1 - duty) * period_s / tau_s)
    cycle = -math.expm1(-period_s / tau_s)
    return high_v * charge * discharge / cycle
