# Architecture

How every piece of vnelab fits together, from the first LED in `samples/01_arduino/00_blink` to the capstone robot. The tasks in [ROADMAP.md](../ROADMAP.md) build these layers one at a time. The `vertexnova.lab` package itself is described in [vertexnova/lab/lab.md](vertexnova/lab/lab.md).

## Layers

Every robot in vnelab, from the smart car to the capstone, has the same seven layers.

```
 7  Twin + viz      MuJoCo twin (same Robot API), Rerun now, VertexNova viewer later
 6  Policies        scripted -> PID -> behavior cloning / ACT -> RL -> VLA
 5  Lab services    diagnostics, safety clamp, recorder, eval tags     src/vertexnova/lab/
 4  Robot API       read() -> Observation, write(Action)               src/vertexnova/lab/robots/
 3  Transport       serial line protocol, servo bus, USB cameras       vnelab + robots/serial_joint.py
 2  Firmware        fixed-rate loop, drivers, PID, estop, watchdog     samples/01_arduino/libraries/vnelab
 1  Electrical      power, signals, actuators, sensors                 hardware/ (BOM, wiring, CAD)
```

A layer talks only to its neighbours. A policy never touches a pin, and a sketch never knows about a dataset. That is what lets a policy trained on one robot run on its sim twin, and lets new hardware arrive without touching the recorder or the evaluator.

| Layer | Where it lives | First built in |
|---|---|---|
| 1 Electrical | `hardware/` | `01_arduino/00_blink` |
| 2 Firmware | `samples/01_arduino/` -> `samples/01_arduino/libraries/vnelab/` | `01_arduino/00_blink` |
| 3 Transport | `vnelab`, `src/vertexnova/lab/robots/serial_joint.py` | `02_raspberry_pi/04_pi_drives_car` |
| 4 Robot API | `src/vertexnova/lab/robots/` | `02_raspberry_pi/04_pi_drives_car` |
| 5 Lab services | `src/vertexnova/lab/` | `01_arduino/00_blink` (bench diagnostics) |
| 6 Policies | `src/vertexnova/lab/policies/`, training on the Spark | `01_arduino/10_smart_car` (scripted line follower), `02_raspberry_pi/08_behavior_cloning` (learned) |
| 7 Twin + viz | `robots/`, `src/vertexnova/lab/robots/` | `02_raspberry_pi/05_rerun_telemetry`, `07_sim/02_mujoco_robot` |

## Two loops, two machines

```
 host (Mac / Pi / Spark), 10-50 Hz          MCU (Uno), 100-1000 Hz
 camera -> policy -> Action  --- serial --> command -> PID -> PWM -> motor
 Observation <- read()       <-- serial --- sensors -> filter -> reply
 training: offline on the Spark
```

The fast inner loop keeps the hardware stable and safe, and runs on the microcontroller, where timing is exact. The slow outer loop decides what to do, and runs on Linux, where the camera, the model, and Python are. Linux is not real time; task `02_raspberry_pi/01_gpio_jitter` measures how much. Training never runs in either loop. It runs offline on the DGX Spark and produces a policy file.

## Topology by stage

| Stage | Compute | Link | Body |
|---|---|---|---|
| `01_arduino` | Mac or Spark | USB serial | Uno + breadboard, then the assembled car (shield, L298N + 4 motors, ultrasonic, line sensors) |
| `02_raspberry_pi` | Pi on the car, Mac over Wi-Fi, Spark trains | USB serial, Wi-Fi | car + camera |
| `04` to `06`, SO-101 | Mac or Pi runs, Spark trains | USB to the servo bus board, USB cameras | 6 smart servos |
| `07` to `09` | Spark | - | MuJoCo / Isaac Lab twin + the real arm |
| `10_capstone` | Pi or Jetson-class + MCU | serial + servo bus | car base + SO-101 |

Power: on the breadboard the Uno's logic runs on USB 5 V; on the car it runs from the pack through Vin when USB is out. Actuators leave USB as they appear. In `01_arduino/07_servo` the servo runs from its own 5 V supply with the grounds tied to the Uno. From `01_arduino/08_dc_motor_hbridge` on, the motors run on the pack or the bench supply, and the grounds are tied. Before task 07 everything runs on USB 5 V.

## Firmware: one library, grown module by module

Samples stay as lessons and are never rewritten to match the library. When a second sample needs a piece of a first sample's code, that piece graduates into [`samples/01_arduino/libraries/vnelab/`](../samples/01_arduino/libraries/vnelab/README.md), and later sketches include it.

| Module | Born in | Graduates at |
|---|---|---|
| `StatusLamp` (heartbeat, patterns) | 00, 05 | 06 |
| `Button` (debounce, edges) | 01 | 06 |
| `Telemetry` (`label:value,label:value` lines) | 02 | 03 |
| `RateLoop` (fixed rate, jitter stats) | 05 | 06 |
| `Estop` (latched, interrupt) | 06 | 08 |
| `HBridgeMotor`, `RangeSensor` | 08, 09 | 10 |
| `DiffDrive`, `ScriptPlayer`, `Deadman`, `ObstacleGuard`, `CarModeMachine`, `AvoidBehavior`, `Pid`, `LineFollower`, `NecDecoder` (core); `IrReceiver`, `LineSensors` (arduino) | 10 | the Pi's command source in `02_raspberry_pi/04` |
| `LineProtocol` (commands, replies, timeout) | `02_raspberry_pi/04` | when a second sketch speaks it |

Numbers without a track are `01_arduino` tasks.

Constraints, for a C++20 engineer:

- The Uno builds with avr-gcc as `gnu++11`. No `if constexpr`, no structured bindings, no nested namespace syntax: write `namespace vne { namespace lab {`.
- 2 KB of RAM and 32 KB of flash. No STL, no heap. Use fixed-size arrays, `constexpr`, and `F("...")` for constant strings.
- Style follows the vne repos: snake_case file names, PascalCase classes, camelCase methods, `kConstant`, `member_`. Format with [`.clang-format`](../.clang-format).

## The car's control pipeline

`01_arduino/10_smart_car` is the first robot with more than one source of motion, so it fixes the shape every later robot follows. One 20 ms tick runs a pipeline in a fixed order, and the only value that crosses from deciding to acting is a twist, `(v, w)`, each from -1 to 1.

```
 sense               command + mode          decide (the active mode)       guard            shape + act
 IR remote ------\   key -> CarCommand       free / guarded: Deadman --\    ObstacleGuard    DiffDrive: mix ->
 serial keys ----/   CarModeMachine   ---->  line:   LineFollower     ---->  forward only --> deadband -> ramp
 range, line bits    (arming, stop wins)     avoid:  AvoidBehavior     --/    (not in free)    -> HBridgeMotor x 2
                                             script: ScriptPlayer
```

- **One boundary.** Every mode produces a `Twist` and never sees a duty or a pin; `DiffDrive` never knows the mode. The twist is the action space of every later policy, so a script, a line follower, a human and a learned policy are interchangeable above it. The Pi's host command (`02_raspberry_pi/04`) is one more source, held by the same `Deadman` rule as a timeout.
- **Safety sits below the modes, in a fixed order.** The guard (every mode except free, where a person watches the car), then the mixer, which treats a value that is not a number as 0, then a release on every stop and every mode change. A stop always wins and is not undone by a key still held. The battery switch is the hard stop.
- **A hierarchical state machine.** `CarModeMachine` is the top level, the only place a mode starts or stops. Each mode runs a small machine of its own beside it (`AvoidBehavior`'s settle, cruise, halt, look, decide, back up and turn; `ScriptPlayer`'s rows; `LineFollower`'s on line and searching). The pattern is an `enum class` with explicit numbers, one function for events from keys and one for events from time, and one function of entry actions that every transition runs, so no transition can skip the release. A `switch` on an enum, not a class per state, costs no RAM on the Uno and keeps every transition in one place to test.
- **Where code lives.** Rules with state or arithmetic are in `core/`, plain C++11, tested on the host, with the key and remote tables kept in the sketch as data. `arduino/` only touches pins, interrupts and Serial. The sketch composes them and owns the interrupt vector.

## Status lamp

The LED on `A2` from `00_blink` stays on the bench for the whole Arduino track and becomes the robot's status lamp. One look tells you the state of the firmware.

| Pattern | Meaning | From task |
|---|---|---|
| 1 Hz blink | loop alive, armed | 00 (with `delay`), 05 (non-blocking) |
| stuck on or stuck off | loop hung, or no power | 05 |
| 5 Hz blink | STOP latched | 06 |
| N short blinks, then a pause | fault N: 1 brownout, 2 joint limit, 3 host timeout | 08, `02_raspberry_pi/04` |

A lamp that stays on or off is the useful signal: the heartbeat only blinks while the loop runs, so a hung loop shows up at once. Real robots carry the same heartbeat LED.

## Invariants

These hold at every stage, on every robot.

- **Safety at every layer.** A resistor in the circuit, an estop in the firmware, a clamp in the lab services, a timeout on the transport. No single layer is trusted to catch everything.
- **Measure, then trust.** Measured values go into `configs/*.yaml`. Diagnostics check those recorded values for consistency (limits, ids, a supply that is not low against nominal) and that the named ports and folders exist. They do not re-measure the hardware: if the bench changes and the file does not, they cannot tell.
- **One `Robot` contract.** The car, the SO-101, and the sim twin all implement `read() -> Observation` and `write(Action)`.
- **Lessons in `samples/`, reused code in `vnelab` and `src/`.** Each reused piece has a check in CI: a pytest for Python, a compile and a GoogleTest for C++.

## Where the first circuit fits

`samples/01_arduino/00_blink` touches three layers on day one:

- **Layer 1, electrical.** The `A2` LED is the robot's first output channel and becomes the status lamp above. The resistor is the first safety part: with 1 kohm, about (5 - 2) / 1000 = 3 mA flows, far below the 20 mA a pin should source. The current depends on the supply and the LED drop, so the smallest safe resistor is not a fixed value (about 150 ohm for a red LED on 5 V).
- **Layer 2, firmware.** The sketch shape (pins as named constants from the pin map, safe outputs in `setup`, work in `loop`) is the shape of every later sketch. Task 05 replaces `delay` with a fixed-rate loop, and the 1 Hz blink becomes the heartbeat.
- **Layer 5, lab services.** `vnelab-diagnose` says what is wrong with a hardware file, a logged run, or a board that is running now: `vnelab-diagnose configs/bench.yaml` checks the bench file, `vnelab-diagnose data/run.csv` a run, `vnelab-diagnose <port>` listens to the board for 3 s. The rail voltage you measure goes into `supply_measured_v`. The same supply check (`BROWNOUT_RATIO` in `src/vertexnova/lab/diagnostics.py`) compares that stored value with 85 percent of `supply_nominal_v`. It checks a number you recorded; it does not monitor the supply live. A reading taken under load (the SO-101 later) is only as good as when you took it.
