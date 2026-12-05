# Samples

The curriculum, in order. Eleven tracks, one folder per task, numbered from `00` with no gaps. [ROADMAP.md](../ROADMAP.md) has the checkboxes and the current task.

| Track | What you build |
|---|---|
| [`01_arduino`](01_arduino/README.md) | Electronics and embedded control on the Uno |
| [`02_smart_car`](02_smart_car/README.md) | A mobile robot: drive, safety, state machines, estimation |
| [`03_raspberry_pi`](03_raspberry_pi/README.md) | The robot computer, the camera, and a behavior-cloned car |
| [`04_perception`](04_perception/README.md) | Cameras as measuring instruments |
| [`05_follower`](05_follower/README.md) | The SO-101 follower arm, programmed directly |
| [`06_teleop`](06_teleop/README.md) | The leader arm and demonstrations |
| [`07_imitation`](07_imitation/README.md) | Learned policies from your own data |
| [`08_sim`](08_sim/README.md) | A MuJoCo twin and the sim-to-real gap |
| [`09_rl`](09_rl/README.md) | Reinforcement learning, then Isaac Lab on the Spark |
| [`10_vla`](10_vla/README.md) | Vision-language-action models |
| [`11_capstone`](11_capstone/README.md) | A meaningful robot of your own |

## A task folder

```
NN_task/
  README.md     what to build; written before the task starts
  notes.md      your notes; you write this
  NN_task.ino   Arduino sketch, when the task has one (name matches the folder)
  main.py       Python, when the task has one
```

A task README has these parts:

- **Concept**: the one idea this task teaches.
- **Physical AI**: where that idea shows up in a robot that learns.
- **Parts** and **Wire**: what is on the bench and where it connects.
- **Sketch to write** or **Code to write**: the behavior, not the code. You write the code.
- **Measure** and **Try**: predict, change one thing, measure, explain the gap.
- **Done when**: the check that ends the task. The next folder waits for it.

A README that says "Not started" is a placeholder. The full one is written when that task begins.

## notes.md

Copy this into a new task folder:

```markdown
# NN Title: notes

## Did

## Measured

| Quantity | Predicted | Measured | Why they differ |
|---|---|---|---|

## Learned

## Questions

## Physical AI link
```

## Running

From the repo root:

```bash
uv sync                                    # once, and after pyproject changes
uv run python samples/<track>/<task>/main.py
arduino-cli compile --fqbn arduino:avr:uno samples/<track>/<task>
scripts/test.sh                            # lint, types, tests
```

A `main.py` that runs without hardware goes into `SAMPLES` in [`tests/test_lab.py`](../tests/test_lab.py) so CI runs it.

## When code graduates

Code that works and is needed again moves out of `samples/`:

- Python into `src/vertexnova/lab/`, with a test in `tests/`.
- Arduino C++ into `firmware/`.

The sample then imports it, so the lesson stays readable and the library stays tested.
