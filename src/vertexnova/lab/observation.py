# ----------------------------------------------------------------------
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
# ----------------------------------------------------------------------

"""Observations and actions shared by every piece of hardware."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Image:
    """Row-major RGB image. Pixels are (r, g, b) in 0..255."""

    width: int
    height: int
    pixels: tuple[tuple[int, int, int], ...]

    def __post_init__(self) -> None:
        expected = self.width * self.height
        if self.width < 1 or self.height < 1:
            raise ValueError("image size must be positive")
        if len(self.pixels) != expected:
            raise ValueError(f"expected {expected} pixels, got {len(self.pixels)}")


@dataclass(frozen=True)
class Observation:
    images: dict[str, Image] = field(default_factory=dict)
    joints: dict[str, float] = field(default_factory=dict)


@dataclass(frozen=True)
class Action:
    joints: dict[str, float] = field(default_factory=dict)
