# Samples

The curriculum, in order. Ten tracks, one folder per task, numbered from `00` with no gaps. [ROADMAP.md](../ROADMAP.md) has the checkboxes and the current task.

| Track | What you build |
|---|---|
| [`01_arduino`](01_arduino/README.md) | Electronics and embedded control on the Uno, ending in the smart car |
| [`02_raspberry_pi`](02_raspberry_pi/README.md) | The robot computer, the camera, and a behavior-cloned car |
| [`03_perception`](03_perception/README.md) | Cameras as measuring instruments |
| [`04_follower`](04_follower/README.md) | The SO-101 follower arm, programmed directly |
| [`05_teleop`](05_teleop/README.md) | The leader arm and demonstrations |
| [`06_imitation`](06_imitation/README.md) | Learned policies from your own data |
| [`07_sim`](07_sim/README.md) | A MuJoCo twin and the sim-to-real gap |
| [`08_rl`](08_rl/README.md) | Reinforcement learning, then Isaac Lab on the Spark |
| [`09_vla`](09_vla/README.md) | Vision-language-action models |
| [`10_capstone`](10_capstone/README.md) | A meaningful robot of your own |

## A task folder

```
NN_task/
  README.md     the sample: what it shows, how to build and run it
  NN_task.ino   Arduino sketch, when the sample has one (name matches the folder)
  main.py       Python, when the sample has one (not in 01_arduino)
  data/run.csv  a run logged with vnelab-log, for an Arduino sample
  images/       photos and schematics the README uses
```

Each README follows the VertexNova sample format, as in `vneevents/examples/` and `vnetestbed/samples/`:

- **What This Sample Shows**: up to 5 numbered items; the last is the **Physical AI step**.
- **Circuit and Output**: the schematic, then a photo or a plot of the result, each with a caption, when there is hardware.
- **Hardware and Wiring**: the parts in a few lines, the wiring figure, a From/To table, and the safety checks in full.
- **Building, Uploading, Running**: one command block from the repo root (compile, board list, upload, `vnelab-log`, `vnelab-plot`).
- **Expected Output**: what the board does and the real output, at most about 10 lines of it.
- **Try It**: 3 items of predict, change one thing, measure, explain the gap.
- **Key Concepts**: two short lists, **Arduino** and **Circuit 101**, 3 to 5 bullets each, a formula where one fits.
- **Code Structure** (the sketch, the library modules it uses, their tests), **Troubleshooting** (3 rows), **Where This Goes** (one line, then Next).

Aim for 100 to 120 lines, so a README can be revised in one sitting. Safety checks are never trimmed.

A large task built in steps (`01_arduino/10_smart_car`) keeps one folder: `README.md` is the overview (safety, build, how to run it, a step table), and each step has its own `stepN_<name>.md` in the same format.

A README that says "Not started" is a placeholder. The full one is written when that task begins. Notes are optional: add a `notes.md` to a task folder if you want one.

## Running

From the repo root:

```bash
uv sync                                    # once, and after pyproject changes
uv run python samples/<track>/<task>/main.py
uv run vnelab-plot samples/<track>/<task>/data/run.csv    # an Arduino sample's logged run
arduino-cli compile --fqbn arduino:avr:uno samples/<track>/<task>
scripts/test.sh                            # lint, types, tests
```

A `main.py` that runs without hardware goes into `SAMPLES` in [`tests/test_lab.py`](../tests/test_lab.py) so CI runs it. A committed `data/run.csv` is loaded by [`tests/test_plot.py`](../tests/test_plot.py).

## When code graduates

Code that works and is needed again moves out of `samples/`:

- Python into `src/vertexnova/lab/`, with a test in `tests/`.
- Arduino C++ into [`01_arduino/libraries/vnelab/`](01_arduino/libraries/vnelab/README.md), with a host test in `tests/cpp/`.

The sample then imports it, so the lesson stays readable and the library stays tested.
