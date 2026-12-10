"""The bridge rules of the 08_dc_motor_hbridge sketch, and a few motor and supply estimates.

A model of the rules, for checking a logged run and a meter reading. It says what the Uno should command: the pins
and the enable duty. It cannot say how fast the shaft turns or how much current the motor draws: the board has no
encoder or current sensor yet, so only the supply dip and your own eyes and meter show that.
"""

from __future__ import annotations

import math
from typing import Literal

PWM_MAX = 255  # `analogWrite` takes 0 to 255.
RUN_PWM = 160  # The sketch's kRunPwm: about 63 percent duty.
RAMP_STEP_PWM = 8  # kRampStepPwm, per 20 ms tick.
BRAKE_PWM = 255  # A brake needs the enable fully on.
L298N_DROP_V = 2.0  # A typical total drop across the L298N's two switches. A guide: the datasheet gives a range.

BridgeMode = Literal["forward", "reverse", "brake", "coast"]


def _check_pwm(value: int, name: str) -> None:
    if not 0 <= value <= PWM_MAX or value != int(value):
        raise ValueError(f"{name} must be a whole number from 0 to {PWM_MAX}, got {value}")


def bridge_mode(in1: bool, in2: bool, enable_pwm: int) -> BridgeMode:
    """What an L298N does for these pin levels.

    With the enable off the bridge does not drive at all and the shaft is free: coast. With it on, different inputs
    drive the motor (`IN1` high is forward), and equal inputs short the motor's own terminals together: brake. Both
    low brakes too, through the lower switches, so only the enable gives a real release.
    """

    _check_pwm(enable_pwm, "enable_pwm")
    if enable_pwm == 0:
        return "coast"
    if in1 and not in2:
        return "forward"
    if in2 and not in1:
        return "reverse"
    return "brake"


def ramp_pwm(current: int, target: int, step: int = RAMP_STEP_PWM) -> int:
    """One tick of the speed command: toward the target by at most `step`. Whole numbers, as on the Uno."""

    _check_pwm(current, "current")
    _check_pwm(target, "target")
    if step <= 0:
        raise ValueError(f"step must be > 0, got {step}")
    return current + max(-step, min(step, target - current))


def motor_volts(supply_v: float, pwm: int, drop_v: float = L298N_DROP_V) -> float:
    """The average voltage across the motor: the supply less the bridge drop, times the duty. An estimate with a
    steady supply and an ideal switch."""

    _check_pwm(pwm, "pwm")
    if not (math.isfinite(supply_v) and supply_v >= 0):
        raise ValueError(f"supply_v must be a finite number >= 0, got {supply_v}")
    if not (math.isfinite(drop_v) and drop_v >= 0):
        raise ValueError(f"drop_v must be a finite number >= 0, got {drop_v}")
    return max(0.0, supply_v - drop_v) * pwm / PWM_MAX


def stall_current_a(volts: float, winding_ohm: float) -> float:
    """The current with the shaft held still: nothing turns, so no back-EMF opposes the supply and only the winding
    resistance limits it. Measure that resistance with the meter. The real current is lower, because the pack,
    the bridge and the wires add resistance of their own."""

    if not (math.isfinite(volts) and volts >= 0):
        raise ValueError(f"volts must be a finite number >= 0, got {volts}")
    if not (math.isfinite(winding_ohm) and winding_ohm > 0):
        raise ValueError(f"winding_ohm must be a finite number > 0, got {winding_ohm}")
    return volts / winding_ohm
