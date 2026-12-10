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
2. Pins come from `vne::lab::pins` (`namespace pins = vne::lab::pins;`, then `pins::kLamp`); do not move one. Durations are named constants with the unit in the name: `kHalfPeriodMs`. Only 00_blink has no library.
3. `setup()` puts every output in a safe state first, then configures the rest. From 06 on it starts with `pins::motorPinsBegin()`; an estop's make-safe calls `pins::motorPinsLow()`.
4. Once an actuator is wired, no long `delay()`. Use `vne::lab::RateLoop` so an estop acts at once. A plain blink may use `delay()`.
5. The Uno is `gnu++11`, 2 KB RAM: no STL, no heap, no `String`. Use fixed arrays and `F("...")`.
6. Serial at 115200. Telemetry is `label:value,label:value` per line through `vne::lab::TelemetryLine` (the Serial Plotter format, parsed by `vertexnova.lab.telemetry`, spelled out in `docs/telemetry.md`); a reply is one number per line. Not prose. From 06 on the line starts with `t_ms`, the board's `millis()`: the host tools time a run by it.
7. Anything that drives an actuator has a command timeout and an estop path.
8. Naming (vne): `PascalCase` classes, `camelCase` functions, `kPascalCase` constants, `snake_case_` private members, `g_` sketch globals, `s_` static locals, `is_`/`has_` booleans, `enum class` with `e` values and explicit numbers. Four spaces, 120 columns.
9. Comments say why. The copyright banner first, then a header comment with the telemetry line and the circuit.
10. Reuse before writing: if a rule is already in `libraries/vnelab` (debounce, estop, ramp, supply window, bridge, range), call it. A new rule that a second sketch needs moves into the library with a test in `tests/cpp/`.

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
