# VneLab

The Arduino library of the `01_arduino` track: small, heap-free C++ that more than one sketch uses. It runs on the Uno only (`architectures=avr`). The Pi and the SO-101 tracks are Python.

When a second sketch needs a piece of a first sketch's code, that piece moves here, gets a host test in [`tests/arduino/`](../../../../tests/arduino/), and later sketches include it.

## Modules

| Module | What it does | Born in |
|---|---|---|
| `TelemetryLine` | one `label:value,label:value` line on any `Print` | 02 |
| `Button` | debounced button to GND, press and release edges | 01 |
| `StatusLamp` | heartbeat and stop patterns on the `A2` lamp | 00, 05 |
| `RateLoop` | fixed-rate tick on `micros()`, no drift | 05 |
| `Estop` | latched stop on an interrupt, cleared by a held reset | 06 |

Numbers are `samples/01_arduino` tasks. Planned: `ServoJoint` (task 10) and `LineProtocol` (`02_raspberry_pi/04`).

## Layout

```
samples/01_arduino/
  libraries/VneLab/
    library.properties
    src/VneLab.h                 includes every module
    src/<module>.h, .cpp         one pair per module
    examples/<module>/<module>.ino
  NN_task/NN_task.ino            the sketches that use it
```

`samples/01_arduino` is laid out as an Arduino sketchbook: sketch folders beside a `libraries/` folder. In the IDE, set **File > Preferences > Sketchbook location** to `samples/01_arduino` and `VneLab` is found with no flag. From the command line:

```bash
arduino-cli compile --fqbn arduino:avr:uno --warnings all --library samples/01_arduino/libraries/VneLab samples/01_arduino/06_estop_lcd
```

CI passes the same flag and compiles every example.

## Status lamp contract

The LED on `A2` from `00_blink`. Every sketch from task 05 on keeps it.

| Pattern | Meaning | From task |
|---|---|---|
| 1 Hz blink | loop alive, armed | 00 (with `delay`), 05 (non-blocking) |
| stuck on or stuck off | loop hung, or no power | 05 |
| 5 Hz blink | STOP latched | 06 |
| N short blinks, then a pause | fault N: 1 brownout, 2 joint limit, 3 host timeout | 08, `02_raspberry_pi/04` |

## Rules

The VertexNova C++ style with the Uno's limits: see [`CODING_GUIDELINES.md`](../../../../CODING_GUIDELINES.md) section 3. In short: `gnu++11`, 2 KB of RAM, no STL and no heap, `F("...")` for constant strings, and a sketch that drives an actuator sets its outputs safe in `setup` and has an estop path.
