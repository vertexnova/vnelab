"""The bridge rules and motor estimates that the 08_dc_motor_hbridge sketch and its replay rely on."""

from __future__ import annotations

import math

import pytest

from vertexnova.lab.motor import bridge_mode, motor_volts, ramp_pwm, stall_current_a


def test_bridge_mode_follows_the_l298n_table() -> None:
    assert bridge_mode(True, False, 160) == "forward"
    assert bridge_mode(False, True, 160) == "reverse"
    assert bridge_mode(True, True, 255) == "brake"
    assert bridge_mode(False, False, 255) == "brake"  # The lower switches short the motor too.
    for in1, in2 in ((True, False), (False, True), (True, True), (False, False)):
        assert bridge_mode(in1, in2, 0) == "coast"  # Enable off: nothing drives, whatever the inputs say.


@pytest.mark.parametrize("pwm", [-1, 256, 1.5])
def test_bridge_mode_rejects_a_value_analogwrite_cannot_take(pwm: float) -> None:
    with pytest.raises(ValueError):
        bridge_mode(True, False, pwm)  # type: ignore[arg-type]


def test_ramp_limits_the_step_both_ways_and_arrives() -> None:
    assert ramp_pwm(0, 160) == 8
    assert ramp_pwm(160, 0) == 152
    assert ramp_pwm(156, 160) == 160
    assert ramp_pwm(160, 160) == 160
    assert ramp_pwm(0, 255, step=255) == 255
    pwm = 0
    ticks = 0
    while pwm != 160:
        pwm = ramp_pwm(pwm, 160)
        ticks += 1
    assert ticks == 20  # 160 / 8: a 0.4 s ramp at 50 Hz.


def test_ramp_rejects_bad_numbers() -> None:
    with pytest.raises(ValueError):
        ramp_pwm(0, 160, step=0)
    with pytest.raises(ValueError):
        ramp_pwm(0, 300)
    with pytest.raises(ValueError):
        ramp_pwm(-1, 100)


def test_motor_volts_is_the_duty_share_of_what_the_bridge_passes() -> None:
    assert motor_volts(6.0, 255) == pytest.approx(4.0)
    assert motor_volts(6.0, 0) == 0
    assert motor_volts(8.4, 160) == pytest.approx(6.4 * 160 / 255)
    assert motor_volts(1.5, 255) == 0  # Below the bridge drop nothing reaches the motor.
    assert motor_volts(6.0, 255, drop_v=0.0) == pytest.approx(6.0)


def test_motor_volts_rejects_bad_numbers() -> None:
    for bad in (-1.0, math.nan, math.inf):
        with pytest.raises(ValueError):
            motor_volts(bad, 100)
        with pytest.raises(ValueError):
            motor_volts(6.0, 100, drop_v=bad)
    with pytest.raises(ValueError):
        motor_volts(6.0, 300)


def test_stall_current_is_volts_over_winding_resistance() -> None:
    assert stall_current_a(6.0, 3.0) == pytest.approx(2.0)
    assert stall_current_a(0.0, 3.0) == 0
    for volts, ohm in ((-1.0, 3.0), (6.0, 0.0), (6.0, -2.0), (math.nan, 3.0), (6.0, math.inf)):
        with pytest.raises(ValueError):
            stall_current_a(volts, ohm)
