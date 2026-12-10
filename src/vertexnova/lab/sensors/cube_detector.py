# ----------------------------------------------------------------------
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
# ----------------------------------------------------------------------

"""A red-blob box on the camera image. This is the classical check beside the policy."""

from __future__ import annotations

from dataclasses import dataclass

from vertexnova.lab.observation import Image


@dataclass(frozen=True)
class Box:
    x: int
    y: int
    width: int
    height: int


def detect_red(image: Image) -> Box | None:
    """Bounding box of pixels that are clearly red. None when the cube is absent."""

    hits: list[tuple[int, int]] = []
    for index, (red, green, blue) in enumerate(image.pixels):
        if red > 150 and red > green + 40 and red > blue + 40:
            x = index % image.width
            y = index // image.width
            hits.append((x, y))
    if not hits:
        return None
    xs = [point[0] for point in hits]
    ys = [point[1] for point in hits]
    left, right = min(xs), max(xs)
    top, bottom = min(ys), max(ys)
    return Box(x=left, y=top, width=right - left + 1, height=bottom - top + 1)
