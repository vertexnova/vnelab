# VertexNova Lab Coding Guidelines

How code, firmware, samples, and docs are written in vnelab. The tools enforce the formatting. This file covers what they cannot: naming, structure, safety, and what a check is allowed to claim.

Scope: Python in `src/`, `tests/`, and `samples/**/main.py`. Arduino C++ in `samples/**/*.ino`, the vnelab library in `samples/01_arduino/libraries/vnelab/`, and its tests in `tests/cpp/`. Markdown everywhere. The Arduino C++ follows the VertexNova C++ guidelines, with the limits of an 8-bit board (section 3).

## 1. Principles

- **One concept per sample.** A sample that teaches two things is two samples.
- **Safety before features.** A robot that cannot be stopped is not finished. See section 4.
- **Measure, then trust.** Real values go into `configs/*.yaml`. Code reads them and refuses a run that does not match.
- **Honest checks.** A check says what it proves. A function that computes from hard-coded numbers verifies a model, not the hardware, and its output and README must say so.
- **Keep it small.** No abstraction until a second sample needs it. Samples are lessons; reused code graduates to `src/vertexnova/lab/` or the vnelab library with a test (see [docs/architecture.md](docs/architecture.md)).

## 2. Python

### Tools

`uv` manages the environment. `ruff` lints and formats (line length 120, rules `E F W I B UP`). `mypy` checks types over `src` and `tests`. `pytest` runs the tests. All of them run in CI and in one command:

```bash
scripts/test.sh
```

`scripts/formatter.py` is the one command for formatting: it runs `ruff` on Python and clang-format 17 on sketches and C++, with the same versions as CI. `python3 scripts/formatter.py` formats everything, `--check` changes nothing and exits 1 if a file needs formatting, and `--python`, `--cpp`, a folder, or `--file` narrows it.

Do not silence a rule with a blanket `noqa`. Fix the code, or change the rule in `pyproject.toml` with a reason.

### Naming

PEP 8. The C++ naming of the VertexNova libraries does not apply to Python.

| Construct | Style | Example |
|---|---|---|
| Modules, packages, files | `snake_case` | `serial_joint.py` |
| Functions, methods, variables | `snake_case` | `load_hardware`, `supply_measured_v` |
| Classes | `PascalCase` | `SimRobot`, `Hardware` |
| Constants | `UPPER_SNAKE` | `MIN_RESISTOR_OHMS` |
| Private | leading `_` | `_optional_float` |

Put the unit in the name when a number has one: `supply_v`, `resistor_ohms`, `episode_s`, `link_lengths_m`, `angle_rad`. A bare `angle` or `delay` is a bug waiting for a unit mix-up.

### Structure

- Start every module with the copyright banner (section 6), a one-line docstring, and `from __future__ import annotations`.
- Data is a `@dataclass(frozen=True)`. Interfaces are a `typing.Protocol` (see `Robot` in `robots/base.py`). Prefer composition over inheritance.
- Type every function signature. Use `X | None`, not `Optional[X]`.
- Raise `ValueError` for bad input, `RuntimeError` for a bad state (for example writing before `connect()`), `KeyError` for an unknown name. No bare `except`.
- Library code (`src/`) does not `print`. It returns values, and reports progress and problems through `logger = logging.getLogger(__name__)`, never configuring logging itself. A command calls `setup_logging()` from `vertexnova.lab.log` once (`-v` adds debug), prints its result to stdout, and leaves messages to the logger on stderr: `info` for progress, `warning` when something is off but the command goes on, `error` when it stops, `debug` for detail. This is the standard `logging` module, not loguru: LeRobot and Isaac Lab use it too, so their messages and ours share one setup.
- Hardware imports (`serial`, cameras) are lazy and sit behind the `hardware` extra, so `uv sync` and CI work with no hardware. Import for types under `TYPE_CHECKING`.
- Units: angles in the unit the hardware file says (`angle_unit`), lengths in metres, time in seconds, voltage in volts, unless the name says otherwise.

### Comments

Say why, not what. Keep a docstring to one line unless the behavior is surprising.

### Tests

- Every behavior in `src/` has a test in `tests/`. A bug fix ships with a test that fails without it.
- Tests are deterministic, fast, and need no hardware. Real-hardware checks are not in CI.
- A sample whose `main.py` runs without hardware is added to `SAMPLES` in `tests/test_lab.py`.
- Test the boundary values, not only the middle: a supply just under and just at `BROWNOUT_RATIO` of nominal in `diagnostics.py`, not only a flat battery, and a loop interval just at and just over `STALL_FACTOR` times the usual one.

## 3. Arduino C++

The VertexNova C++ guidelines apply: [`vnegfx/CODING_GUIDELINES.md`](https://github.com/vertexnova/vnegfx/blob/main/CODING_GUIDELINES.md) is the full text, and the vneskills `vne-coding-style`, `vne-header-hygiene` and `vne-testing` skills are the checklists. This section is the short form, plus the places where the Uno forces a difference.

### The toolchain you are writing for

- The Uno compiles with avr-gcc as `gnu++11`. Not available: `if constexpr`, structured bindings, nested namespace syntax (write `namespace vne { namespace lab {`), `[[nodiscard]]`, `std::optional`, `std::string_view`, `std::span`.
- 2 KB of RAM, 32 KB of flash. No STL, no heap: no `new`, `malloc`, smart pointers or `String`. Use fixed-size arrays, `constexpr`, and `F("...")` for constant strings.
- Exceptions are off. Methods are still marked `noexcept`, as in the other vne repos.
- Arduino turns warnings off by default. Compile with `--warnings all` and fix every one in vnelab code. Warnings from a third-party library (LiquidCrystal I2C) are not ours.

### Naming

| Construct | Style | Example |
|---|---|---|
| Classes, structs | `PascalCase` | `RateLoop`, `MinMeanWindow` |
| Enums | `enum class`, `PascalCase`; values `e` + `PascalCase` with explicit numbers | `Pattern::eStop = 1` |
| Functions, methods | `camelCase` | `tryTick()`, `rampToward()` |
| Constants | `k` + `PascalCase`, unit in the name | `kLampPin`, `kHalfPeriodMs` |
| Private members | `snake_case_` | `last_us_` |
| Static members | `s_` + `snake_case_` | `s_instance_` |
| Globals in a sketch | `g_` + `snake_case` | `g_estop`, `g_phase` |
| Static locals (state kept in `loop()`) | `s_` + `snake_case` | `s_last_print_ms` |
| Booleans | `is_`, `has_`, `can_`, `should_`; getters `isX()`, `hasX()` | `is_latched_`, `isLatched()` |
| Public struct members, locals, parameters | `snake_case` | `is_latched`, `now_ms` |
| Namespaces | lowercase | `vne::lab`, `vne::lab::pins` |
| Files | `snake_case` | `status_lamp.h` |

Pins and durations are named constants, never bare numbers in logic. Four-space indent, 120 columns, formatted by [`.clang-format`](.clang-format):

```bash
python3 scripts/formatter.py --file path/to/sketch.ino
```

### Files and classes

- A header starts with `#pragma once` on line 1, then the copyright banner, then a Doxygen block (`@file`, `@brief`, and where the module was born). A `.cpp` or `.ino` starts with the banner. The banner forms are in section 6.
- Includes in groups, a blank line between them: the file's own header (in a `.cpp`), then library headers (`"core/debouncer.h"`), then `<Arduino.h>` and other Arduino libraries. Every header compiles on its own.
- The library has two layers. `src/core/` is plain C++11 and never includes `Arduino.h`: it takes times and readings as arguments. `src/arduino/` touches pins, interrupts and `Print`, and calls `core/`. Put a rule in `core/` whenever it can take its inputs as arguments.
- `explicit` on single-argument constructors. Members get in-class defaults (`bool is_on_{false};`); the initializer list sets only injected values.
- `const` on methods that do not change state. Doxygen `@brief`, `@param`, `@return` on the public API; `@warning` on anything that runs inside an interrupt.
- Order in a class: public types and constants, constructors, public methods, private methods, private members.

### Sketch structure

- The folder and the `.ino` file share a name: `samples/01_arduino/00_blink/00_blink.ino`.
- Pins come from `vne::lab::pins` (`src/arduino/pin_map.h`), which the pin table in `samples/01_arduino/README.md` mirrors. Do not move a pin between samples.
- `setup()` first puts every output in a safe state, then configures the rest. From 06 on that starts with `pins::motorPinsBegin()`: a floating H-bridge input can spin a motor.
- `loop()` is fixed work per pass. Once an actuator is wired, no `delay()` longer than a few milliseconds. Use `RateLoop`, so an estop press acts at once.
- Serial runs at 115200. Replies are machine-readable (`label:value,label:value` telemetry through `TelemetryLine`, or one number per line), not prose.
- Anything that drives an actuator has a command timeout and an estop path.

### Tests

- Every library module has a GoogleTest file named after its header: `src/core/debouncer.h` -> `tests/cpp/core/debouncer_test.cpp`, `src/arduino/estop.h` -> `tests/cpp/arduino/estop_test.cpp`.
- One behavior per `TEST_F`, a `<Module>Test` fixture, Arrange / Act / Assert. No sleeps: `arduino/` tests run against the fake core in `tests/cpp/fake/`, where the test moves the clock and sets the pins.
- Run them with `cmake -S tests/cpp -B build/cpp && cmake --build build/cpp && ctest --test-dir build/cpp --output-on-failure`. `scripts/test.sh` does the same when `cmake` is installed.
- [`.clang-tidy`](.clang-tidy) checks the naming table above and a few modernize and bugprone rules, over the library, as errors: `uvx --from clang-tidy==20.1.0 clang-tidy -p build/cpp --quiet samples/01_arduino/libraries/vnelab/src/*/*.cpp`. CI job `cpp-tests` runs the tests and clang-tidy.
- The Uno wins over a style check. If a suggested rewrite costs RAM or flash, keep the old form, measure it, and say why in a `NOLINT` comment (see `motorPinsBegin()` in `pin_map.cpp`).

## 4. Hardware safety

These hold in every sample, and the README of any sample that touches them repeats them.

- **Power off to rewire.** Unplug USB before you move a wire.
- **Every LED has a resistor.** At least 150 ohm on a 5 V pin. An Uno pin is good for about 20 mA, 40 mA absolute.
- **Check for a short first.** Meter on continuity across 5 V and GND: no beep. Then power.
- **Motors never run from the Uno 5 V pin.** They get the pack or the bench supply, and the grounds are tied.
- **Meter leads.** Put the red probe back in the V jack after measuring current. A meter left on mA shorts the next thing you touch.
- **Limits are measured.** Joint limits and supply voltage come from the bench, not from a guess.
- **Stop is always possible.** Estop in firmware, a clamp in the library, a timeout on the transport.

## 5. Samples

- One folder per sample under `samples/NN_track/NN_task/`, numbered from `00` with no gaps. `README.md` follows the sample format in [samples/README.md](samples/README.md).
- A `main.py` exposes `run() -> int` (0 means pass, with defaults so a test can call `run()`), finds the repo with `ROOT = Path(__file__).resolve().parents[3]`, prints one line per check, and ends with `raise SystemExit(run(...))`. Values that describe the user's build (a resistor, a measured voltage) come from `configs/*.yaml` or a command-line argument, never from a literal.
- A `main.py` and its README state what it verifies. If the check uses hard-coded values or a model, say so. Do not claim hardware proof from a simulation.
- An Arduino sample has no `main.py`. Its run is logged with `vnelab-log` into `data/run.csv`, drawn with `vnelab-plot`, and checked with `vnelab-diagnose` (`tests/test_plot.py` and `tests/test_diagnostics.py` load every committed run). Its lines follow [docs/telemetry.md](docs/telemetry.md), with the board clock `t_ms` first from 06 on. Its rules live in the sketch or in `libraries/vnelab`, tested in `tests/cpp/`; there is no Python copy of them.
- Figures are SVG when drawn (they diff and render on GitHub), JPEG or PNG for photos. Render a diagram and look at it before committing it.

## 6. Text

- Every code file starts with the VertexNova copyright banner: sketches, C++, Python, shell and CMake. C and C++ use the `/* */` form, first in a `.cpp` or `.ino` and right after `#pragma once` in a header. Python and shell use the `#` form, after the shebang if there is one, before the docstring. CMake uses the `#====` form. Copy it from a file next to yours and set `Created:` to the month you write it. [`tests/test_copyright.py`](tests/test_copyright.py) checks every file under `samples/`, `src/`, `tests/` and `scripts/`.

```python
# ----------------------------------------------------------------------
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
# ----------------------------------------------------------------------
```

- Plain ASCII in code, comments, docs, and commit messages: no em dashes, no curly quotes, no arrows other than `->`, no emoji. Terse prose. See the `plain-ascii-authoring` skill in `vneskills`.
- Scan before committing:

```bash
LC_ALL=C grep -rn '[^[:print:][:space:]]' --exclude-dir=.git --exclude-dir=.venv \
  --include="*.md" --include="*.py" --include="*.ino" --include="*.svg" --include="*.sh" \
  --include="*.h" --include="*.hpp" --include="*.c" --include="*.cc" --include="*.cpp" .
```

## 7. Git

- Conventional Commits: `feat:`, `fix:`, `docs:`, `chore:`, with an optional scope such as `feat(samples):`.
- Work on a branch. Pushing and opening pull requests is the repo owner's call.
- Before a commit: `scripts/test.sh`, the clang-format check on changed sketches, `arduino-cli compile --warnings all` on changed sketches, and the ASCII scan.

## 8. Skills

Project skills in [`.claude/skills/`](.claude/skills/) apply these rules while editing:

| Skill | Use it when |
|---|---|
| `vnelab-python-style` | writing or reviewing Python in `src/`, `tests/`, or a `main.py` |
| `vnelab-arduino-sketch` | writing, building, or uploading a sketch |
| `vnelab-bench-safety` | wiring, powering, or measuring a circuit |
| `vnelab-sample-readme` | writing or reviewing a sample README |
| `vnelab-new-sample` | starting a new sample from the roadmap |
