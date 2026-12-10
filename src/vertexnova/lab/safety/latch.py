# ----------------------------------------------------------------------
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
# ----------------------------------------------------------------------

"""The stop rule of the 06_estop_lcd sketch: a trip latches, and only a deliberate reset clears it.

A model of the rule, for checking a logged run. It says nothing about how a real contact bounces or how fast the
interrupt fires: only the board shows that. The rule:

- The estop being active, or a trip reported since the last update, latches the stop and restarts the reset hold.
- Releasing the estop does not clear it.
- Clearing needs the estop released and the reset button held for `hold_ms`. The hold counts only while both are
  true, so a reset held down before the estop was released does not count.

One tick is ambiguous. A trip too short to be seen in the sample (`trips > 0` with the estop reading released) may
have landed before the board looked at its inputs for that tick, in which case the board started its reset hold on
that tick, or after, in which case it did not. `hold_from_trip_tick` picks the first reading. A replay that cannot
tell which happened runs both and accepts either.
"""

from __future__ import annotations

import copy
import math


class StopLatch:
    """Feed it one sample per tick: `update(now_ms, estop_active, reset_pressed, trips)`. It returns whether the
    stop is latched after that sample."""

    def __init__(self, hold_ms: float = 1000.0, hold_from_trip_tick: bool = False, latched: bool = False) -> None:
        if not (math.isfinite(hold_ms) and hold_ms > 0):
            raise ValueError(f"hold_ms must be a finite number > 0, got {hold_ms}")
        self.hold_ms = hold_ms
        self.hold_from_trip_tick = hold_from_trip_tick
        self._latched = latched
        self._hold_start_ms: float | None = None
        self._last_ms: float | None = None

    @property
    def latched(self) -> bool:
        return self._latched

    @property
    def hold_start_ms(self) -> float | None:
        """When the running reset hold began, or None while there is none."""

        return self._hold_start_ms

    def update(self, now_ms: float, estop_active: bool, reset_pressed: bool, trips: int = 0) -> bool:
        """`trips` is how many times the board latched since the previous sample: a press shorter than one sample
        shows up there and nowhere else."""

        if not math.isfinite(now_ms):
            raise ValueError(f"now_ms must be finite, got {now_ms}")
        if self._last_ms is not None and now_ms < self._last_ms:
            raise ValueError(f"time went backwards: {now_ms} ms after {self._last_ms} ms")
        if trips < 0:
            raise ValueError(f"trips must be >= 0, got {trips}")
        self._last_ms = now_ms

        if estop_active or trips > 0:
            self._latched = True
            self._hold_start_ms = None
            if self.hold_from_trip_tick and not estop_active and reset_pressed:
                self._hold_start_ms = now_ms  # The trip landed before the board looked: its hold began here.
            return True
        if not self._latched:
            return False
        if not reset_pressed:
            self._hold_start_ms = None
            return True
        if self._hold_start_ms is None:
            self._hold_start_ms = now_ms
        if now_ms - self._hold_start_ms >= self.hold_ms:
            self._latched = False
            self._hold_start_ms = None
        return self._latched


class LatchTracker:
    """Replays a board's logged latch against the rule, one sample at a time.

    A trip too short to see in the sample may have landed before or after the board looked at its inputs, so the
    board may or may not have started its hold on that tick. The tracker keeps every history that is still possible:
    a fresh choice at each such trip, and a history that a sample contradicts is dropped for good.

    A recording may begin with the stop already latched, its cause before the first sample. That is taken as given.
    If reset is also held then, the hold began at some unknown earlier time, so the board may clear on any sample
    until `hold_ms` after the first one, while reset stays held and the estop stays released.
    """

    def __init__(self, hold_ms: float = 1000.0) -> None:
        self._candidates = [StopLatch(hold_ms)]
        self._hold_ms = hold_ms
        self._started = False
        self._unknown_hold_until_ms: float | None = None

    def check(
        self, now_ms: float, estop_active: bool, reset_pressed: bool, trips: int, board_latched: bool
    ) -> tuple[bool, bool]:
        """Feed one sample and what the board said. Returns whether some history agrees with the board, and what
        the plain rule says."""

        if not self._started:
            self._started = True
            if board_latched and not estop_active and trips == 0:
                self._candidates = [StopLatch(self._hold_ms, latched=True)]
                if reset_pressed:
                    self._unknown_hold_until_ms = now_ms + self._hold_ms
        if self._unknown_hold_until_ms is not None:
            if estop_active or trips > 0 or not reset_pressed or now_ms >= self._unknown_hold_until_ms:
                self._unknown_hold_until_ms = None  # From here the history is known.
            elif not board_latched:
                self._candidates = [StopLatch(self._hold_ms)]  # The hold that was already running has ended.
                self._unknown_hold_until_ms = None

        updated: list[StopLatch] = []
        for model in self._candidates:
            if trips > 0 and not estop_active and reset_pressed:
                other = copy.copy(model)
                other.hold_from_trip_tick = True
                other.update(now_ms, estop_active, reset_pressed, trips)
                other.hold_from_trip_tick = False
                updated.append(other)
            model.update(now_ms, estop_active, reset_pressed, trips)
            updated.append(model)
        rule = updated[-1].latched
        agreeing = [model for model in updated if model.latched == board_latched]
        agrees = bool(agreeing)
        if not agrees:
            agreeing = updated  # Keep going from the rule's own histories, so each later sample is judged on its own.
        unique = {(model.latched, model.hold_start_ms): model for model in agreeing}
        self._candidates = list(unique.values())
        return agrees, rule
