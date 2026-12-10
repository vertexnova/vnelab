#!/usr/bin/env bash
# ----------------------------------------------------------------------
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
# ----------------------------------------------------------------------

# Lint, format check, and tests. Same steps as CI, minus the Arduino compile.
# The C++ library tests (tests/cpp) run when cmake is on PATH.
set -euo pipefail
cd "$(dirname "$0")/.."
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest

if command -v cmake >/dev/null 2>&1; then
    cmake -S tests/cpp -B build/cpp
    cmake --build build/cpp -j 4
    ctest --test-dir build/cpp --output-on-failure
    uvx --from clang-tidy==20.1.0 clang-tidy -p build/cpp --quiet samples/01_arduino/libraries/vnelab/src/*/*.cpp
else
    echo "cmake not found: skipped the C++ library tests (tests/cpp)."
fi
