# 05 SO-101 follower

Print, build, and program the SO-101 follower arm directly: servo bus, calibration, trajectories, kinematics, and a scripted pick. The DIY-arm lessons (homing, IK reach, pick phases) live here now.

- Hardware: 3D printer, SO-101 follower kit (STS3215 servos, bus board, 12 V supply), camera. Host: Mac or Spark.
- Back to Engineering nodes: 3D Printing, CAD, Robot Kinematics, Build a Robot Arm, SO-101 Arm (https://www.backtoengineering.com/)

## Tasks

One folder per task, in order. Finish a task's Done when line before the next folder.

| Task | Concept | Physical AI |
|---|---|---|
| [`00_print_parts`](00_print_parts/README.md) Print parts | print settings, supports, tolerances, BOM check | hardware you can rebuild |
| [`01_servo_bus`](01_servo_bus/README.md) Servo bus | one STS3215 on the bus: ID, baud, position, load, temperature | smart servos report their state; that is proprioception |
| [`02_assemble`](02_assemble/README.md) Assemble the follower | assembly order, cable routing, horn alignment | a mechanically sound arm makes every later number meaningful |
| [`03_diagnostics`](03_diagnostics/README.md) Diagnostics | supply under load, ports, IDs, the hardware file | name the fault before a run, not after |
| [`04_calibrate`](04_calibrate/README.md) Calibrate | zero offsets, ranges, calibration backup | a policy is only as good as the joint readings it sees |
| [`05_joint_trajectories`](05_joint_trajectories/README.md) Joint trajectories | trapezoid and min-jerk profiles, tracking error | how an action target becomes smooth motion |
| [`06_forward_kinematics`](06_forward_kinematics/README.md) Forward kinematics | 6-DOF FK from measured links, joint-state message | joint space to task space |
| [`07_inverse_kinematics`](07_inverse_kinematics/README.md) Inverse kinematics | Jacobian, damped least squares, limits, singularities | the scripted baseline and a check on learned policies |
| [`08_scripted_pick`](08_scripted_pick/README.md) Scripted pick | camera + IK + phase machine with failure codes | the baseline a learned policy must beat; failure codes become eval tags |
