"""01_arduino/01_button: the debounce rule on a synthetic bouncing button, no hardware.

Builds three presses, each with contact bounce on the way down and on the way up, and runs the same rule as
the sketch over them. It verifies the algorithm, not your button: the two LEDs on the board are the
hardware proof.
"""

from __future__ import annotations

from vertexnova.lab.debounce import Debouncer

STABLE_MS = 20.0
STEP_MS = 0.1  # Sample every 0.1 ms, far faster than the contacts bounce.

# (start_ms, level) segments. Each press bounces on the way down (about 2 ms) and on the way up.
PRESSES = [
    [
        (100.0, True),
        (100.4, False),
        (101.1, True),
        (101.9, False),
        (102.6, True),
        (300.0, False),
        (300.5, True),
        (301.3, False),
    ],
    [(500.0, True), (500.3, False), (500.9, True), (700.0, False), (700.4, True), (700.8, False)],
    [
        (900.0, True),
        (900.6, False),
        (901.5, True),
        (902.0, False),
        (902.8, True),
        (1100.0, False),
        (1100.7, True),
        (1101.2, False),
    ],
]
END_MS = 1300.0


def _trace() -> list[tuple[float, bool]]:
    """Level at every STEP_MS, from the segment list. The button starts released."""

    changes = sorted((t, level) for press in PRESSES for t, level in press)
    samples: list[tuple[float, bool]] = []
    level = False
    index = 0
    steps = int(END_MS / STEP_MS)
    for step in range(steps + 1):
        t = round(step * STEP_MS, 6)
        while index < len(changes) and changes[index][0] <= t:
            level = changes[index][1]
            index += 1
        samples.append((t, level))
    return samples


def run(stable_ms: float = STABLE_MS) -> int:
    samples = _trace()
    debouncer = Debouncer(stable_ms)
    raw_presses = 0
    accepted = 0
    previous = False
    for t, level in samples:
        if level and not previous:
            raw_presses += 1  # Every raw rising edge, bounce included: what the onboard LED trusts.
        previous = level
        if debouncer.update(t, level):
            accepted += 1

    print(f"synthetic trace: {len(PRESSES)} pushes, {len(samples)} samples, window {stable_ms:g} ms")
    print(f"raw presses (no debounce): {raw_presses}")
    print(f"debounced presses: {accepted}")
    print("model only: the two LEDs on the board are the hardware proof")
    if accepted != len(PRESSES) or raw_presses <= accepted:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
