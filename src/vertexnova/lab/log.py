# ----------------------------------------------------------------------
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
# ----------------------------------------------------------------------

"""One logging setup for every vnelab command: progress and problems on stderr, results on stdout.

A module only asks for a logger and never configures one:

    logger = logging.getLogger(__name__)
    logger.info("opened %s", port)

A command calls `setup_logging()` once, before its work. This is the standard library `logging`, the one LeRobot
and Isaac Lab use, so their messages and ours go through the same handlers. What a command reports as its result
(a summary, a list of checks) is printed to stdout instead, so it can be piped or saved without the progress lines.
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

ROOT = "vertexnova"  # Every vnelab module logs under this name: vertexnova.lab.serial_log, ...
_FILE_FORMAT = "%(asctime)s %(name)s %(levelname)s: %(message)s"


class _Console(logging.Formatter):
    """`message` for INFO, `warning: message` and so on for the rest: progress reads as plain text."""

    def format(self, record: logging.LogRecord) -> str:
        text = super().format(record)
        if record.levelno == logging.INFO:
            return text
        return f"{record.levelname.lower()}: {text}"


class _Stderr(logging.StreamHandler):
    """Writes to whatever `sys.stderr` is when a record arrives (pytest and redirects replace it)."""

    def emit(self, record: logging.LogRecord) -> None:
        self.stream = sys.stderr
        super().emit(record)


def setup_logging(verbose: int = 0, file: Path | None = None) -> logging.Logger:
    """Configure the `vertexnova` logger and return it. Calling it again replaces the earlier setup.

    `verbose` 0 shows INFO and above, 1 or more adds DEBUG. `file` also writes every record, DEBUG included and
    with a timestamp, to that file.
    """

    logger = logging.getLogger(ROOT)
    for handler in list(logger.handlers):
        logger.removeHandler(handler)
        handler.close()
    logger.setLevel(logging.DEBUG)  # The handlers filter; the file handler always wants everything.
    logger.propagate = False  # A host app that configures the root logger would print each line twice.

    console = _Stderr()
    console.setLevel(logging.DEBUG if verbose > 0 else logging.INFO)
    console.setFormatter(_Console("%(message)s"))
    logger.addHandler(console)
    if file is not None:
        file.parent.mkdir(parents=True, exist_ok=True)
        to_file = logging.FileHandler(file, encoding="utf-8")
        to_file.setFormatter(logging.Formatter(_FILE_FORMAT))
        logger.addHandler(to_file)
    return logger


def add_logging_arguments(parser: argparse.ArgumentParser) -> None:
    """Add `-v` and `--log-file` to a command's parser. Pass the parsed values to `setup_logging()`."""

    parser.add_argument("-v", "--verbose", action="count", default=0, help="show debug messages")
    parser.add_argument("--log-file", type=Path, help="also write every message, with a timestamp, to this file")
