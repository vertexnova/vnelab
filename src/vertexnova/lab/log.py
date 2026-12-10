# ----------------------------------------------------------------------
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
# ----------------------------------------------------------------------

"""One logging setup for every vnelab command: messages on stderr, results on stdout.

A module asks for a logger and never configures one:

    logger = logging.getLogger(__name__)
    logger.info("opened %s", port)       # progress, printed as plain text
    logger.warning("bad line %r", line)  # something is off, the command goes on
    logger.error("lost the port")        # the command stops
    logger.debug("raw %r", line)         # detail, shown only with -v

A command calls `setup_logging()` once. A command's result (a summary, a list of checks) is not a log message: it is
printed to stdout, so it can be piped or saved without the messages. This is the standard library `logging`, the one
LeRobot and Isaac Lab use, so their messages and ours share one setup.
"""

from __future__ import annotations

import logging
import sys


class _Console(logging.Formatter):
    """`message` for info, `warning: message` and `error: message` for the rest."""

    def format(self, record: logging.LogRecord) -> str:
        text = super().format(record)
        return text if record.levelno == logging.INFO else f"{record.levelname.lower()}: {text}"


class _Stderr(logging.StreamHandler):
    """Writes to whatever `sys.stderr` is when a message arrives (pytest and redirects replace it)."""

    def emit(self, record: logging.LogRecord) -> None:
        self.stream = sys.stderr
        super().emit(record)


def setup_logging(verbose: bool = False) -> None:
    """Send `vertexnova` messages to stderr: info and above, or debug and above when `verbose`. Safe to call again."""

    handler = _Stderr()
    handler.setFormatter(_Console("%(message)s"))
    logger = logging.getLogger("vertexnova")
    for old in list(logger.handlers):
        logger.removeHandler(old)
        old.close()
    logger.addHandler(handler)
    logger.setLevel(logging.DEBUG if verbose else logging.INFO)
    logger.propagate = False  # A host app that configured the root logger would print each message twice.
