---
name: vnelab-arduino-sketch
description: >
  Rules for Arduino Uno sketches in vnelab. Use when writing, formatting,
  compiling, or uploading a .ino or vnelab library code under samples/: avr-gcc gnu++11
  limits, naming, pin map, safe setup, non-blocking timing, serial format, and
  the arduino-cli commands.
---

# vnelab Arduino sketch

Full text: `CODING_GUIDELINES.md` section 3. Pin map: `samples/01_arduino/README.md`.

## Rules

1. Folder and file share a name: `samples/01_arduino/NN_name/NN_name.ino`.
2. Pins and durations are named constants with the unit in the name: `kLampPin`, `kHalfPeriodMs`. Pins come from the pin map; do not move one.
3. `setup()` puts every output in a safe state first (H-bridge pins low), then configures the rest.
4. Once an actuator is wired, no long `delay()`. Use `millis()` so an estop acts at once. A plain blink may use `delay()`.
5. The Uno is `gnu++11`, 2 KB RAM: no STL, no heap, no `String`. Use fixed arrays and `F("...")`.
6. Serial at 115200. Telemetry is `label:value,label:value` per line (the Serial Plotter format, parsed by `vertexnova.lab.telemetry`); a reply is one number per line. Not prose.
7. Anything that drives an actuator has a command timeout and an estop path.
8. Naming: `PascalCase` classes, `camelCase` functions, `kPascalCase` constants, `snake_case_` private members. Four spaces, 120 columns.
9. Comments say why. State the circuit in a header comment.

## Build and upload

From the repo root. Find the port every time: it changes with the USB socket.

```bash
arduino-cli board list                                   # e.g. /dev/cu.usbmodem11401
python3 scripts/formatter.py --file samples/01_arduino/NN_name/NN_name.ino
arduino-cli compile --fqbn arduino:avr:uno --warnings all samples/01_arduino/NN_name
arduino-cli upload -p <port> --fqbn arduino:avr:uno samples/01_arduino/NN_name
```

Compile with `--warnings all` (Arduino hides warnings by default) and fix every one. Check the size line against 32256 bytes of flash and 2048 bytes of RAM. Sketches that include `vnelab.h` need `--library samples/01_arduino/libraries/vnelab`.

## Before you upload

- Is the circuit safe? See the `vnelab-bench-safety` skill.
- Does the upload need the serial monitor closed? Close it: the monitor and the upload share the port.
- After upload, say what you expect to see, then check it.

## CI

CI compiles every `.ino` under `samples/` (library examples included) for `arduino:avr:uno` and checks clang-format 17. A sketch that does not build or is not formatted fails the check.
