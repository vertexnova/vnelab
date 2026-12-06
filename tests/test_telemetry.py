"""Telemetry parsing and statistics that the 02_serial_plot logger relies on."""

from __future__ import annotations

import pytest

from vertexnova.lab.telemetry import TIME_COLUMN, channel_stats, collect, load_csv, parse_line, rate_hz


def test_parses_a_normal_line() -> None:
    assert parse_line("sine:0.59,button:0,a1_v:2.51,vcc_v:4.88") == {
        "sine": 0.59,
        "button": 0.0,
        "a1_v": 2.51,
        "vcc_v": 4.88,
    }


def test_strips_the_line_ending() -> None:
    assert parse_line("a:1\r\n") == {"a": 1.0}
    assert parse_line("a:1\n") == {"a": 1.0}


def test_negative_signed_and_exponent_values() -> None:
    assert parse_line("a:-0.5,b:+2,c:1e-3,d:.5,e:3.") == {"a": -0.5, "b": 2.0, "c": 0.001, "d": 0.5, "e": 3.0}


@pytest.mark.parametrize(
    "line",
    [
        "",
        "   \r\n",
        "sine",  # no colon
        "sine:",  # no value
        ":1",  # no label
        "sine: 1",  # space after the colon
        "si ne:1",  # space in the label
        "123:1",  # label of only digits
        "a:1,,b:2",  # empty part
        "a:1,b",  # cut off mid-way
        "a:1,b:2.5.1",  # garbage value
        "a:nan",
        "a:inf",
        "a:1_0",
        "a:1,a:2",  # duplicate label
        "\x00\xff:\x80",  # wrong baud rate
        "a:\u0663",  # an Arabic-Indic digit: float() would accept it
        "\u00e9t\u00e9:1",  # a non-ASCII label
    ],
)
def test_rejects_bad_lines(line: str) -> None:
    with pytest.raises(ValueError):
        parse_line(line)


def test_rate_from_timestamps() -> None:
    assert rate_hz([0.0, 0.02, 0.04, 0.06, 0.08, 0.10]) == pytest.approx(50.0)


@pytest.mark.parametrize("times", [[], [1.0], [1.0, 1.0], [2.0, 1.0]])
def test_rate_needs_increasing_timestamps(times: list[float]) -> None:
    with pytest.raises(ValueError):
        rate_hz(times)


def test_channel_stats() -> None:
    stats = channel_stats([{"a": 1.0, "b": 0.0}, {"a": 3.0, "b": 1.0}])
    assert (stats["a"].minimum, stats["a"].maximum, stats["a"].mean) == (1.0, 3.0, 2.0)
    assert stats["b"].mean == 0.5


def test_channel_stats_rejects_empty_and_ragged_rows() -> None:
    with pytest.raises(ValueError):
        channel_stats([])
    with pytest.raises(ValueError):
        channel_stats([{"a": 1.0}, {"b": 1.0}])
    with pytest.raises(ValueError):
        channel_stats([{"a": 1.0}, {"a": 1.0, "b": 2.0}])


def test_load_csv() -> None:
    times, rows = load_csv(f"{TIME_COLUMN},a,b\n0.0,1,2\n0.02,3,4\n")
    assert times == [0.0, 0.02]
    assert rows == [{"a": 1.0, "b": 2.0}, {"a": 3.0, "b": 4.0}]


@pytest.mark.parametrize(
    "text",
    [
        "",
        f"{TIME_COLUMN},a\n",
        "t,a\n0,1\n",
        f"{TIME_COLUMN}\n0\n",
        f"{TIME_COLUMN},a\n0,1,2\n",
        f"{TIME_COLUMN},a\n0,abc\n",
        f"{TIME_COLUMN},a\n0,nan\n",
        f"{TIME_COLUMN},a\ninf,1\n",
    ],
)
def test_load_csv_rejects_bad_files(text: str) -> None:
    with pytest.raises(ValueError):
        load_csv(text)


class _FakePort:
    """A scripted serial port: each readline advances a fake clock by `step_s`."""

    def __init__(self, lines: list[str], step_s: float = 0.02) -> None:
        self.lines = list(lines)
        self.now_s = 0.0
        self.step_s = step_s

    def clock(self) -> float:
        return self.now_s

    def readline(self) -> str:
        self.now_s += self.step_s
        return self.lines.pop(0) if self.lines else ""


def test_collect_drops_the_first_line_and_counts_bad_ones() -> None:
    port = _FakePort(["a:1,b:2\r\n", "a:1,b:2\r\n", "garbage\r\n", "a:3,b:4\r\n", "a:5\r\n", "a:6,b:7\r\n"])
    capture = collect(port.readline, port.clock, seconds=0.1)
    assert [row["a"] for row in capture.rows] == [1.0, 3.0, 6.0]
    assert capture.bad_lines == 2  # the garbage line, and the line with different labels
    assert capture.times_s[0] == 0.0
    assert capture.times_s == sorted(capture.times_s)


def test_collect_counts_a_line_cut_off_by_a_timeout_as_bad() -> None:
    # No trailing newline: the read timed out mid-line, and "4.8" may be the start of "4.88".
    port = _FakePort(["a:1\n", "a:1,b:4.8", "a:1,b:2\n", "a:2,b:3\n"])
    capture = collect(port.readline, port.clock, seconds=0.1)
    assert [row["b"] for row in capture.rows] == [2.0, 3.0]
    assert capture.bad_lines == 1


def test_collect_stops_after_the_requested_time() -> None:
    port = _FakePort(["a:1\n"] * 500)
    capture = collect(port.readline, port.clock, seconds=1.0)
    assert 0.98 <= capture.times_s[-1] <= 1.04
    assert len(capture.rows) == pytest.approx(50, abs=2)


def test_collect_gives_up_on_a_silent_board() -> None:
    port = _FakePort([])
    capture = collect(port.readline, port.clock, seconds=1.0, give_up_s=0.5)
    assert capture.rows == []
    assert capture.bad_lines == 0


def test_collect_rejects_bad_durations() -> None:
    port = _FakePort([])
    with pytest.raises(ValueError):
        collect(port.readline, port.clock, seconds=0)
    with pytest.raises(ValueError):
        collect(port.readline, port.clock, seconds=1, give_up_s=0)


def test_load_csv_error_names_the_line() -> None:
    with pytest.raises(ValueError, match="line 3"):
        load_csv(f"{TIME_COLUMN},a\n0,1\n0.02,oops\n")
