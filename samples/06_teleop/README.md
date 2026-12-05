# 06 Teleop

Build the leader arm and drive the follower with it. Good demonstrations are the raw material of imitation learning.

- Hardware: SO-101 leader kit, follower from 05, two cameras (top and wrist), clamps.
- Back to Engineering nodes: SO-101 Arm (https://www.backtoengineering.com/)

## Tasks

One folder per task, in order. Finish a task's Done when line before the next folder.

| Task | Concept | Physical AI |
|---|---|---|
| [`00_leader_build`](00_leader_build/README.md) Build the leader | print and assemble the leader arm | the input device for demonstrations |
| [`01_calibrate_leader`](01_calibrate_leader/README.md) Calibrate the leader | leader ranges matched to the follower | leader and follower must agree on every angle |
| [`02_teleop`](02_teleop/README.md) Teleop | leader to follower, measured latency | a human policy driving the robot |
| [`03_cameras`](03_cameras/README.md) Cameras | top and wrist cameras, fixed mounts, task file | the policy sees only what the cameras see |
| [`04_demo_practice`](04_demo_practice/README.md) Demo practice | consistent, smooth demos, practiced without recording | data quality caps policy quality |
