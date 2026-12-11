# ----------------------------------------------------------------------
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
# ----------------------------------------------------------------------

"""vnelab-plot and plot_run. CI has no matplotlib (the `plot` extra), so a fake stands in."""

from __future__ import annotations

import sys
import types
from pathlib import Path

import pytest

from vertexnova.lab.plot import MIN_SPAN, main, plot_file, plot_run
from vertexnova.lab.telemetry import Run, format_csv

ROOT = Path(__file__).resolve().parents[1]
SAMPLE_RUNS = sorted((ROOT / "samples").glob("*/*/data/run.csv"))

ROWS = [{"flat": 5.0, "moving": float(i)} for i in range(10)]
TIMES_S = [i * 0.02 for i in range(10)]


class FakeAxis:
    def __init__(self) -> None:
        self.ylim: tuple[float, float] | None = None
        self.label = ""
        self.xlabel = ""
        self.x: list[float] = []

    def plot(self, x: list[float], y: list[float], **kwargs: object) -> None:
        self.x = list(x)

    def set_ylim(self, low: float, high: float) -> None:
        self.ylim = (low, high)

    def set_ylabel(self, label: str) -> None:
        self.label = label

    def set_xlabel(self, label: str) -> None:
        self.xlabel = label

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
        self.titles: list[str] = []
        self.shown = False
        self.closed: list[object] = []

    def subplots(self, count: int, columns: int, **kwargs: object) -> tuple[object, FakeGrid]:
        self.axes = [FakeAxis() for _ in range(count)]
        figure = types.SimpleNamespace(
            suptitle=self.titles.append,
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


def test_plot_run_rejects_nothing_to_draw() -> None:
    with pytest.raises(ValueError, match="nothing to plot"):
        plot_run(Run([], []))
    with pytest.raises(ValueError, match="nothing to plot"):
        plot_run(Run([0.0, 0.02], [{"t_ms": 0.0}, {"t_ms": 20.0}]))  # Only the clock.


def test_plot_run_reports_a_missing_matplotlib(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(sys.modules, "matplotlib", None)  # An import of None raises ImportError.
    with pytest.raises(ImportError):
        plot_run(Run(TIMES_S, ROWS), title="no matplotlib")


def test_plot_run_saves_without_opening_a_window_and_closes_the_figure(
    fake_matplotlib: tuple[types.ModuleType, FakePlt], tmp_path: Path
) -> None:
    matplotlib, plt = fake_matplotlib
    out = tmp_path / "run.png"
    plot_run(Run(TIMES_S, ROWS), title="one run", save=out, show=False)
    assert out.read_bytes() == b"fake png"
    assert matplotlib.backends == ["Agg"]
    assert not plt.shown
    assert plt.closed == [plt.figure]
    assert [axis.label for axis in plt.axes] == ["flat", "moving"]
    flat, moving = plt.axes
    assert flat.ylim == (5.0 - MIN_SPAN / 2, 5.0 + MIN_SPAN / 2)  # A flat channel gets the minimum span.
    assert moving.ylim is None  # A channel that moves 9 units keeps the automatic range.


def test_plot_run_shows_a_window_only_when_asked(
    fake_matplotlib: tuple[types.ModuleType, FakePlt], tmp_path: Path
) -> None:
    matplotlib, plt = fake_matplotlib
    plot_run(Run(TIMES_S, ROWS), title="window", show=True)
    assert plt.shown
    assert matplotlib.backends == []  # The default backend is kept.
    assert plt.closed == [plt.figure]
    assert list(tmp_path.iterdir()) == []


def test_plot_run_gives_explicit_limits_only_to_spans_below_the_minimum(
    fake_matplotlib: tuple[types.ModuleType, FakePlt],
) -> None:
    _, plt = fake_matplotlib
    below, equal, above = MIN_SPAN - 0.01, MIN_SPAN, MIN_SPAN + 0.01
    rows = [{"below": 0.0, "equal": 0.0, "above": 0.0}, {"below": below, "equal": equal, "above": above}]
    plot_run(Run([0.0, 0.02], rows), title="boundary")
    below_axis, equal_axis, above_axis = plt.axes
    middle = below / 2
    assert below_axis.ylim == (middle - MIN_SPAN / 2, middle + MIN_SPAN / 2)
    assert equal_axis.ylim is None  # A span of exactly MIN_SPAN is already wide enough.
    assert above_axis.ylim is None


def test_plot_run_draws_on_the_board_clock_and_not_the_clock_itself(
    fake_matplotlib: tuple[types.ModuleType, FakePlt],
) -> None:
    _, plt = fake_matplotlib
    host_s = [0.0, 0.0004, 0.0402]  # USB delivered the first two lines in one burst.
    run = Run(host_s, [{"t_ms": 5000.0, "v": 1.0}, {"t_ms": 5020.0, "v": 2.0}, {"t_ms": 5040.0, "v": 3.0}])
    plot_run(run)
    assert [axis.label for axis in plt.axes] == ["v"]
    assert plt.axes[0].x == [5.0, 5.02, 5.04]
    assert plt.axes[-1].xlabel == "board time (s, from t_ms)"


def test_plot_run_falls_back_to_host_time_after_a_board_reset(
    fake_matplotlib: tuple[types.ModuleType, FakePlt], caplog: pytest.LogCaptureFixture
) -> None:
    _, plt = fake_matplotlib
    run = Run([0.0, 0.02, 0.04], [{"t_ms": 5000.0, "v": 1.0}, {"t_ms": 12.0, "v": 2.0}, {"t_ms": 32.0, "v": 3.0}])
    plot_run(run, ["v"])
    assert plt.axes[0].x == [0.0, 0.02, 0.04]
    assert plt.axes[-1].xlabel == "host time (s)"
    assert "the board restarted" in caplog.text


def test_plot_run_keeps_the_board_clock_axis_for_selected_channels(
    fake_matplotlib: tuple[types.ModuleType, FakePlt],
) -> None:
    _, plt = fake_matplotlib
    run = Run([0.0, 0.02], [{"t_ms": 100.0, "a": 1.0, "b": 2.0}, {"t_ms": 120.0, "a": 3.0, "b": 4.0}])
    plot_run(run, ["b"])
    assert [axis.label for axis in plt.axes] == ["b"]
    assert plt.axes[0].x == [0.1, 0.12]


# ---- vnelab-plot -------------------------------------------------------------------------------------------------


def _write_run(tmp_path: Path) -> Path:
    path = tmp_path / "run.csv"
    path.write_text(format_csv(Run(TIMES_S, ROWS)), encoding="ascii")
    return path


def test_main_prints_the_summary_of_a_good_run(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main([str(_write_run(tmp_path))]) == 0
    out = capsys.readouterr().out
    assert "run.csv: 10 lines over 0.2 s, 50.0 lines/s" in out
    assert "  flat     min      5.00  max      5.00  mean      5.00" in out
    assert "  moving   min      0.00  max      9.00  mean      4.50" in out


def test_main_keeps_only_the_named_channels_in_their_order(
    fake_matplotlib: tuple[types.ModuleType, FakePlt], tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _, plt = fake_matplotlib
    out = tmp_path / "run.png"
    assert main([str(_write_run(tmp_path)), "--channels", "moving, flat", "--save", str(out)]) == 0
    assert [axis.label for axis in plt.axes] == ["moving", "flat"]
    printed = capsys.readouterr().out
    assert printed.index("  moving") < printed.index("  flat")


def test_main_rejects_a_channel_the_run_does_not_carry(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main([str(_write_run(tmp_path)), "--channels", "moving,speed"]) == 1
    assert "no channel 'speed'. It has: flat, moving" in capsys.readouterr().err


@pytest.mark.parametrize("channels", ["moving,,flat", "moving,moving", " "])
def test_main_rejects_empty_or_repeated_channel_names_as_bad_arguments(tmp_path: Path, channels: str) -> None:
    with pytest.raises(SystemExit) as exit_info:
        main([str(_write_run(tmp_path)), "--channels", channels])
    assert exit_info.value.code == 2


def test_main_exits_2_for_a_missing_file(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main([str(tmp_path / "none.csv")]) == 2
    assert "Record a run first with vnelab-log" in capsys.readouterr().err


@pytest.mark.parametrize(
    "content",
    [
        b"time,x\n0,1\n0.02,2\n",  # No host_s column.
        b"host_s,x\n0,1\n",  # One line: no rate.
        b"host_s,x\n0.04,1\n0.02,2\n",  # Time went backwards.
        b"host_s,x\n0,1\n0.02,\xe9\n",  # Not ASCII.
    ],
    ids=["no-time-column", "one-line", "backwards", "not-ascii"],
)
def test_main_exits_1_for_a_file_that_is_not_a_good_run(tmp_path: Path, content: bytes) -> None:
    path = tmp_path / "run.csv"
    path.write_bytes(content)
    assert main([str(path)]) == 1


def test_main_saves_a_plot_with_the_given_title_or_the_path(
    fake_matplotlib: tuple[types.ModuleType, FakePlt], tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _, plt = fake_matplotlib
    csv = _write_run(tmp_path)
    out = tmp_path / "run.png"
    assert main([str(csv), "--save", str(out), "--title", "one run"]) == 0
    assert out.read_bytes() == b"fake png"
    assert f"wrote {out}" in capsys.readouterr().out
    assert main([str(csv), "--save", str(out)]) == 0
    assert plt.titles == ["one run", str(csv)]


def test_main_needs_matplotlib_only_to_draw(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setitem(sys.modules, "matplotlib", None)  # An import of None raises ImportError.
    csv = _write_run(tmp_path)
    assert main([str(csv)]) == 0
    assert main([str(csv), "--save", str(tmp_path / "run.png")]) == 2
    assert not (tmp_path / "run.png").exists()


def test_the_samples_have_committed_runs() -> None:
    assert len(SAMPLE_RUNS) >= 7  # 01_arduino 02 to 08. Add a run when a sample records one.


@pytest.mark.parametrize("csv", SAMPLE_RUNS, ids=lambda path: path.parent.parent.name)
def test_every_committed_sample_run_is_a_good_run(csv: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert plot_file(csv) == 0


def test_main_reports_a_run_with_only_the_board_clock(
    fake_matplotlib: tuple[types.ModuleType, FakePlt], tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "clock.csv"
    path.write_text("host_s,t_ms\n0,0\n0.02,20\n", encoding="ascii")
    assert main([str(path), "--save", str(tmp_path / "a.png")]) == 1
    assert "no channel to draw but t_ms" in capsys.readouterr().err
    assert main([str(path), "--channels", "t_ms", "--save", str(tmp_path / "b.png")]) == 0  # Asked for: drawn.


def test_main_does_not_report_other_drawing_errors_as_clock_only(
    fake_matplotlib: tuple[types.ModuleType, FakePlt], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _, plt = fake_matplotlib
    subplots = plt.subplots

    def unsupported_format(path: object, dpi: int) -> None:
        raise ValueError("Format 'xyz' is not supported")

    def subplots_that_cannot_save(count: int, columns: int, **kwargs: object) -> tuple[object, FakeGrid]:
        figure, grid = subplots(count, columns, **kwargs)
        figure.savefig = unsupported_format  # type: ignore[attr-defined]
        return figure, grid

    monkeypatch.setattr(plt, "subplots", subplots_that_cannot_save)
    with pytest.raises(ValueError, match="xyz"):
        main([str(_write_run(tmp_path)), "--save", str(tmp_path / "run.xyz")])
