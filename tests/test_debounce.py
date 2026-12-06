"""Debounce rules that the 01_button sketch relies on."""

from __future__ import annotations

import math
from collections.abc import Sequence

import pytest

from vertexnova.lab.debounce import Debouncer


def _presses(debouncer: Debouncer, samples: Sequence[tuple[float, bool]]) -> int:
    return sum(debouncer.update(t, pressed) for t, pressed in samples)


def test_clean_press_counts_once_after_the_stable_time() -> None:
    d = Debouncer(20)
    assert not d.update(0, False)
    assert not d.update(10, True)  # Just changed.
    assert not d.update(29, True)  # 19 ms: not yet.
    assert d.update(30, True)  # 20 ms: accepted.
    assert d.pressed


def test_boundary_19_vs_20_ms() -> None:
    short = Debouncer(20)
    short.update(0, False)
    short.update(100, True)
    assert not short.update(119, True)
    long = Debouncer(20)
    long.update(0, False)
    long.update(100, True)
    assert long.update(120, True)


def test_glitch_shorter_than_the_window_is_ignored() -> None:
    d = Debouncer(20)
    samples = [(0, False), (100, True), (105, False), (200, False)]
    assert _presses(d, samples) == 0
    assert not d.pressed


def test_bounce_burst_gives_one_press() -> None:
    d = Debouncer(20)
    burst = [(0, False), (100.0, True), (100.4, False), (101.1, True), (101.9, False), (102.6, True)]
    steady: list[tuple[float, bool]] = [(float(t), True) for t in range(103, 140)]
    assert _presses(d, burst + steady) == 1


def test_holding_gives_one_press_and_release_bounce_gives_none() -> None:
    d = Debouncer(20)
    samples: list[tuple[float, bool]] = [(0, False), (10, True)] + [(float(t), True) for t in range(11, 200)]
    release: list[tuple[float, bool]] = [(200.0, False), (200.5, True), (201.2, False)]
    release += [(float(t), False) for t in range(202, 260)]
    assert _presses(d, samples + release) == 1
    assert not d.pressed


def test_second_press_after_release_counts_again() -> None:
    d = Debouncer(20)
    samples = [(0, False), (10, True), (40, True), (60, False), (100, False), (120, True), (150, True)]
    assert _presses(d, samples) == 2


def test_zero_stable_time_accepts_every_change() -> None:
    d = Debouncer(0)
    samples = [(0, False), (1, True), (2, False), (3, True)]
    assert _presses(d, samples) == 2


def test_starting_pressed_is_not_a_press() -> None:
    d = Debouncer(20)
    assert not d.update(0, True)
    assert d.pressed


@pytest.mark.parametrize("bad", [-1.0, math.nan, math.inf])
def test_bad_stable_time_is_rejected(bad: float) -> None:
    with pytest.raises(ValueError):
        Debouncer(bad)


def test_time_going_backwards_or_not_finite_is_rejected() -> None:
    d = Debouncer(20)
    d.update(10, False)
    with pytest.raises(ValueError):
        d.update(5, False)
    with pytest.raises(ValueError):
        d.update(math.nan, False)
