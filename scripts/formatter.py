#!/usr/bin/env python3
# ----------------------------------------------------------------------
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
# ----------------------------------------------------------------------

"""Format vnelab code: Python with ruff, Arduino sketches and C++ with clang-format 17.

    python3 scripts/formatter.py                       format everything
    python3 scripts/formatter.py --check               change nothing, exit 1 if anything needs formatting
    python3 scripts/formatter.py samples/01_arduino    format one folder (Python and C++ inside it)
    python3 scripts/formatter.py --file samples/01_arduino/00_blink/00_blink.ino
    python3 scripts/formatter.py --python              Python only (or --cpp for sketches and C++ only)

Python is formatted by `ruff format`, and its imports are sorted by `ruff check --select I`. Sketches and
C++ use `.clang-format` (the VertexNova style) through the same pinned clang-format version as CI.

Exit codes: 0 clean or formatted, 1 needs formatting (--check) or a tool failed, 2 bad usage or a missing tool.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLANG_FORMAT_VERSION = "17.0.6"  # Keep in step with .github/workflows/ci.yml and .pre-commit-config.yaml.
CPP_SUFFIXES = {".ino", ".c", ".cc", ".cpp", ".h", ".hpp"}
CPP_ROOTS = ("samples", "tests")
SKIP_DIRS = {
    ".git",
    ".venv",
    "build",
    "out",
    "node_modules",
    "__pycache__",
    ".mypy_cache",
    ".ruff_cache",
    ".pytest_cache",
}


def find_cpp_files(paths: Sequence[Path]) -> list[Path]:
    """Sketches and C++ files under the given files and folders, skipping build and cache folders."""

    found: list[Path] = []
    for path in paths:
        if path.is_file():
            if path.suffix.lower() in CPP_SUFFIXES:
                found.append(path)
            continue
        for candidate in sorted(path.rglob("*")):
            relative_dirs = set(candidate.relative_to(path).parts[:-1])
            if candidate.is_file() and candidate.suffix.lower() in CPP_SUFFIXES and not relative_dirs & SKIP_DIRS:
                found.append(candidate)
    return found


def python_targets(paths: Sequence[Path]) -> list[Path]:
    """Folders and .py files for ruff. Ruff finds the Python files in a folder and honors pyproject.toml."""

    return [path for path in paths if path.is_dir() or path.suffix == ".py"]


def ruff_command() -> list[str] | None:
    if shutil.which("ruff"):
        return ["ruff"]
    if shutil.which("uv"):
        return ["uv", "run", "ruff"]
    return None


def clang_format_command() -> list[str] | None:
    if shutil.which("uvx"):
        return ["uvx", "--from", f"clang-format=={CLANG_FORMAT_VERSION}", "clang-format"]
    if shutil.which("clang-format"):
        print(f"warning: using clang-format from PATH; CI uses {CLANG_FORMAT_VERSION}", file=sys.stderr)
        return ["clang-format"]
    return None


def run(command: Sequence[str]) -> int:
    print("$", " ".join(command), flush=True)
    code = subprocess.run(command, cwd=ROOT, check=False).returncode
    # A tool killed by a signal returns a negative code. max(-9, 0) would hide it, so report it as a failure.
    return code if code >= 0 else 1


def format_python(targets: Sequence[Path], check: bool) -> int:
    ruff = ruff_command()
    if ruff is None:
        print("error: ruff not found. Run `uv sync`, or install ruff.", file=sys.stderr)
        return 2
    paths = [str(target) for target in targets]
    imports = [*ruff, "check", "--select", "I", *([] if check else ["--fix"]), *paths]
    layout = [*ruff, "format", *(["--check"] if check else []), *paths]
    return max(run(imports), run(layout))


def format_cpp(files: Sequence[Path], check: bool) -> int:
    clang = clang_format_command()
    if clang is None:
        print("error: clang-format not found. Install uv (for uvx) or clang-format 17.", file=sys.stderr)
        return 2
    mode = ["--dry-run", "--Werror"] if check else ["-i"]
    return run([*clang, *mode, *[str(file) for file in files]])


def parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("paths", nargs="*", help="files or folders (default: the whole repo)")
    parser.add_argument("--file", help="one file to format")
    parser.add_argument("--check", action="store_true", help="change nothing; exit 1 if a file needs formatting")
    parser.add_argument("--python", action="store_true", help="Python only")
    parser.add_argument("--cpp", action="store_true", help="sketches and C++ only")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    explicit = [Path(p) for p in args.paths] + ([Path(args.file)] if args.file else [])
    explicit = [p if p.is_absolute() else Path.cwd() / p for p in explicit]
    missing = [p for p in explicit if not p.exists()]
    if missing:
        print(f"error: not found: {', '.join(str(p) for p in missing)}", file=sys.stderr)
        return 2

    want_python = args.python or not args.cpp
    want_cpp = args.cpp or not args.python
    status = 0

    if want_python:
        targets = python_targets(explicit) if explicit else [ROOT]
        if targets:
            status = max(status, format_python(targets, args.check))
    if want_cpp:
        roots = explicit if explicit else [ROOT / name for name in CPP_ROOTS if (ROOT / name).exists()]
        files = find_cpp_files(roots)
        if files:
            status = max(status, format_cpp(files, args.check))
        else:
            print("no sketches or C++ files to format")

    if status == 0:
        print("clean" if args.check else "formatted")
    elif status == 1 and args.check:
        print("needs formatting: run `python3 scripts/formatter.py`", file=sys.stderr)
    return status


if __name__ == "__main__":
    raise SystemExit(main())
