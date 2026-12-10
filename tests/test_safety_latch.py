# ----------------------------------------------------------------------
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
# ----------------------------------------------------------------------

"""The latched stop rule that the 06_estop_lcd sketch implements."""

from __future__ import annotations

import math

import pytest

from vertexnova.lab.safety import LatchTracker, StopLatch


def test_starts_armed_and_stays_armed_without_a_trip() -> None:
    latch = StopLatch()
    assert not latch.latched
    for now_ms in range(0, 2000, 20):
        assert latch.update(now_ms, estop_active=False, reset_pressed=False) is False
    assert latch.update(2000, estop_active=False, reset_pressed=True) is False  # Reset does nothing when armed.


def test_an_active_estop_latches_and_releasing_it_does_not_clear() -> None:
    latch = StopLatch()
    assert latch.update(0, estop_active=True, reset_pressed=False) is True
    assert latch.update(20, estop_active=False, reset_pressed=False) is True
    assert latch.update(5000, estop_active=False, reset_pressed=False) is True


def test_a_trip_shorter_than_one_sample_still_latches() -> None:
    latch = StopLatch()
    assert latch.update(0, estop_active=False, reset_pressed=False, trips=1) is True
    assert latch.update(20, estop_active=False, reset_pressed=False) is True


def test_reset_with_the_estop_open_does_nothing() -> None:
    latch = StopLatch(hold_ms=1000)
    latch.update(0, estop_active=True, reset_pressed=False)
    for now_ms in range(20, 3000, 20):
        assert latch.update(now_ms, estop_active=True, reset_pressed=True) is True


def test_a_short_reset_does_not_clear_and_the_hold_restarts() -> None:
    latch = StopLatch(hold_ms=1000)
    latch.update(0, estop_active=True, reset_pressed=False)
    latch.update(20, estop_active=False, reset_pressed=False)
    for now_ms in range(40, 900, 20):  # Held 860 ms, let go.
        assert latch.update(now_ms, estop_active=False, reset_pressed=True) is True
    assert latch.update(900, estop_active=False, reset_pressed=False) is True
    # A new press starts the count again: 900 ms more is not enough.
    for now_ms in range(920, 1800, 20):
        assert latch.update(now_ms, estop_active=False, reset_pressed=True) is True


def test_a_full_hold_clears_exactly_at_hold_ms() -> None:
    latch = StopLatch(hold_ms=1000)
    latch.update(0, estop_active=True, reset_pressed=False)
    latch.update(20, estop_active=False, reset_pressed=True)  # The hold starts here.
    assert latch.update(1019, estop_active=False, reset_pressed=True) is True
    assert latch.update(1020, estop_active=False, reset_pressed=True) is False
    assert not latch.latched


def test_a_reset_held_before_the_estop_was_released_does_not_count() -> None:
    latch = StopLatch(hold_ms=1000)
    latch.update(0, estop_active=True, reset_pressed=True)
    for now_ms in range(20, 2000, 20):
        assert latch.update(now_ms, estop_active=True, reset_pressed=True) is True
    # The estop is released at 2000: the hold starts then, not at 0.
    assert latch.update(2000, estop_active=False, reset_pressed=True) is True
    assert latch.update(2999, estop_active=False, reset_pressed=True) is True
    assert latch.update(3000, estop_active=False, reset_pressed=True) is False


def test_a_new_trip_during_the_hold_restarts_it() -> None:
    latch = StopLatch(hold_ms=1000)
    latch.update(0, estop_active=True, reset_pressed=False)
    latch.update(20, estop_active=False, reset_pressed=True)
    assert latch.update(600, estop_active=True, reset_pressed=True) is True  # Pressed again halfway.
    assert latch.update(640, estop_active=False, reset_pressed=True) is True
    assert latch.update(1600, estop_active=False, reset_pressed=True) is True  # 960 ms since 640.
    assert latch.update(1640, estop_active=False, reset_pressed=True) is False


def test_it_can_trip_again_after_a_clear() -> None:
    latch = StopLatch(hold_ms=100)
    latch.update(0, estop_active=True, reset_pressed=False)
    latch.update(20, estop_active=False, reset_pressed=True)
    assert latch.update(120, estop_active=False, reset_pressed=True) is False
    assert latch.update(140, estop_active=True, reset_pressed=False) is True


@pytest.mark.parametrize("hold_ms", [0, -1, math.nan, math.inf])
def test_rejects_a_bad_hold_time(hold_ms: float) -> None:
    with pytest.raises(ValueError):
        StopLatch(hold_ms=hold_ms)


def test_rejects_bad_samples() -> None:
    latch = StopLatch()
    latch.update(100, estop_active=False, reset_pressed=False)
    with pytest.raises(ValueError):
        latch.update(99, estop_active=False, reset_pressed=False)  # Time went backwards.
    with pytest.raises(ValueError):
        latch.update(math.nan, estop_active=False, reset_pressed=False)
    with pytest.raises(ValueError):
        latch.update(200, estop_active=False, reset_pressed=False, trips=-1)


def test_hold_from_trip_tick_starts_the_hold_on_a_trip_the_sample_cannot_see() -> None:
    late = StopLatch(1000.0)
    early = StopLatch(1000.0, hold_from_trip_tick=True)
    assert late.update(0, False, True, trips=1) and early.update(0, False, True, trips=1)
    assert late.update(20, False, True) and early.update(20, False, True)  # The late hold starts here.
    assert late.update(1000, False, True)  # 980 ms of hold.
    assert early.update(1000, False, True) is False  # The hold started at 0 ms.
    assert late.update(1020, False, True) is False


def test_hold_from_trip_tick_does_not_start_a_hold_with_the_estop_open_or_reset_up() -> None:
    for estop, reset in ((True, True), (False, False)):
        latch = StopLatch(100.0, hold_from_trip_tick=True)
        assert latch.update(0, estop, reset, trips=1)
        assert latch.update(1000, False, True)  # A fresh hold starts at 1000 ms, so it has not run yet.


def test_tracker_accepts_a_recording_that_begins_latched() -> None:
    tracker = LatchTracker(hold_ms=100)
    assert tracker.check(0, False, False, 0, True)[0]
    assert tracker.check(20, False, False, 0, True)[0]
    assert not tracker.check(40, False, False, 0, False)[0]  # Armed with no reset is still wrong.


def test_tracker_allows_an_early_clear_only_for_a_hold_already_running_at_the_start() -> None:
    tracker = LatchTracker(hold_ms=100)
    assert tracker.check(0, False, True, 0, True)[0]
    assert tracker.check(20, False, True, 0, False)[0]  # The hold began before the recording did.

    tracker = LatchTracker(hold_ms=100)
    for now_ms in range(0, 100, 20):
        assert tracker.check(now_ms, False, True, 0, True)[0]
    assert not tracker.check(100, False, True, 0, True)[0]  # The longest it could take has passed.

    tracker = LatchTracker(hold_ms=100)
    assert tracker.check(0, False, True, 0, True)[0]
    assert tracker.check(20, False, False, 0, True)[0]  # Reset let go: the unknown hold is over.
    assert tracker.check(40, False, True, 0, True)[0]
    assert not tracker.check(60, False, True, 0, False)[0]
