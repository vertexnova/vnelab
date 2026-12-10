# ----------------------------------------------------------------------
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
# ----------------------------------------------------------------------

"""``vnelab-diagnose`` prints one line per check."""

from __future__ import annotations

import argparse
import sys

from vertexnova.lab.diagnostics import diagnose, failed
from vertexnova.lab.hardware import load_hardware
from vertexnova.lab.log import setup_logging


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check VertexNova Lab hardware before record or rollout.")
    parser.add_argument("hardware", help="path to a hardware yaml")
    parser.add_argument("-v", "--verbose", action="store_true", help="show debug messages")
    args = parser.parse_args(argv)
    setup_logging(args.verbose)
    checks = diagnose(load_hardware(args.hardware))
    for check in checks:
        mark = "ok" if check.ok else "FAIL"
        print(f"{mark:4} {check.name}: {check.detail}")
    return 1 if failed(checks) else 0


if __name__ == "__main__":
    sys.exit(main())
