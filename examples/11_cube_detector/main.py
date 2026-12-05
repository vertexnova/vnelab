"""Task 11: draw a box on the red cube in the same image the policy sees."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _boot import install

install()

from vertexnova.lab.observation import Image
from vertexnova.lab.sensors.cube_detector import detect_red


def run() -> int:
    width, height = 8, 6
    pixels = [(20, 20, 20)] * (width * height)
    for y in range(2, 5):
        for x in range(3, 6):
            pixels[y * width + x] = (220, 30, 30)
    image = Image(width=width, height=height, pixels=tuple(pixels))
    box = detect_red(image)
    empty = detect_red(Image(width=2, height=2, pixels=((0, 0, 0),) * 4))
    print(box)
    print(f"empty={empty}")
    if box is None or empty is not None:
        return 1
    if (box.x, box.y, box.width, box.height) != (3, 2, 3, 3):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
