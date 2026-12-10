# ----------------------------------------------------------------------
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
# ----------------------------------------------------------------------

"""Every code file in vnelab starts with the VertexNova copyright banner.

C and C++ (.ino, .cpp, .h) use the /* */ form; a header puts it right after `#pragma once`.
Python and shell use the # form, after the shebang when there is one. CMake uses the #==== form.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CODE_ROOTS = ("samples", "src", "tests", "scripts")
SKIP_DIRS = {"build", "__pycache__", "node_modules"}

C_SUFFIXES = {".c", ".cpp", ".h", ".hpp", ".ino"}
HEADER_SUFFIXES = {".h", ".hpp"}
HASH_SUFFIXES = {".py", ".sh"}

_COPYRIGHT = r"Copyright \(c\) 20\d\d Ajeet Singh Yadav\. All rights reserved\."
_LICENSE = r'Licensed under the Apache License, Version 2\.0 \(the "License"\)'
_AUTHOR = r"Author:    Ajeet Singh Yadav"
_CREATED = r"Created:   [A-Z][a-z]+ 20\d\d"
_AUTODOC = r"Autodoc:   (yes|no)"

C_BANNER = re.compile(
    rf"/\* -+\n \* {_COPYRIGHT}\n \* {_LICENSE}\n \*\n \* {_AUTHOR}\n \* {_CREATED}\n"
    rf" \*\n \* {_AUTODOC}\n \* -+\n \*/\n"
)
HASH_BANNER = re.compile(rf"# -+\n# {_COPYRIGHT}\n# {_LICENSE}\n#\n# {_AUTHOR}\n# {_CREATED}\n# -+\n")
CMAKE_BANNER = re.compile(rf"#=+\n# {_COPYRIGHT}\n# {_LICENSE}\n#\n# {_AUTHOR}\n# {_CREATED}\n#\n# {_AUTODOC}\n#=+\n")


def _is_cmake(path: Path) -> bool:
    return path.name == "CMakeLists.txt" or path.suffix == ".cmake"


def _is_code(path: Path) -> bool:
    return path.suffix in C_SUFFIXES | HASH_SUFFIXES or _is_cmake(path)


def _skipped(path: Path) -> bool:
    parts = path.relative_to(ROOT).parts[:-1]
    return any(p in SKIP_DIRS or p.startswith(".") or p.endswith(".egg-info") for p in parts)


def _code_files() -> list[Path]:
    found = (p for root in CODE_ROOTS for p in (ROOT / root).rglob("*") if p.is_file())
    return sorted(p for p in found if _is_code(p) and not _skipped(p))


def banner_problem(path: Path, text: str) -> str | None:
    """Return why `text` (the content of `path`) lacks the banner, or None when it has it."""
    if path.suffix in C_SUFFIXES:
        if path.suffix in HEADER_SUFFIXES:
            if not text.startswith("#pragma once\n"):
                return "a header must start with #pragma once"
            text = text.removeprefix("#pragma once\n")
        return None if C_BANNER.match(text) else "no /* */ banner at the top"
    if path.suffix in HASH_SUFFIXES:
        if text.startswith("#!"):
            text = text.split("\n", 1)[1] if "\n" in text else ""
        return None if HASH_BANNER.match(text) else "no # banner at the top (after any shebang)"
    if _is_cmake(path):
        return None if CMAKE_BANNER.match(text) else "no #==== banner at the top"
    return f"not a code file: {path.name}"


CODE_FILES = _code_files()


def test_code_files_cover_every_kind() -> None:
    names = {p.suffix or p.name for p in CODE_FILES} | {p.name for p in CODE_FILES if _is_cmake(p)}
    for kind in (".ino", ".cpp", ".h", ".py", ".sh", "CMakeLists.txt"):
        assert kind in names, f"no {kind} file found: the file walk is broken"


@pytest.mark.parametrize("path", CODE_FILES, ids=lambda p: p.relative_to(ROOT).as_posix())
def test_code_file_starts_with_banner(path: Path) -> None:
    problem = banner_problem(path, path.read_text(encoding="utf-8"))
    assert problem is None, f"{path.relative_to(ROOT)}: {problem}"


@pytest.fixture
def banners() -> dict[str, str]:
    """One real banner of each form, taken from a file that has it."""
    sources = {
        "c": (C_BANNER, "samples/01_arduino/00_blink/00_blink.ino"),
        "hash": (HASH_BANNER, "tests/test_copyright.py"),
        "cmake": (CMAKE_BANNER, "tests/cpp/CMakeLists.txt"),
    }
    found = {}
    for form, (pattern, name) in sources.items():
        match = pattern.search((ROOT / name).read_text(encoding="utf-8"))
        assert match is not None, f"{name} has no {form} banner"
        found[form] = match.group(0)
    return found


def test_checker_accepts_each_banner_form(banners: dict[str, str]) -> None:
    c, py, cmake = banners["c"], banners["hash"], banners["cmake"]
    assert banner_problem(Path("a.cpp"), c + "\nint x;\n") is None
    assert banner_problem(Path("a.ino"), c) is None
    assert banner_problem(Path("a.h"), "#pragma once\n" + c) is None
    assert banner_problem(Path("a.py"), py + '\n"""Doc."""\n') is None
    assert banner_problem(Path("a.py"), "#!/usr/bin/env python3\n" + py) is None
    assert banner_problem(Path("a.sh"), "#!/usr/bin/env bash\n" + py) is None
    assert banner_problem(Path("CMakeLists.txt"), cmake) is None


def test_checker_rejects_a_missing_or_late_banner(banners: dict[str, str]) -> None:
    c, py = banners["c"], banners["hash"]
    assert banner_problem(Path("a.cpp"), "int x;\n") is not None
    assert banner_problem(Path("a.cpp"), "#include <x.h>\n" + c) is not None
    assert banner_problem(Path("a.py"), '"""Doc."""\n' + py) is not None
    assert banner_problem(Path("a.py"), "") is not None
    assert banner_problem(Path("CMakeLists.txt"), py) is not None


def test_checker_wants_pragma_once_before_the_header_banner(banners: dict[str, str]) -> None:
    c = banners["c"]
    assert banner_problem(Path("a.h"), c) == "a header must start with #pragma once"
    assert banner_problem(Path("a.h"), c + "#pragma once\n") is not None


def test_checker_wants_the_license_line(banners: dict[str, str]) -> None:
    c = banners["c"]
    no_license = "\n".join(line for line in c.splitlines() if "Apache" not in line) + "\n"
    assert banner_problem(Path("a.cpp"), no_license) is not None
