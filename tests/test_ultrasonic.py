"""Time of flight, the speed of sound, and the fit that 09_ultrasonic's replay uses."""

from __future__ import annotations

import math

import pytest

from vertexnova.lab.ultrasonic import (
    board_mm,
    echo_us_to_mm,
    fit_speed_and_offset,
    obstacle_near,
    speed_of_sound_m_s,
)


def test_speed_of_sound_follows_the_air_rule() -> None:
    assert speed_of_sound_m_s(0.0) == pytest.approx(331.3)
    assert speed_of_sound_m_s(20.0) == pytest.approx(343.42)
    assert speed_of_sound_m_s(30.0) - speed_of_sound_m_s(20.0) == pytest.approx(6.06)


def test_an_echo_is_a_round_trip() -> None:
    assert echo_us_to_mm(2000.0, 343.0) == pytest.approx(343.0)  # 2 ms there and back: 343 mm away.
    assert echo_us_to_mm(0.0) == 0.0
    assert echo_us_to_mm(583.0) == pytest.approx(99.98, abs=0.01)  # About 10 cm.


def test_board_mm_drops_the_fraction_as_long_division_does() -> None:
    assert board_mm(1166) == 199  # 1166 * 343 / 2000 = 199.97
    assert board_mm(0) == 0
    assert board_mm(30000) == 5145


def test_the_fit_recovers_speed_and_offset() -> None:
    distances_m = [0.1, 0.2, 0.3, 0.5, 0.8]
    echo_us = [2e6 * d / 346.0 + 25.0 for d in distances_m]
    fit = fit_speed_and_offset(distances_m, echo_us)
    assert fit.speed_m_s == pytest.approx(346.0)
    assert fit.offset_us == pytest.approx(25.0)
    assert fit.rms_mm == pytest.approx(0.0, abs=1e-9)
    noisy = fit_speed_and_offset(distances_m, [t + e for t, e in zip(echo_us, [6, -6, 6, -6, 0], strict=True)])
    assert 0.5 < noisy.rms_mm < 1.0  # About 5 us of scatter: under a millimetre.


def test_the_led_band_holds_between_its_thresholds_and_fails_safe() -> None:
    us_at = {mm: round(mm * 2000 / 343) + 1 for mm in (150, 199, 200, 250, 300, 301, 500)}  # board_mm gives mm back.
    assert all(board_mm(us) == mm for mm, us in us_at.items())
    assert obstacle_near(False, us_at[199]) is True  # Nearer than 200 mm: red.
    assert obstacle_near(True, us_at[301]) is False  # Farther than 300 mm: green.
    for mm in (200, 250, 300):  # In the band, both thresholds included: unchanged.
        assert obstacle_near(True, us_at[mm]) is True
        assert obstacle_near(False, us_at[mm]) is False
    assert obstacle_near(False, 0) is True  # No reading: red, whatever came before.
    assert obstacle_near(False, us_at[150], near_mm=100, far_mm=120) is False
    with pytest.raises(ValueError):
        obstacle_near(True, us_at[250], near_mm=300, far_mm=200)


@pytest.mark.parametrize("temp_c", [math.nan, -41.0, 61.0])
def test_speed_of_sound_rejects_air_it_does_not_model(temp_c: float) -> None:
    with pytest.raises(ValueError):
        speed_of_sound_m_s(temp_c)


def test_bad_values_are_rejected() -> None:
    with pytest.raises(ValueError):
        echo_us_to_mm(-1.0)
    with pytest.raises(ValueError):
        echo_us_to_mm(100.0, 0.0)
    with pytest.raises(ValueError):
        board_mm(-1)
    with pytest.raises(ValueError):
        board_mm(1.5)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        fit_speed_and_offset([0.1, 0.2], [600.0])
    with pytest.raises(ValueError):
        fit_speed_and_offset([0.1, 0.1], [600.0, 601.0])
    with pytest.raises(ValueError):
        fit_speed_and_offset([0.1, 0.2], [1200.0, 600.0])  # Farther must take longer.
    with pytest.raises(ValueError):
        fit_speed_and_offset([0.1, math.inf], [600.0, 1200.0])
