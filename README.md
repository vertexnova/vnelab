# VertexNova Lab

VertexNova Lab (`vnelab`) is the hardware lab for tasks, policies, and evaluation. The first hardware file is the SO-101.

VertexNova Engine remains the graphics project. This library sits beside `vnemath` and `vnescene` and is written in Python, because the arm, the cameras, and LeRobot are Python.

LeRobot stays the motor driver and the trainer. `vnelab` is the layer that knows which hardware, which task, what was recorded, and whether the run succeeded.

## Layout

| Path | Role |
|---|---|
| `src/vertexnova/lab/` | Package |
| `configs/` | Hardware and task files |
| `examples/` | Lab tasks, plus the Arduino arm plan in `examples/arduino/` |
| `docs/vertexnova/lab/` | Architecture |
| `tests/` | Pytest |
| `notes/hardware.md` | Operator note for the real arm |

## Run

```bash
python3 -m pytest
python3 examples/01_bench_circuit/main.py
PYTHONPATH=src python3 -m vertexnova.lab configs/so101_sim.yaml
```

`configs/so101.yaml` is the real arm. Diagnostics fails there until the serial ports and the calibration directory exist. `configs/so101_sim.yaml` is the hardware the examples run against.

## Tasks

1. Bench circuit
2. One joint
3. SO-101 hardware diagnostics
4. Calibration and teleop commands
5. Camera task check
6. Dataset manifest
7. ACT train command
8. Tagged rollout
9. Held-out table position
10. Fingertip kinematics and joint state
11. Cube box on the camera image
12. A second task through the same recorder

## License

Apache-2.0. Copyright 2026 Ajeet Singh Yadav.
