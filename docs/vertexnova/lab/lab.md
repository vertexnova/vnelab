# VertexNova Lab

VertexNova Lab (`vnelab`) is the hardware lab for tasks, policies, and evaluation. VertexNova Engine stays the graphics project. The first hardware file is the SO-101.

LeRobot drives the motors, stores the on-hardware dataset, and trains ACT. This library is the layer around that:

| Module | Job |
|---|---|
| `hardware` | Ports, joint limits, cameras, supply voltage |
| `diagnostics` | Names the missing wire, port, or file before a run |
| `robots` | `connect`, `read`, `write`, `close`, plus the SO-101 command lines |
| `tasks` | Sentence, cameras, positions, held-out spots |
| `data` | A manifest pinned to the hardware fingerprint |
| `policies` | The ACT train command, and a goal policy for local eval |
| `eval` | Trials tagged `ok`, `estop`, `camera_moved`, `limit`, or `policy_miss` |
| `safety` | Clamp to measured limits, and estop |
| `sensors` | A red-cube box on the same image the policy sees |

A new object is a new file in `configs/tasks/`. A new arm is a new hardware file and a robot adapter that still returns `Observation` and accepts `Action`.

The numbered examples under `examples/` are the twelve lab tasks. They run on `configs/so101_sim.yaml` until the real ports are filled in.
