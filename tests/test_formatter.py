# ----------------------------------------------------------------------
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
# ----------------------------------------------------------------------

"""scripts/formatter.py: file discovery, usage errors, and ruff check and fix modes."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import ModuleType

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("vnelab_formatter", ROOT / "scripts" / "formatter.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


formatter = _load()


def test_find_cpp_files_picks_sketches_and_skips_other_files_and_cache_folders(tmp_path: Path) -> None:
    (tmp_path / "a").mkdir()
    (tmp_path / "a" / "a.ino").write_text("")
    (tmp_path / "a" / "notes.md").write_text("")
    (tmp_path / "a" / "util.h").write_text("")
    (tmp_path / "build").mkdir()
    (tmp_path / "build" / "skip.cpp").write_text("")
    (tmp_path / "out").mkdir()
    (tmp_path / "out" / "skip.ino").write_text("")

    found = [p.name for p in formatter.find_cpp_files([tmp_path])]
    assert found == ["a.ino", "util.h"]


def test_find_cpp_files_accepts_a_single_file(tmp_path: Path) -> None:
    sketch = tmp_path / "x.ino"
    sketch.write_text("")
    other = tmp_path / "x.txt"
    other.write_text("")
    assert formatter.find_cpp_files([sketch]) == [sketch]
    assert formatter.find_cpp_files([other]) == []


def test_python_targets_keeps_folders_and_py_files(tmp_path: Path) -> None:
    script = tmp_path / "a.py"
    script.write_text("")
    sketch = tmp_path / "a.ino"
    sketch.write_text("")
    assert formatter.python_targets([tmp_path, script, sketch]) == [tmp_path, script]


def test_run_reports_a_signal_killed_tool_as_a_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    class Killed:
        returncode = -9

    monkeypatch.setattr(formatter.subprocess, "run", lambda *a, **k: Killed())
    assert formatter.run(["tool"]) == 1
    assert max(formatter.run(["tool"]), 0) != 0


def test_a_missing_path_is_a_usage_error(tmp_path: Path) -> None:
    assert formatter.main([str(tmp_path / "nope.py")]) == 2


@pytest.mark.skipif(formatter.ruff_command() is None, reason="ruff is not installed")
def test_check_reports_an_unformatted_file_and_leaves_it_alone(tmp_path: Path) -> None:
    source = tmp_path / "messy.py"
    source.write_text("x=1\n")
    assert formatter.main(["--check", "--python", str(source)]) == 1
    assert source.read_text() == "x=1\n"


@pytest.mark.skipif(formatter.ruff_command() is None, reason="ruff is not installed")
def test_format_rewrites_a_file_and_check_then_passes(tmp_path: Path) -> None:
    source = tmp_path / "messy.py"
    source.write_text("x=1\n")
    assert formatter.main(["--python", str(source)]) == 0
    assert source.read_text() == "x = 1\n"
    assert formatter.main(["--check", "--python", str(source)]) == 0
