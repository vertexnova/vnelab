# VertexNova Lab

VertexNova Lab (`vnelab`) is a task-by-task path from electronics to physical AI, and the robot library that grows out of it. VertexNova Engine stays the graphics project.

The package `vertexnova.lab` is the layer around the robots. LeRobot drives the SO-101 motors, stores the on-hardware dataset, and trains ACT. This package knows which hardware, which task, what was recorded, and whether a run succeeded.

| Module | Job |
|---|---|
| `hardware` | Ports, joint limits, cameras, supply voltage, and a fingerprint of all of it |
| `telemetry` | Telemetry lines (`label:value,label:value`): parse a line, rate from timestamps, per-channel stats, read a logged CSV |
| `safety.latch` | The latched stop rule of `06_estop_lcd`: a trip latches, releasing does not clear it, and the estop closed plus reset held for the full time does. `LatchTracker` replays a board's log against it |
| `serial_log` | The host logger behind `vnelab-log`: `log` takes a port name, opens it with pyserial itself, and writes a CSV. Tests replace the `serial` module with a fake. The reading loop, `telemetry.collect`, takes a read function instead |
| `plot` | `vnelab-plot`: checks a logged run (lines, rate, per-channel minimum, maximum, mean) and draws it with `plot_channels`, one stacked panel per channel. matplotlib is loaded only to draw |
| `diagnostics` | Names the missing wire, port, or file before a run |
| `robots` | The `Robot` protocol (`connect`, `read`, `write`, `close`), the simulator stub, the serial joint, and the SO-101 command lines |
| `observation` | `Observation` (images, joints) and `Action` (joint targets), shared by every robot |
| `tasks` | Sentence, cameras, positions, held-out spots |
| `data` | A dataset manifest pinned to the hardware fingerprint |
| `policies` | The ACT train command, and a goal policy for local eval |
| `eval` | Trials tagged `ok`, `estop`, `camera_moved`, `limit`, or `policy_miss` |
| `safety` | Clamp to measured limits, and estop |
| `sensors` | A red-cube box on the same image the policy sees |
| `kinematics` | Planar fingertip position and a ROS 2-shaped joint-state message |

## One contract for every robot

Every robot implements `Robot` ([`robots/base.py`](../../../src/vertexnova/lab/robots/base.py)): `connect()`, `read()` returns an `Observation`, `write(Action)` sends joint targets that the caller has already clamped, and `close()`. `record_dataset` and `evaluate` also use `reset()`, `hardware`, and `estop` on the robot (`SimRobot` has them), so an adapter needs those too; `base.py` does not declare them yet. A new robot (the smart car, the SO-101, a MuJoCo twin) is a hardware file in `configs/` plus an adapter in `robots/`. A new object is a new file in `configs/tasks/`.

## Where code comes from

Lessons live in `samples/<NN_track>/<NN_task>/`. When a sample's code is needed again, it moves into this package with a test, and the sample imports it. Board-side rules go to the C++ library instead: the 01_arduino rules (debounce, fixed-rate loop, estop latch, ramp, supply window, H-bridge, range filter) live in `samples/01_arduino/libraries/vnelab`, tested in `tests/cpp/`, with no Python copy. Samples that run without hardware are listed in `SAMPLES` in `tests/test_lab.py`, and the test suite runs each one in CI. A listed sample loads the configuration it names (`configs/bench.yaml`, `configs/so101_sim.yaml`) or none.
