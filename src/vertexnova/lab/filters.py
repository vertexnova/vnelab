"""Small filters for noisy sensor readings, in the exact form the sketches use, so a replay can repeat them.

A reading of 0 means "no reading": the sensor gave nothing this time (for the ultrasonic of 09_ultrasonic, no echo
came back before the timeout). A filter that averaged it in would report a target at zero distance, so these
filters use only the valid readings and report 0 themselves when too few are left.
"""

from __future__ import annotations

from collections.abc import Sequence


def _valid(window: Sequence[int], min_valid: int) -> list[int]:
    if not window:
        raise ValueError("window must hold at least one reading")
    if not 1 <= min_valid <= len(window) or min_valid != int(min_valid):
        raise ValueError(f"min_valid must be a whole number from 1 to {len(window)}, got {min_valid}")
    for value in window:
        if value < 0 or value != int(value):
            raise ValueError(f"readings must be whole numbers >= 0 (0 is no reading), got {value}")
    return [int(value) for value in window if value > 0]


def median_of_valid(window: Sequence[int], min_valid: int = 3) -> int:
    """The median of the valid (non-zero) readings in `window`, or 0 when fewer than `min_valid` are valid.

    With an even number of valid readings it takes the lower of the two middle ones, so the answer is always one of
    the readings and stays a whole number, as on the Uno. A single wild reading never reaches the output: it sorts to
    one end. The price is delay: on a steady ramp the median of 5 trails the newest reading by 2 readings.
    """

    valid = sorted(_valid(window, min_valid))
    if len(valid) < min_valid:
        return 0
    return valid[(len(valid) - 1) // 2]


def mean_of_valid(window: Sequence[int], min_valid: int = 3) -> float:
    """The mean of the valid readings in `window`, or 0.0 when fewer than `min_valid` are valid.

    The same window and the same rule for missing readings as `median_of_valid`, for comparison: one wild reading
    moves the mean by a fifth of its error on a window of 5.
    """

    valid = _valid(window, min_valid)
    if len(valid) < min_valid:
        return 0.0
    return sum(valid) / len(valid)
