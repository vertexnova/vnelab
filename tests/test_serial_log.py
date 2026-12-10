# ----------------------------------------------------------------------
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
# ----------------------------------------------------------------------

"""vnelab-log: a serial port or stdin in, a CSV and a summary out. A fake pyserial stands in for the board."""

from __future__ import annotations

import logging
import os
import sys
import time
import types
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest

from vertexnova.lab import serial_log
from vertexnova.lab.telemetry import load_csv

SerialException = type("SerialException", (OSError,), {})


class _Board:
    """What the fake port did: the lines it still has to send, sleeps, and whether it was closed."""

    def __init__(self, lines: list[bytes], then: Callable[[], bytes] = lambda: b"") -> None:
        self.lines = list(lines)
        self.then = then  # What readline does once the lines run out.
        self.slept: list[float] = []
        self.closed = False


def _install(monkeypatch: pytest.MonkeyPatch, board: _Board, open_error: bool = False) -> None:
    class FakeSerial:
        def __init__(self, port: str, baud: int, timeout: float) -> None:
            if open_error:
                raise SerialException(f"[Errno 16] Resource busy: {port!r}")

        def __enter__(self) -> FakeSerial:
            return self

        def __exit__(self, *exc: object) -> None:
            board.closed = True

        def reset_input_buffer(self) -> None:
            pass

        def readline(self) -> bytes:
            return board.lines.pop(0) if board.lines else board.then()

    fake = types.ModuleType("serial")
    fake.__dict__.update(Serial=FakeSerial, SerialException=SerialException)
    monkeypatch.setitem(sys.modules, "serial", fake)
    monkeypatch.setattr(serial_log.time, "sleep", board.slept.append)


def _ctrl_c() -> bytes:
    raise KeyboardInterrupt


def test_logs_a_board_to_a_csv_and_prints_the_summary(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    lines = [f"t_ms:{1000 + 20 * i},v:{i}\n".encode() for i in range(6)]
    board = _Board(lines, then=_ctrl_c)
    _install(monkeypatch, board)
    out = tmp_path / "data" / "run.csv"
    assert serial_log.log("/dev/fake", 30.0, out) == 0
    run = load_csv(out.read_text(encoding="ascii"))
    assert run.column("v") == [1.0, 2.0, 3.0, 4.0, 5.0]  # The first line is dropped.
    printed = capsys.readouterr().out
    assert f"wrote {out}: 5 lines" in printed
    assert "ok   bad_lines: none" in printed
    assert "ok   rate: 50.0 lines/s, one every 20.0 ms (board clock t_ms)" in printed
    assert board.closed
    assert board.slept == [serial_log.RESET_WAIT_S]


def test_ctrl_c_keeps_what_arrived(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    _install(monkeypatch, _Board([b"a:1\n", b"a:2\n", b"a:3\n"], then=_ctrl_c))
    out = tmp_path / "run.csv"
    assert serial_log.log("/dev/fake", 600.0, out) == 0
    assert load_csv(out.read_text(encoding="ascii")).column("a") == [2.0, 3.0]


def test_a_board_that_does_not_reset_skips_the_wait(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    board = _Board([b"a:1\n", b"a:2\n", b"a:3\n"], then=_ctrl_c)
    _install(monkeypatch, board)
    assert serial_log.log("/dev/fake", 5.0, tmp_path / "run.csv", reset_wait_s=0) == 0
    assert board.slept == []


@pytest.fixture
def pipe() -> Iterator[tuple[int, int]]:
    """A real pipe: (read end, write end). The test closes the write end when the writer is done."""

    read_fd, write_fd = os.pipe()
    yield read_fd, write_fd
    for fd in (read_fd, write_fd):
        try:
            os.close(fd)
        except OSError:
            pass  # Already closed by the test.


def _stdin_from(monkeypatch: pytest.MonkeyPatch, read_fd: int) -> None:
    monkeypatch.setattr(sys, "stdin", types.SimpleNamespace(fileno=lambda: read_fd))


@pytest.mark.skipif(os.name == "nt", reason="Windows cannot select() on a pipe; it reads stdin blocking")
def test_reads_any_program_from_stdin(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str], pipe: tuple[int, int]
) -> None:
    read_fd, write_fd = pipe
    os.write(write_fd, b"v:0.5\nv:1.5\nv:2.5\n")
    os.close(write_fd)  # The program finished.
    _stdin_from(monkeypatch, read_fd)
    out = tmp_path / "run.csv"
    assert serial_log.log("-", 30.0, out) == 0  # Ends when the pipe does, not after 30 s.
    assert load_csv(out.read_text(encoding="ascii")).column("v") == [1.5, 2.5]
    assert "warn clock: no t_ms" in capsys.readouterr().out


@pytest.mark.skipif(os.name == "nt", reason="Windows cannot select() on a pipe; it reads stdin blocking")
def test_a_quiet_pipe_still_ends_at_the_requested_time(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, pipe: tuple[int, int]
) -> None:
    read_fd, write_fd = pipe
    os.write(write_fd, b"v:0.5\nv:1.5\nv:2.5\n")  # Then nothing more, and the pipe stays open.
    _stdin_from(monkeypatch, read_fd)
    out = tmp_path / "run.csv"
    started = time.monotonic()
    assert serial_log.log("-", 0.3, out) == 0
    assert time.monotonic() - started < 2.0
    assert load_csv(out.read_text(encoding="ascii")).column("v") == [1.5, 2.5]


@pytest.mark.skipif(os.name == "nt", reason="Windows cannot select() on a pipe")
def test_pipe_lines_join_pieces_time_out_and_end(pipe: tuple[int, int]) -> None:
    read_fd, write_fd = pipe
    lines = serial_log.PipeLines(read_fd, wait_s=0.01)
    assert lines() == ""  # Nothing yet: a timeout, like a serial port.
    os.write(write_fd, b"a:1\na:")
    assert lines() == "a:1\n"
    assert lines() == ""  # "a:" waits for the rest of its line.
    os.write(write_fd, b"2\nlast")
    assert lines() == "a:2\n"
    os.close(write_fd)
    assert lines() == "last"  # The last line, without its newline.
    assert lines() is None


def test_exits_1_when_a_label_cannot_be_written(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    _install(monkeypatch, _Board([], then=lambda: b"host_s:1,a:2\n"))  # host_s is the CSV's own time column.
    out = tmp_path / "run.csv"
    assert serial_log.log("/dev/fake", 0.05, out) == 1
    assert "reserved" in caplog.text
    assert not out.exists()


def test_exits_1_with_no_good_lines(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    _install(monkeypatch, _Board([b"\xf0\x0f\n"] * 4, then=_ctrl_c))  # A wrong baud rate reads as garbage.
    out = tmp_path / "run.csv"
    assert serial_log.log("/dev/fake", 1.0, out) == 1
    assert "no good lines, 3 bad" in caplog.text
    assert not out.exists()


def test_exits_2_when_the_port_cannot_open(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _install(monkeypatch, _Board([]), open_error=True)
    assert serial_log.main(["/dev/fake", "--out", str(tmp_path / "run.csv")]) == 2  # The command: stderr.
    assert "error: cannot open /dev/fake" in capsys.readouterr().err


def test_read_board_names_a_missing_pyserial(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(sys.modules, "serial", None)  # import serial now raises ImportError.
    with pytest.raises(RuntimeError, match="uv sync --extra hardware"):
        serial_log.read_board("/dev/fake", 1.0)


def test_exits_2_and_closes_the_port_when_it_vanishes(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    termios = pytest.importorskip("termios")  # POSIX only: pyserial leaves termios.error unwrapped there.

    def unplugged() -> bytes:
        raise termios.error(5, "Input/output error")

    board = _Board([b"a:1\n", b"a:2\n"], then=unplugged)
    _install(monkeypatch, board)
    out = tmp_path / "run.csv"
    assert serial_log.log("/dev/fake", 1.0, out) == 2
    assert board.closed
    assert not out.exists()


def test_status_logs_once_per_period(caplog: pytest.LogCaptureFixture) -> None:
    on_row = serial_log.status_every(5.0)
    with caplog.at_level(logging.INFO, logger="vertexnova"):
        for tenth in range(121):
            on_row(tenth / 10, {"a": 1.0})
    assert [record.getMessage() for record in caplog.records] == ["5 s: 51 lines", "10 s: 101 lines"]


@pytest.mark.parametrize(
    "args", [["/dev/x", "--seconds", "0"], ["/dev/x", "--reset-wait", "-1"], ["/dev/x", "--reset-wait", "nan"]]
)
def test_main_rejects_bad_numbers(args: list[str]) -> None:
    with pytest.raises(SystemExit) as stop:
        serial_log.main(args)
    assert stop.value.code == 2
