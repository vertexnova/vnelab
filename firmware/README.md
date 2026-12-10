# Firmware

C++ that runs on a microcontroller and is used by more than one sample. Lessons stay in `samples/` and are never rewritten to match this folder. When a second sample needs a piece of a first sample's code, that piece graduates here, and later sketches include it. Layer 2 and the device side of layer 3 in [docs/architecture.md](../docs/architecture.md).

## Planned modules

One Arduino library, `VneLab`, grown one module at a time.

| Module | Born in | Graduates at |
|---|---|---|
| `StatusLamp` (heartbeat, patterns) | 00, 05 | 06 (done: heartbeat and stop patterns) |
| `Button` (debounce, edges) | 01 | 06 (done) |
| `Telemetry` (`label:value,label:value` lines) | 02 | 03 (done: `TelemetryLine`) |
| `RateLoop` (fixed rate, jitter stats) | 05 | 06 (done) |
| `Estop` (latched, interrupt) | 06 | 07 (done) |
| `ServoJoint` | 07 | 10 (shoulder and elbow) |
| `HBridgeMotor` | 08 (in the sketch for now) | 11 (left and right wheels) |
| `RangeSensor` | 09 (in the sketch for now) | 11 (obstacle stop) |
| `LineProtocol` (commands, replies, timeout) | `02_raspberry_pi/04` | when a second sketch speaks it |

Numbers without a track are `samples/01_arduino` tasks. `LineProtocol` is the device side of [`serial_joint.py`](../src/vertexnova/lab/robots/serial_joint.py): `shoulder 90.00` in, one number back.

## Layout

```
firmware/
  libraries/VneLab/
    library.properties
    src/VneLab.h                 includes every module
    src/status_lamp.h, .cpp      one pair per module
    examples/<module>/<module>.ino
  <board_app>/<board_app>.ino    a sketch a robot runs
```

Today the library holds `telemetry` (`vne::lab::TelemetryLine`), `status_lamp` (`StatusLamp`), `button` (`Button`), `rate_loop` (`RateLoop`) and `estop` (`Estop`), each with a header, a `.cpp` and one example. The rest of the layout fills in as modules graduate.

Sketches find the library with `arduino-cli compile --library firmware/libraries/VneLab ...`. CI passes the same flag.

## Status lamp contract

The LED on `A2` from `samples/01_arduino/00_blink`. Every sketch from task 05 on keeps it.

| Pattern | Meaning | From task |
|---|---|---|
| 1 Hz blink | loop alive, armed | 00 (with `delay`), 05 (non-blocking) |
| stuck on or stuck off | loop hung, or no power | 05 |
| 5 Hz blink | STOP latched | 06 |
| N short blinks, then a pause | fault N: 1 brownout, 2 joint limit, 3 host timeout | 08, `02_raspberry_pi/04` |

## Rules

- The Uno builds with avr-gcc as `gnu++11`: no `if constexpr`, no structured bindings, no nested namespace syntax. Write `namespace vne { namespace lab {`.
- 2 KB of RAM. No STL, no heap. Fixed-size arrays, `constexpr`, and `F("...")` for constant strings.
- Style: [`.clang-format`](../.clang-format), the VertexNova C++ style (4 spaces, 120 columns), snake_case file names, PascalCase classes, camelCase methods, `kConstant`, `member_`. Format with `python3 scripts/formatter.py --cpp`.
- Every sketch compiles in CI for `arduino:avr:uno`.
- A sketch that drives an actuator has an estop path and a command timeout, and sets its outputs safe in `setup`.
