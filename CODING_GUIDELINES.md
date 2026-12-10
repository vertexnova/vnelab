# VertexNova Lab Coding Guidelines

How code, firmware, samples, and docs are written in vnelab. The tools enforce the formatting. This file covers what they cannot: naming, structure, safety, and what a check is allowed to claim.

Scope: Python in `src/`, `tests/`, and `samples/**/main.py`. Arduino C++ in `samples/**/*.ino`, the VneLab library in `samples/01_arduino/libraries/VneLab/`, and its tests in `tests/arduino/`. Markdown everywhere. C++ libraries elsewhere in VertexNova follow their own `CODING_GUIDELINES.md`; the firmware style here is the same style, cut down for an 8-bit board.

## 1. Principles

- **One concept per sample.** A sample that teaches two things is two samples.
- **Safety before features.** A robot that cannot be stopped is not finished. See section 4.
- **Measure, then trust.** Real values go into `configs/*.yaml`. Code reads them and refuses a run that does not match.
- **Honest checks.** A check says what it proves. A function that computes from hard-coded numbers verifies a model, not the hardware, and its output and README must say so.
- **Keep it small.** No abstraction until a second sample needs it. Samples are lessons; reused code graduates to `src/vertexnova/lab/` or the VneLab library with a test (see [docs/architecture.md](docs/architecture.md)).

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

- Start every module with a one-line docstring and `from __future__ import annotations`.
- Data is a `@dataclass(frozen=True)`. Interfaces are a `typing.Protocol` (see `Robot` in `robots/base.py`). Prefer composition over inheritance.
- Type every function signature. Use `X | None`, not `Optional[X]`.
- Raise `ValueError` for bad input, `RuntimeError` for a bad state (for example writing before `connect()`), `KeyError` for an unknown name. No bare `except`.
- Library code (`src/`) does not `print`. It returns values; samples print.
- Hardware imports (`serial`, cameras) are lazy and sit behind the `hardware` extra, so `uv sync` and CI work with no hardware. Import for types under `TYPE_CHECKING`.
- Units: angles in the unit the hardware file says (`angle_unit`), lengths in metres, time in seconds, voltage in volts, unless the name says otherwise.

### Comments

Say why, not what. Keep a docstring to one line unless the behavior is surprising.

### Tests

- Every behavior in `src/` has a test in `tests/`. A bug fix ships with a test that fails without it.
- Tests are deterministic, fast, and need no hardware. Real-hardware checks are not in CI.
- A sample whose `main.py` runs without hardware is added to `SAMPLES` in `tests/test_lab.py`.
- Test the boundary values, not only the middle: the 149 ohm and 150 ohm cases in `circuit.py`, not only 220.

## 3. Arduino C++

### The toolchain you are writing for

- The Uno compiles with avr-gcc as `gnu++11`: no `if constexpr`, no structured bindings, no nested namespace syntax. Write `namespace vne { namespace lab {`.
- 2 KB of RAM, 32 KB of flash. No STL, no heap: no `new`, no `malloc`, no `String`. Use fixed-size arrays and `const char*`. Wrap constant strings in `F("...")`.
- Arduino turns warnings off by default. Compile with `--warnings all` and fix every one.

### Naming and format

Same as the VertexNova C++ style, cut down:

| Construct | Style | Example |
|---|---|---|
| Classes, structs | `PascalCase` | `RateLoop` |
| Functions, methods | `camelCase` | `readAngleDeg()` |
| Constants | `kPascalCase` | `kLampPin`, `kHalfPeriodMs` |
| Private members | `snake_case_` | `last_ms_` |
| Locals, parameters | `snake_case` | `target_deg` |
| Files | `snake_case` | `status_lamp.h` |

Pins and durations are named constants, never bare numbers in logic. Put the unit in the name: `kHalfPeriodMs`, `kBaud`. Four-space indent, 120 columns, formatted by [`.clang-format`](.clang-format):

```bash
python3 scripts/formatter.py --file path/to/sketch.ino
```

### Structure

- The folder and the `.ino` file share a name: `samples/01_arduino/00_blink/00_blink.ino`.
- Pins come from the track's pin map in `samples/01_arduino/README.md`. Do not move a pin between samples.
- `setup()` first puts every output in a safe state, then configures the rest. A floating H-bridge input can spin a motor.
- `loop()` is fixed work per pass. Once an actuator is wired, no `delay()` longer than a few milliseconds. Use `millis()` scheduling, so an estop press acts at once.
- Serial runs at 115200. Replies are machine-readable (`label:value,label:value` telemetry, which the Serial Plotter reads, or one number per line), not prose.
- Anything that drives an actuator has a command timeout and an estop path.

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
- Figures are SVG when drawn (they diff and render on GitHub), JPEG or PNG for photos. Render a diagram and look at it before committing it.

## 6. Text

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
