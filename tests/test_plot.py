"""plot_channels without matplotlib installed (CI does not install the `plot` extra): a fake stands in."""

from __future__ import annotations

import sys
import types
from pathlib import Path

import pytest

from vertexnova.lab.plot import MIN_SPAN, plot_channels

ROWS = [{"flat": 5.0, "moving": float(i)} for i in range(10)]
TIMES_S = [i * 0.02 for i in range(10)]


class FakeAxis:
    def __init__(self) -> None:
        self.ylim: tuple[float, float] | None = None
        self.label = ""

    def plot(self, *args: object, **kwargs: object) -> None:
        pass

    def set_ylim(self, low: float, high: float) -> None:
        self.ylim = (low, high)

    def set_ylabel(self, label: str) -> None:
        self.label = label

    def set_xlabel(self, label: str) -> None:
        pass

    def grid(self, *args: object, **kwargs: object) -> None:
        pass


class FakeGrid:
    """Indexes like the numpy array `plt.subplots(..., squeeze=False)` returns: `grid[:, 0]`."""

    def __init__(self, axes: list[FakeAxis]) -> None:
        self._axes = axes

    def __getitem__(self, key: object) -> list[FakeAxis]:
        return self._axes


class FakePlt(types.ModuleType):
    def __init__(self) -> None:
        super().__init__("matplotlib.pyplot")
        self.axes: list[FakeAxis] = []
        self.shown = False
        self.closed: list[object] = []

    def subplots(self, count: int, columns: int, **kwargs: object) -> tuple[object, FakeGrid]:
        self.axes = [FakeAxis() for _ in range(count)]
        figure = types.SimpleNamespace(
            suptitle=lambda title: None,
            tight_layout=lambda: None,
            savefig=lambda path, dpi: Path(path).write_bytes(b"fake png"),
        )
        self.figure = figure
        return figure, FakeGrid(self.axes)

    def show(self) -> None:
        self.shown = True

    def close(self, figure: object) -> None:
        self.closed.append(figure)


@pytest.fixture
def fake_matplotlib(monkeypatch: pytest.MonkeyPatch) -> tuple[types.ModuleType, FakePlt]:
    backends: list[str] = []
    matplotlib = types.ModuleType("matplotlib")
    matplotlib.use = backends.append  # type: ignore[attr-defined]
    matplotlib.backends = backends  # type: ignore[attr-defined]
    pyplot = FakePlt()
    matplotlib.pyplot = pyplot  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "matplotlib", matplotlib)
    monkeypatch.setitem(sys.modules, "matplotlib.pyplot", pyplot)
    return matplotlib, pyplot


def test_plot_channels_rejects_no_rows() -> None:
    with pytest.raises(ValueError, match="no rows"):
        plot_channels([], [], "empty")


def test_plot_channels_reports_a_missing_matplotlib(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(sys.modules, "matplotlib", None)  # An import of None raises ImportError.
    with pytest.raises(ImportError):
        plot_channels(TIMES_S, ROWS, "no matplotlib")


def test_plot_channels_saves_without_opening_a_window_and_closes_the_figure(
    fake_matplotlib: tuple[types.ModuleType, FakePlt], tmp_path: Path
) -> None:
    matplotlib, plt = fake_matplotlib
    out = tmp_path / "run.png"
    plot_channels(TIMES_S, ROWS, "one run", save=out, show=False)
    assert out.read_bytes() == b"fake png"
    assert matplotlib.backends == ["Agg"]
    assert not plt.shown
    assert plt.closed == [plt.figure]
    assert [axis.label for axis in plt.axes] == ["flat", "moving"]
    flat, moving = plt.axes
    assert flat.ylim == (5.0 - MIN_SPAN / 2, 5.0 + MIN_SPAN / 2)  # A flat channel gets the minimum span.
    assert moving.ylim is None  # A channel that moves 9 units keeps the automatic range.


def test_plot_channels_shows_a_window_only_when_asked(
    fake_matplotlib: tuple[types.ModuleType, FakePlt], tmp_path: Path
) -> None:
    matplotlib, plt = fake_matplotlib
    plot_channels(TIMES_S, ROWS, "window", show=True)
    assert plt.shown
    assert matplotlib.backends == []  # The default backend is kept.
    assert plt.closed == [plt.figure]
    assert list(tmp_path.iterdir()) == []


def test_plot_channels_gives_explicit_limits_only_to_spans_below_the_minimum(
    fake_matplotlib: tuple[types.ModuleType, FakePlt],
) -> None:
    _, plt = fake_matplotlib
    below, equal, above = MIN_SPAN - 0.01, MIN_SPAN, MIN_SPAN + 0.01
    rows = [{"below": 0.0, "equal": 0.0, "above": 0.0}, {"below": below, "equal": equal, "above": above}]
    plot_channels([0.0, 0.02], rows, "boundary")
    below_axis, equal_axis, above_axis = plt.axes
    middle = below / 2
    assert below_axis.ylim == (middle - MIN_SPAN / 2, middle + MIN_SPAN / 2)
    assert equal_axis.ylim is None  # A span of exactly MIN_SPAN is already wide enough.
    assert above_axis.ylim is None
