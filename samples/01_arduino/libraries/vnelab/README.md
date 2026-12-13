# vnelab

The Arduino library of the `01_arduino` track: small, heap-free C++ that more than one sketch uses. When a second sketch needs a piece of a first sketch's code, that piece moves here, gets a host test in [`tests/cpp/`](../../../../tests/cpp/), and later sketches include it with `#include <vnelab.h>`.

## Two layers

| Folder | What it holds | Depends on |
|---|---|---|
| [`src/core/`](src/core/) | The rules: debounce, fixed-rate loop, ramp, median and min-mean windows, time of flight | nothing (plain C++11) |
| [`src/arduino/`](src/arduino/) | The board: pin maps (bench and car), buttons, estop, lamp, telemetry, H-bridge, range sensor, supply monitor | `Arduino.h` |

`core/` takes times and readings as arguments, so it builds and tests anywhere, and could run on another microcontroller. `arduino/` reads pins and calls `core/`. This is the split every robot firmware has: logic you can test on a laptop, and a thin layer that touches the hardware.

## Modules

| Module | Layer | What it does | Born in |
|---|---|---|---|
| `Debouncer` | core | a level counts only after it holds for the debounce time | 01 |
| `RateLoop` | core | fixed-rate tick on a `micros()` grid, no drift | 05 |
| `rampToward` | core | move a command toward its target by a limited step | 07, 08 |
| `MinMeanWindow` | core | lowest and mean sample since the last take | 07 |
| `MedianWindow` | core | median of the valid readings among the last 5 | 09 |
| `echoUsToMm` | core | echo time to millimetres at 343 m/s | 09 |
| `mixDiffDrive`, `dutyFromCommand`, `DiffDrive` | core | a twist (v, w) to two wheel commands, over the deadband and ramped, one tick at a time | 10 |
| `ScriptPlayer` | core | a table of (v, w, ms) rows played on a fixed time grid | 10 |
| `AvoidBehavior` | core | drive ahead; when blocked stop, look right and left, turn toward the side with more room | 10 |
| `Pid` | core | proportional, integral and derivative control with an integral clamp, no derivative kick and an output clamp | 10 |
| `linePosition`, `LineFollower` | core | three line sensors to a position, a Pid on it, slowing in curves, stopping when lost | 10 |
| `CarModeMachine` | core | the car's top-level state machine: idle, free, guarded, script (line and avoid next) with arming and a stop that always wins | 10 |
| `Deadman` | core | hold a twist only while it is refreshed: hold-to-drive, and the shape of a host timeout | 10 |
| `ObstacleGuard` | core | limit forward speed by the range ahead, with hysteresis and a creep when there is no echo | 10 |
| `NecDecoder` | core | the NEC remote protocol from falling-edge times, integers only | 10 |
| `LineSensors` | arduino | three digital line sensors read as on-the-line bits, either polarity | 10 |
| `IrReceiver` | arduino | an IR receiver on a pin-change interrupt feeding `NecDecoder`, one code mailbox | 10 |
| `pins` | arduino | the track pin map, and every H-bridge pin low | all |
| `car_pins` | arduino | the smart car's shield pin map, and every motor pin low | 10 |
| `Button` | arduino | a button to GND with the pull-up, through `Debouncer` | 01 |
| `StatusLamp` | arduino | heartbeat and stop patterns on the `A2` lamp | 00, 05 |
| `TelemetryLine` | arduino | one `label:value,label:value` line on any `Print` | 02 |
| `Estop` | arduino | latched stop on an interrupt, cleared by a held reset | 06 |
| `SupplyMonitor` | arduino | `MinMeanWindow` fed from `analogRead()` | 07 |
| `HBridgeMotor` | arduino | one L298N channel: forward, reverse, brake, release, and `drive()` from one signed duty | 08, 10 |
| `RangeSensor` | arduino | HC-SR04 ping, through `MedianWindow` | 09 |

Numbers are `samples/01_arduino` tasks. Each module has one example in [`examples/`](examples/). Planned: `ServoJoint` (task 11) and `LineProtocol` (`02_raspberry_pi/04`).

## Layout

```
samples/01_arduino/
  libraries/vnelab/
    library.properties
    CMakeLists.txt               host build for the tests (the Arduino tools ignore it)
    src/vnelab.h                 includes every module
    src/core/<module>.h, .cpp
    src/arduino/<module>.h, .cpp
    examples/<module>/<module>.ino
  NN_task/NN_task.ino            the sketches that use it
```

The Arduino tools compile everything under `src/` and put `src/` on the include path, so a module includes another as `"core/debouncer.h"`.

`samples/01_arduino` is an Arduino sketchbook: sketch folders beside a `libraries/` folder. In the IDE, set **File > Preferences > Sketchbook location** to `samples/01_arduino` and `vnelab` is found with no flag. From the command line:

```bash
arduino-cli compile --fqbn arduino:avr:uno --warnings all --library samples/01_arduino/libraries/vnelab samples/01_arduino/06_estop_lcd
```

CI passes the same flag and compiles every example.

## Tests

```bash
cmake -S tests/cpp -B build/cpp && cmake --build build/cpp && ctest --test-dir build/cpp --output-on-failure
```

GoogleTest on the host. `core/` builds with no Arduino at all. `arduino/` builds against a small fake core in [`tests/cpp/fake/`](../../../../tests/cpp/fake/), where the test sets pins and moves the clock.

## Status lamp contract

The LED on `A2` from `00_blink`. Every sketch from task 05 on keeps it.

| Pattern | Meaning | From task |
|---|---|---|
| 1 Hz blink | loop alive, armed | 00 (with `delay`), 05 (non-blocking) |
| stuck on or stuck off | loop hung, or no power | 05 |
| 5 Hz blink | STOP latched | 06 |
| N short blinks, then a pause | fault N: 1 brownout, 2 joint limit, 3 host timeout | 08, `02_raspberry_pi/04` |

## Rules

The VertexNova C++ style with the Uno's limits: see [`CODING_GUIDELINES.md`](../../../../CODING_GUIDELINES.md) section 3. In short: `gnu++11`, 2 KB of RAM, no STL and no heap, `F("...")` for constant strings, nothing in `core/` includes `Arduino.h`, and a sketch that drives an actuator sets its outputs safe in `setup` and has an estop path.
