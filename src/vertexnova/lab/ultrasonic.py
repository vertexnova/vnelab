"""Time of flight for the 09_ultrasonic sketch: echo time to distance, the speed of sound, and a fit from marks.

An HC-SR04 sends a burst of 40 kHz sound and holds its Echo pin high until the reflection returns. The pulse is the
round trip, so the distance is half of it times the speed of sound. That speed depends on the air's temperature,
which is why a fit against tape-measured marks gives a speed you can compare with the room.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

BOARD_SPEED_M_S = 343  # The sketch's kSoundMps: dry air at about 20 C, a whole number so the Uno can use longs.
ECHO_TIMEOUT_US = 30000  # kEchoTimeoutUs: about 5 m of round trip. The HC-SR04 is rated to about 4 m.
NEAR_MM = 200  # kNearMm: nearer than this, the red LED.
FAR_MM = 300  # kFarMm: farther than this, the green LED. Between the two, the LED stays as it was.


@dataclass(frozen=True)
class RangeFit:
    """A straight line through the marks: echo_us = 2 * distance / speed + offset_us."""

    speed_m_s: float
    offset_us: float
    rms_mm: float  # How far the marks sit from the line, in millimetres of distance.


def speed_of_sound_m_s(temp_c: float) -> float:
    """The speed of sound in dry air, by the usual straight-line rule: 331.3 m/s at 0 C, 0.606 m/s more per degree.
    Humidity adds a little. Good to well under 1 percent from -20 to 40 C."""

    if not (math.isfinite(temp_c) and -40.0 <= temp_c <= 60.0):
        raise ValueError(f"temp_c must be a finite number from -40 to 60, got {temp_c}")
    return 331.3 + 0.606 * temp_c


def echo_us_to_mm(echo_us: float, speed_m_s: float = BOARD_SPEED_M_S) -> float:
    """The distance to the target for a round trip of `echo_us`: half the path, at `speed_m_s`."""

    if not (math.isfinite(echo_us) and echo_us >= 0):
        raise ValueError(f"echo_us must be a finite number >= 0, got {echo_us}")
    if not (math.isfinite(speed_m_s) and speed_m_s > 0):
        raise ValueError(f"speed_m_s must be a finite number > 0, got {speed_m_s}")
    return echo_us * speed_m_s / 2000.0


def board_mm(median_us: int) -> int:
    """The sketch's `mm`: `md * 343 / 2000` in long arithmetic, which drops the fraction."""

    if median_us < 0 or median_us != int(median_us):
        raise ValueError(f"median_us must be a whole number >= 0, got {median_us}")
    return int(median_us) * BOARD_SPEED_M_S // 2000


def obstacle_near(was_near: bool, median_us: int, near_mm: int = NEAR_MM, far_mm: int = FAR_MM) -> bool:
    """The sketch's LED rule: True lights red, False lights green.

    Two thresholds, not one (a Schmitt trigger): red below `near_mm`, green above `far_mm`, and in between the LED
    keeps what it showed. A target sitting at one threshold would otherwise flip the LED on every ping. No reading
    (`median_us` 0) is red: the sensor cannot tell open space from a soft target or a loose wire, so it fails safe.
    """

    if not 0 < near_mm <= far_mm:
        raise ValueError(f"need 0 < near_mm <= far_mm, got {near_mm} and {far_mm}")
    if median_us == 0:
        return True
    mm = board_mm(median_us)
    if mm < near_mm:
        return True
    if mm > far_mm:
        return False
    return was_near


def fit_speed_and_offset(distances_m: Sequence[float], echo_us: Sequence[float]) -> RangeFit:
    """The least-squares line through (distance, echo time) pairs.

    The slope is the round-trip time per metre, 2 / speed. The offset is the time the module adds whatever the
    distance (the burst, the detector's threshold), plus any error in where you put the zero of the tape.
    """

    if len(distances_m) != len(echo_us):
        raise ValueError(f"{len(distances_m)} distances but {len(echo_us)} echo times")
    for value in (*distances_m, *echo_us):
        if not math.isfinite(value):
            raise ValueError(f"every value must be finite, got {value}")
    if len(set(distances_m)) < 2:
        raise ValueError("a fit needs at least two different distances")
    count = len(distances_m)
    mean_d = sum(distances_m) / count
    mean_t = sum(echo_us) / count
    spread = sum((d - mean_d) ** 2 for d in distances_m)
    slope_us_per_m = sum((d - mean_d) * (t - mean_t) for d, t in zip(distances_m, echo_us, strict=True)) / spread
    if slope_us_per_m <= 0:
        raise ValueError(f"the echo time must grow with distance, got {slope_us_per_m:.1f} us per m")
    offset_us = mean_t - slope_us_per_m * mean_d
    speed_m_s = 2e6 / slope_us_per_m
    residuals = [t - (slope_us_per_m * d + offset_us) for d, t in zip(distances_m, echo_us, strict=True)]
    rms_us = math.sqrt(sum(r * r for r in residuals) / count)
    return RangeFit(speed_m_s, offset_us, echo_us_to_mm(rms_us, speed_m_s))
