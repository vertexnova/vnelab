"""Debounce a button: turn a bouncing level into one press per push.

A model, not a measurement. It applies the same rule as `samples/01_arduino/01_button/01_button.ino` to the
samples it is given. How a real button bounces is something only the hardware shows.
"""

from __future__ import annotations

import math


class Debouncer:
    """Accepts a new level only after it has held for `stable_ms`, and reports each accepted press once.

    Feed it one sample per loop pass: `update(now_ms, pressed)`. Holding the button gives one press, not many.
    """

    def __init__(self, stable_ms: float = 20.0) -> None:
        if not math.isfinite(stable_ms) or stable_ms < 0:
            raise ValueError(f"stable_ms must be a finite number >= 0, got {stable_ms}")
        self.stable_ms = stable_ms
        self._raw = False
        self._stable = False
        self._raw_changed_ms: float | None = None
        self._last_ms: float | None = None

    @property
    def pressed(self) -> bool:
        """The debounced level: True while the button is held, after the stable time."""
        return self._stable

    def update(self, now_ms: float, pressed: bool) -> bool:
        """Return True on the pass where a press is accepted, otherwise False."""
        if not math.isfinite(now_ms):
            raise ValueError(f"now_ms must be finite, got {now_ms}")
        if self._last_ms is not None and now_ms < self._last_ms:
            raise ValueError(f"time went backwards: {now_ms} ms after {self._last_ms} ms")
        self._last_ms = now_ms

        if self._raw_changed_ms is None:
            self._raw_changed_ms = now_ms  # The first sample sets the starting level.
            self._raw = pressed
            self._stable = pressed
            return False

        if pressed != self._raw:
            self._raw = pressed
            self._raw_changed_ms = now_ms

        if self._raw != self._stable and now_ms - self._raw_changed_ms >= self.stable_ms:
            self._stable = self._raw
            return self._stable
        return False
