"""A potentiometer as an angle sensor: ADC counts to volts and degrees, a hysteresis band, and noise.

A model of the rules the 03_analog_pot sketch uses, for checking a logged run. How the real pot reads is
something only the run shows.
"""

from __future__ import annotations

import math
import statistics
from collections.abc import Sequence
from dataclasses import dataclass

ADC_MAX_COUNTS = 1023  # The Uno's ADC is 10 bits: 0 to 1023.
DEFAULT_REF_V = 5.0  # The ADC reference is the supply, nominally 5 V.


def _check_counts(counts: float, name: str = "counts") -> None:
    if not (math.isfinite(counts) and 0 <= counts <= ADC_MAX_COUNTS):
        raise ValueError(f"{name} must be within 0 to {ADC_MAX_COUNTS}, got {counts}")


def counts_to_volts(counts: float, ref_v: float = DEFAULT_REF_V) -> float:
    """Volts at the pin for an ADC reading. Right only if the reference really is `ref_v`."""

    _check_counts(counts)
    if not (math.isfinite(ref_v) and ref_v > 0):
        raise ValueError(f"ref_v must be a finite number > 0, got {ref_v}")
    return counts * ref_v / ADC_MAX_COUNTS


@dataclass(frozen=True)
class PotCalibration:
    """Two-point calibration: the counts read at 0 degrees and at `full_deg`, measured on the real pot.

    The pot may run either way: `counts_at_full` can be below `counts_at_zero`. Readings outside the two
    points extrapolate along the same line, so a reading just past an end gives a small negative angle or one
    just above `full_deg`. That is noise or a bad calibration, and the caller decides what to do with it.
    """

    counts_at_zero: float
    counts_at_full: float
    full_deg: float

    def __post_init__(self) -> None:
        _check_counts(self.counts_at_zero, "counts_at_zero")
        _check_counts(self.counts_at_full, "counts_at_full")
        if self.counts_at_zero == self.counts_at_full:
            raise ValueError("the two calibration counts must differ")
        if not (math.isfinite(self.full_deg) and self.full_deg > 0):
            raise ValueError(f"full_deg must be a finite number > 0, got {self.full_deg}")

    def to_deg(self, counts: float) -> float:
        _check_counts(counts)
        return (counts - self.counts_at_zero) / (self.counts_at_full - self.counts_at_zero) * self.full_deg

    @property
    def deg_per_count(self) -> float:
        """The angle one ADC step is worth: the resolution, before any noise."""

        return self.full_deg / abs(self.counts_at_full - self.counts_at_zero)


class Hysteresis:
    """Hold the shown value until the input moves at least `band` away from it.

    A still knob then shows one number instead of flickering between two. The price: a slow turn shows up
    in steps of `band`, and a move smaller than `band` never shows.
    """

    def __init__(self, band: float) -> None:
        if not (math.isfinite(band) and band >= 0):
            raise ValueError(f"band must be a finite number >= 0, got {band}")
        self.band = band
        self._shown: float | None = None

    def update(self, value: float) -> float:
        if not math.isfinite(value):
            raise ValueError(f"value must be finite, got {value}")
        if self._shown is None or abs(value - self._shown) >= self.band:
            self._shown = value
        return self._shown


def noise_std(samples: Sequence[float]) -> float:
    """Standard deviation of readings taken while the input is still: the noise, in the samples' unit."""

    if not samples:
        raise ValueError("no samples")
    return statistics.pstdev(samples)


def quietest_window(samples: Sequence[float], size: int, limits: tuple[float, float] | None = None) -> int:
    """Start index of the `size`-sample window with the smallest spread: the stillest stretch of a run.

    A reading pinned at an end of the ADC range has no noise because it is clipped, not because it is quiet.
    With `limits=(low, high)`, a window containing a sample at or beyond either limit is skipped.
    """

    if size < 2:
        raise ValueError(f"size must be at least 2, got {size}")
    if len(samples) < size:
        raise ValueError(f"need at least {size} samples, got {len(samples)}")
    spreads: dict[int, float] = {}
    for start in range(len(samples) - size + 1):
        window = samples[start : start + size]
        if limits is not None and (min(window) <= limits[0] or max(window) >= limits[1]):
            continue
        spreads[start] = noise_std(window)
    if not spreads:
        raise ValueError("every window touches a limit: the signal never leaves the ends of its range")
    return min(spreads, key=spreads.__getitem__)
