# VertexNova Lab

VertexNova Lab (`vnelab`) is a task-by-task path from electronics to physical AI, and the robot library that grows out of it. VertexNova Engine stays the graphics project.

The package `vertexnova.lab` is the layer around the robots. LeRobot drives the SO-101 motors, stores the on-hardware dataset, and trains ACT. This package knows which hardware, which task, what was recorded, and whether a run succeeded.

| Module | Job |
|---|---|
| `hardware` | Ports, joint limits, cameras, supply voltage, and a fingerprint of all of it |
| `circuit` | LED rules: current from Ohm's law, short, missing resistor, supply range, overcurrent, dim |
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

Every robot implements `Robot`: `read()` returns an `Observation`, `write(Action)` sends joint targets that the caller has already clamped. The recorder, the evaluator, and the policies only see that interface. A new robot (the smart car, the SO-101, a MuJoCo twin) is a hardware file in `configs/` plus an adapter in `robots/`. A new object is a new file in `configs/tasks/`.

## Where code comes from

Lessons live in `samples/<NN_track>/<NN_task>/`. When a sample's code is needed again, it moves into this package with a test, and the sample imports it. Samples that run without hardware are listed in `SAMPLES` in `tests/test_lab.py` and run in CI against `configs/so101_sim.yaml` and the other sim hardware files.
