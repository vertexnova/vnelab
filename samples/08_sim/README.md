# 08 Simulation

A MuJoCo twin of the SO-101 that implements the same Robot protocol as the real arm, then system identification to close the sim-to-real gap. ROS 2 on the Spark for the industry standard tools.

- Hardware: Mac and DGX Spark. MuJoCo, SO-101 MJCF. ROS 2 on the Spark.
- Back to Engineering nodes: ROS 2 Basics, Topics Services and Actions, Packages and Launch Files (https://www.backtoengineering.com/)

## Tasks

One folder per task, in order. Finish a task's Done when line before the next folder.

| Task | Concept | Physical AI |
|---|---|---|
| [`00_mujoco_basics`](00_mujoco_basics/README.md) MuJoCo basics | MJCF, bodies, joints, actuators, step, viewer | the physics engine behind most robot learning |
| [`01_so101_model`](01_so101_model/README.md) SO-101 model | load the SO-101 MJCF, joint names matched to configs | a digital twin starts with the same names and limits |
| [`02_mujoco_robot`](02_mujoco_robot/README.md) MuJoCo Robot adapter | a sim robot that implements read() and write() | the same script on sim and real |
| [`03_system_id`](03_system_id/README.md) System identification | fit servo gains, friction, and delay from real step logs | make the sim match the robot, not the other way round |
| [`04_sim_vs_real`](04_sim_vs_real/README.md) Sim vs real | same trajectory on both, error logged | measure the sim-to-real gap |
| [`05_ros2_basics`](05_ros2_basics/README.md) ROS 2 basics | nodes, topics, services, tf2 on the Spark | the common language of industrial robots |
| [`06_ros2_control_rviz`](06_ros2_control_rviz/README.md) ros2_control and RViz | SO-101 URDF in RViz, joint states from vnelab | connect vnelab to the ROS ecosystem |
