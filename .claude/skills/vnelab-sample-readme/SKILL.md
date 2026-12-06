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

1. `# NN - Title`, then one or two sentences: what it is and what it proves.
2. **What This Sample Shows**: a short numbered list. Include the link to physical AI.
3. **Circuit and Output** (hardware samples): schematic, then a photo of the result, each with `*Figure N: caption.*`.
4. **Hardware** and **Wiring**: parts, a wiring diagram, and a connection table (From, To) for readers who cannot see the image.
5. **Building**, **Uploading**, **Running**: exact commands from the repo root.
6. **Expected Output**: what the board does, and the real output of `main.py`, copied from a run.
7. **Try It**: a checklist of predict, change one thing, measure, explain the gap.
8. **Key Concepts**, **Code Structure**, **Troubleshooting** (symptom, likely cause), **Where This Goes**.

## Rules

- Claims match what was checked. If `main.py` computes from hard-coded values, say it verifies a model. Do not write "proves the LED lights" from a simulation.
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
