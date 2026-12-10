# ----------------------------------------------------------------------
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
# ----------------------------------------------------------------------

"""The one logging setup: progress and problems on stderr, results on stdout, debug only when asked."""

from __future__ import annotations

import argparse
import logging
from collections.abc import Iterator
from pathlib import Path

import pytest

from vertexnova.lab import plot
from vertexnova.lab.log import ROOT, add_logging_arguments, setup_logging


@pytest.fixture(autouse=True)
def _clean_logger() -> Iterator[None]:
    yield
    logger = logging.getLogger(ROOT)
    for handler in list(logger.handlers):
        logger.removeHandler(handler)
        handler.close()
    logger.propagate = True


def test_info_is_plain_and_problems_are_marked_on_stderr(capsys: pytest.CaptureFixture[str]) -> None:
    setup_logging()
    module = logging.getLogger("vertexnova.lab.example")
    module.info("opened %s", "/dev/fake")
    module.warning("2 bad lines")
    module.error("lost the port")
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.splitlines() == ["opened /dev/fake", "warning: 2 bad lines", "error: lost the port"]


def test_debug_shows_only_when_verbose(capsys: pytest.CaptureFixture[str]) -> None:
    setup_logging(verbose=0)
    logging.getLogger("vertexnova.lab.example").debug("raw line %r", "a:1")
    assert capsys.readouterr().err == ""
    setup_logging(verbose=1)
    logging.getLogger("vertexnova.lab.example").debug("raw line %r", "a:1")
    assert capsys.readouterr().err == "debug: raw line 'a:1'\n"


def test_a_second_setup_replaces_the_first(capsys: pytest.CaptureFixture[str]) -> None:
    setup_logging()
    setup_logging()
    logging.getLogger("vertexnova.lab.example").info("once")
    assert capsys.readouterr().err == "once\n"
    assert len(logging.getLogger(ROOT).handlers) == 1


def test_messages_do_not_reach_the_root_logger_twice(capsys: pytest.CaptureFixture[str]) -> None:
    seen: list[str] = []

    class Spy(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:
            seen.append(record.getMessage())

    spy = Spy()
    logging.getLogger().addHandler(spy)  # A host app (LeRobot, a notebook) that set up the root logger.
    try:
        setup_logging()
        logging.getLogger("vertexnova.lab.example").info("once")
    finally:
        logging.getLogger().removeHandler(spy)
    assert seen == []
    assert capsys.readouterr().err == "once\n"


def test_the_log_file_gets_debug_with_time_and_module(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    file = tmp_path / "logs" / "run.log"
    setup_logging(verbose=0, file=file)
    logging.getLogger("vertexnova.lab.example").debug("raw line")
    for handler in logging.getLogger(ROOT).handlers:
        handler.flush()
    text = file.read_text(encoding="utf-8")
    assert "vertexnova.lab.example DEBUG: raw line" in text
    assert text[:4].isdigit()  # The timestamp comes first.
    assert capsys.readouterr().err == ""  # The console still hides debug.


def test_the_arguments_feed_setup() -> None:
    parser = argparse.ArgumentParser()
    add_logging_arguments(parser)
    args = parser.parse_args(["-vv", "--log-file", "run.log"])
    assert args.verbose == 2
    assert args.log_file == Path("run.log")
    assert parser.parse_args([]).verbose == 0


def test_a_command_reports_an_error_on_stderr_and_nothing_on_stdout(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert plot.main([str(tmp_path / "missing.csv")]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("error: ")
    assert "Record a run first" in captured.err
