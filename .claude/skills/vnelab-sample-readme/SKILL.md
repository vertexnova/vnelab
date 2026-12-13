---
name: vnelab-sample-readme
description: >
  Format for a vnelab sample README. Use when writing or reviewing
  samples/**/README.md: the VertexNova sample structure, figures, expected
  output, honest claims, and plain ASCII. A reference sample is
  samples/01_arduino/00_blink.
---

# vnelab sample README

Full text: `samples/README.md`. Reference: `samples/01_arduino/00_blink/README.md`. Models in other repos: `vneevents/examples/01_hello_events/README.md`, `vnetestbed/samples/glfw_opengl/00_hello_testbed/README.md`.

A sample README describes a sample. It is not an assignment: no "you write", no "Done when", no "Stop here".

## Structure, in this order

About 100 to 120 lines. Safety checks are never trimmed to meet that. A large task built in steps keeps one folder: an overview `README.md` (safety, build, how to run it, a step table) and one `stepN_<name>.md` per step with sections 2 and 6 to 9; reference `samples/01_arduino/10_smart_car`.

1. `# NN - Title`, then one or two sentences: what it is and what it proves.
2. **What This Sample Shows**: up to 5 numbered items; the last is **Physical AI step**.
3. **Circuit and Output** (hardware samples): schematic, then a photo or the run plot, each with `*Figure N: caption.*`.
4. **Hardware and Wiring**: parts in a few lines, the wiring diagram, a From/To table for readers who cannot see the image, and every safety check in full.
5. **Building, Uploading, Running**: one command block from the repo root: compile (with `--library samples/01_arduino/libraries/vnelab` when the sketch includes `vnelab.h`), `board list`, upload, `vnelab-log`, `vnelab-plot`.
6. **Expected Output**: what the board does, the compile size line, and real output (a few telemetry lines or `vnelab-plot` on the committed run), at most about 10 lines.
7. **Try It**: 3 items of predict, change one thing, measure, explain the gap.
8. **Key Concepts** as two lists, `### Arduino` and `### Circuit 101`, 3 to 5 bullets each, one formula where it fits.
9. **Code Structure** (the sketch, the vnelab modules it uses, their tests in `tests/cpp/`), **Troubleshooting** (3 rows: symptom, likely cause), **Where This Goes** (one line, then `Next:`).

## Rules

- Claims match what was checked. If a number was computed from a model or hard-coded values, say so. Do not write "proves the LED lights" from a simulation. Say when a committed run was recorded with an older sketch.
- Paste real output. Run the command, then copy it.
- Drawn figures are SVG in `images/`. Render and look at each one before committing. Photos must not carry location metadata; check with `mdls` or `exiftool`.
- Captions say what the figure shows. A still photo cannot show blinking: say which part it catches.
- Relative links only, and they resolve. Check them.
- Plain ASCII: no em dashes, curly quotes, arrows other than `->`, or emoji.
- An unstarted sample keeps a short placeholder: "Not started", the concept, and the physical-AI link.

## Check

```bash
LC_ALL=C grep -n '[^[:print:][:space:]]' samples/NN_track/NN_task/README.md   # prints nothing
find samples/NN_track/NN_task/images -name '*.svg' -exec xmllint --noout {} +   # silent if there are no SVGs
```
