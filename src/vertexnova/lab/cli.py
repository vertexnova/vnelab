# ----------------------------------------------------------------------
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
# ----------------------------------------------------------------------

"""``vnelab-diagnose`` says what is wrong, one line per check: a hardware file, a logged run, or a live board.

    uv run vnelab-diagnose configs/bench.yaml
    uv run vnelab-diagnose samples/01_arduino/06_estop_lcd/data/run.csv
    uv run --extra hardware vnelab-diagnose /dev/cu.usbmodem1101      # listens to the board for 3 s

Exit codes: 0 nothing failed (warnings allowed), 1 a check failed, 2 the target cannot be read.
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

import yaml

from vertexnova.lab.diagnostics import Check, Level, check_run, diagnose, failed
from vertexnova.lab.hardware import load_hardware
from vertexnova.lab.log import setup_logging
from vertexnova.lab.serial_log import add_board_arguments, read_board
from vertexnova.lab.telemetry import load_csv

logger = logging.getLogger(__name__)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Say what is wrong: a hardware file, a logged run, or a live board.")
    parser.add_argument("target", help="a hardware .yaml, a run .csv, a serial port, or - for lines on stdin")
    add_board_arguments(parser, seconds=3.0)
    parser.add_argument("-v", "--verbose", action="store_true", help="show debug messages")
    args = parser.parse_args(argv)
    setup_logging(args.verbose)
    checks = _checks(args)
    if checks is None:
        return 2
    for check in checks:
        print(check)
    return 1 if failed(checks) else 0


def _checks(args: argparse.Namespace) -> list[Check] | None:
    """The checks for what `args.target` is, or None (after an error message) when it cannot be read."""

    target = Path(args.target)
    if target.suffix.lower() in {".yaml", ".yml"}:
        try:
            return diagnose(load_hardware(target))
        except (OSError, ValueError, KeyError, yaml.YAMLError) as exc:
            logger.error("cannot read %s: %s", target, exc)
            return None
    if target.suffix.lower() == ".csv":
        try:
            text = target.read_text(encoding="ascii")
        except OSError as exc:
            logger.error("cannot read %s: %s", target, exc)
            return None
        except UnicodeDecodeError as exc:
            return [Check("file", Level.FAIL, f"{target.name} is not a good run: not ASCII text ({exc.reason})")]
        try:
            return check_run(load_csv(text))
        except ValueError as exc:
            return [Check("file", Level.FAIL, f"{target.name} is not a good run: {exc}")]
    try:
        return check_run(read_board(args.target, args.seconds, args.baud, args.reset_wait))
    except RuntimeError as exc:
        logger.error("%s", exc)
        return None


if __name__ == "__main__":
    sys.exit(main())
