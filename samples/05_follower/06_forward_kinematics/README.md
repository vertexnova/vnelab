# 06 Forward kinematics

Measure the real link lengths with a ruler and put them in `link_lengths_m` on the hardware file. Move one joint a known angle and compare the fingertip with `planar_fingertip`.

`joint_state_message` is the body a ROS 2 publisher sends. A second program can print those angles while you move the arm by hand with torque off. The arm driver stays the lab robot adapter.

Done when you can point at a joint angle and at the fingertip, and a second program prints the angles live.

## Run

```bash
uv run python samples/05_follower/06_forward_kinematics/main.py
```
