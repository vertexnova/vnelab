---
name: vnelab-new-sample
description: >
  Workflow for starting the next vnelab sample from ROADMAP.md. Use when the
  user says "next" or names a sample: read the roadmap entry, write the README
  in sample format, add code and tests, wire it into CI, update the roadmap, and
  commit locally.
---

# Start a new sample

Roadmap: `ROADMAP.md`. Layout: `samples/NN_track/NN_task/`, numbered from `00` with no gaps.

## Steps

1. **Read the entry.** Find the sample in `ROADMAP.md` and its placeholder README. Note its concept and its physical-AI link. Check `samples/NN_track/README.md` for the track's parts and the pin map in `samples/01_arduino/README.md` for Arduino work.
2. **Check what exists.** Reuse code from `src/vertexnova/lab/` and `samples/01_arduino/libraries/vnelab/`. Check `hardware/bom.md` for parts on hand.
3. **Plan with the user** when the circuit or approach has choices. Say the parts, the wiring, and what they should see, before they build.
4. **Write the README** in sample format (skill `vnelab-sample-readme`). Replace the placeholder. Do not paste an assignment.
5. **Write the code.** By default the user types the code and Claude guides; when the user asks Claude to write it, write it with comments that explain why. Sketch rules: skill `vnelab-arduino-sketch`. Python rules: skill `vnelab-python-style`. Before any wiring or power: skill `vnelab-bench-safety`.
6. **Verify it for real.** Sample with an Arduino sketch: compile with `--warnings all`, upload, and confirm the behavior with the user; look up the port first. Hardware sample without a sketch (for example a Raspberry Pi or camera task): run it on the real hardware and read what it does. Software-only sample (for example `08_rl/00_rl_basics`): run `main.py` for real and read its output.
7. **Add the checks.** A `main.py` that runs without hardware goes in `SAMPLES` in `tests/test_lab.py`. An Arduino sample has no `main.py`: log a run with `vnelab-log` into `data/run.csv` (it ends with the run checks, bad-line count included), draw it with `vnelab-plot`, and commit both with the plot; `tests/test_plot.py` picks the run up. `vnelab-diagnose data/run.csv` repeats the checks on the saved rows, but the CSV does not keep the lines that were rejected while logging: when that count matters (a README claim, a bug report), keep it from the `vnelab-log` output. A rule a second sketch needs moves into `libraries/vnelab` with a GoogleTest in `tests/cpp/`. Sketches are compiled and format-checked by CI automatically.
8. **Run the gate:** `scripts/test.sh`, the ASCII scan, and the link check.
9. **Update the roadmap.** Tick the box and move "Current task" in `ROADMAP.md`. Add new parts to `hardware/bom.md`.
10. **Commit on the branch** with a Conventional Commit. Do not push; that is the owner's call.

## Done means

The README's Expected Output was copied from a real run, and the gate passes. A hardware sample also needs the behavior seen on the hardware; a software-only sample needs a real run of `main.py`. A compile alone is not done.
