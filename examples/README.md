# Examples

Each directory is one lab task. `main.py` is the code that stays. `README.md` is the bench check.

| Example | Task |
|---|---|
| `01_bench_circuit` | LED, resistor, short, bench supply |
| `02_joint_servo` | One joint command and a move to 90 degrees |
| `03_so101_hardware` | Diagnostics on the real hardware and the simulator |
| `04_calibrate_teleop` | Calibration files and LeRobot calibrate commands |
| `05_camera_task` | Pick task cameras match the hardware |
| `06_record_dataset` | Manifest of training episodes |
| `07_train_act` | Pinned ACT train command |
| `08_eval_rollout` | Ten tagged trials |
| `09_held_out_positions` | Position D stays out of training |
| `10_kinematics_ros` | Fingertip position and a joint-state message |
| `11_cube_detector` | Red-cube box on one image |
| `12_second_task` | A new task file through the same recorder |

Run one from the repo root:

```bash
python3 examples/01_bench_circuit/main.py
```
