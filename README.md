# VertexNova Lab

VertexNova Lab (`vnelab`) is a task-by-task path from a blinking LED to a robot that learns: Arduino, a smart car, a Raspberry Pi, cameras, the SO-101 arm, imitation learning, simulation, reinforcement learning, and vision-language-action models. Each task is one folder with a README, your notes, and your code. The robot library that grows out of those tasks is `vertexnova.lab`.

VertexNova Engine remains the graphics project. vnelab is Python first, because LeRobot, MuJoCo, Isaac Lab, and the robot-learning models are Python. Firmware is C++.

Start with [ROADMAP.md](ROADMAP.md). The current task is named at the top of the roadmap.

## Layout

| Path | Role |
|---|---|
| [`ROADMAP.md`](ROADMAP.md) | Tracks, task checkboxes, current task, parts, reading |
| [`samples/`](samples/README.md) | The curriculum: `NN_track/NN_task/`, numbered from `00` |
| [`samples/01_arduino/libraries/vnelab/`](samples/01_arduino/libraries/vnelab/README.md) | The Arduino library the sketches share |
| `src/vertexnova/lab/` | The library: code that graduated from samples |
| [`hardware/`](hardware/README.md) | Parts list, wiring, CAD, operator note |
| [`robots/`](robots/README.md) | URDF, MJCF, and USD robot descriptions |
| `configs/` | Hardware and task files the code reads |
| [`docs/`](docs/README.md) | [Architecture](docs/architecture.md): layers, loops, firmware growth, invariants |
| `tests/` | Pytest, including every sample that runs without hardware |
| [`CODING_GUIDELINES.md`](CODING_GUIDELINES.md) | Python, Arduino C++, hardware safety, and sample conventions |
| [`.claude/skills/`](.claude/skills/) | Project skills that apply the guidelines while editing |

## Setup

Install [uv](https://docs.astral.sh/uv/) (`brew install uv` on the Mac), then from the repo root:

```bash
uv sync                      # Python 3.12, the package, and the dev tools
scripts/test.sh              # ruff, mypy, pytest
uv run vnelab-plot samples/01_arduino/02_serial_plot/data/run.csv       # summarize a logged run
uv run vnelab-diagnose samples/01_arduino/06_estop_lcd/data/run.csv   # what looks wrong in it
uv run python -m vertexnova.lab configs/so101_sim.yaml
```

Add `--extra hardware` to `uv sync` when a task talks to a real serial port. Arduino tools are in [`samples/01_arduino/setup.md`](samples/01_arduino/setup.md).

Format everything with `python3 scripts/formatter.py` (ruff for Python, clang-format 17 for sketches); add `--check` to only report. Optional, once: `uvx pre-commit install` runs ruff and clang-format on every commit.

## CI

GitHub Actions in [`.github/workflows/ci.yml`](.github/workflows/ci.yml):

- Lint and types: `ruff check`, `ruff format --check`, `mypy`.
- Tests: `pytest` on Linux and macOS, Python 3.10 and 3.12. No hardware needed.
- Arduino: every sketch and library example under `samples/` compiles for the Uno.
- Sketch format: `clang-format` 17 with the VertexNova style.

## License

Apache-2.0. Copyright 2026 Ajeet Singh Yadav.
