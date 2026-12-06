# Roadmap

From a blinking LED to a robot that learns. One task at a time, in order. Each task is a folder under `samples/`.

Current task: [`samples/01_arduino/03_analog_pot`](samples/01_arduino/03_analog_pot/README.md)

## How we work

- You do the hardware setup and write the code. Notes are optional: add a `notes.md` to any task folder if you want one.
- Claude writes the task README before you start, answers questions during it, reviews the code after, then ticks the box here and moves "Current task" to the next folder.
- A task is done when you have run it, seen the expected output, and understood the Key Concepts. Then the next folder.
- Code that works and gets reused moves from `samples/` into `src/vertexnova/lab/` (Python) or `firmware/` (C++), with a test.

## Choices

The long-term picture (layers, loops, firmware growth, invariants) is in [docs/architecture.md](docs/architecture.md).

- Python first: LeRobot, MuJoCo, Isaac Lab, and every VLA are Python. C++ for firmware, and later a VertexNova digital-twin viewer.
- Simulation: MuJoCo first, on the Mac and the Spark. Isaac Sim 6.2 / Isaac Lab 3 on the DGX Spark from `09_rl`. mjlab (Isaac Lab API on MuJoCo Warp) sits between them.
- Every robot implements `Robot` (`read() -> Observation`, `write(Action)`), so the recorder, eval, and policies run on the car, the SO-101, and whatever comes next.
- CAD: Onshape. `onshape-to-robot` turns an assembly into URDF/MJCF.
- Map: the Back to Engineering tech tree, https://www.backtoengineering.com/. Each track lists its nodes.

## 01 Arduino

- [ ] [`01_arduino/00_blink`](samples/01_arduino/00_blink/README.md) Blink and the toolchain: compile, upload, Ohm's law, LED current on the meter
- [x] [`01_arduino/01_button`](samples/01_arduino/01_button/README.md) Button: digital input, pull-up, debounce, edge detection
- [x] [`01_arduino/02_serial_plot`](samples/01_arduino/02_serial_plot/README.md) Serial print and plotter: telemetry, baud rate, Serial Plotter
- [ ] [`01_arduino/03_analog_pot`](samples/01_arduino/03_analog_pot/README.md) Analog pot: ADC, voltage divider, quantization, counts to degrees
- [ ] [`01_arduino/04_pwm`](samples/01_arduino/04_pwm/README.md) PWM: duty cycle, frequency, average volts on the meter
- [ ] [`01_arduino/05_fixed_rate_loop`](samples/01_arduino/05_fixed_rate_loop/README.md) Fixed-rate loop: millis() scheduling without delay(), loop jitter
- [ ] [`01_arduino/06_estop_lcd`](samples/01_arduino/06_estop_lcd/README.md) Estop and LCD: interrupt, latch, I2C bus, LCD
- [ ] [`01_arduino/07_servo`](samples/01_arduino/07_servo/README.md) Servo: hobby servo pulses, position loop inside the servo, supply dip
- [ ] [`01_arduino/08_dc_motor_hbridge`](samples/01_arduino/08_dc_motor_hbridge/README.md) DC motor and H-bridge: direction, speed, brake vs coast, stall current, flyback, shared ground
- [ ] [`01_arduino/09_ultrasonic`](samples/01_arduino/09_ultrasonic/README.md) Ultrasonic range: time of flight, speed of sound, median filter
- [ ] [`01_arduino/10_imu`](samples/01_arduino/10_imu/README.md) IMU: I2C sensor, accelerometer and gyro, complementary filter for tilt
- [ ] [`01_arduino/11_encoder`](samples/01_arduino/11_encoder/README.md) Encoder: interrupts, counts per revolution, RPM
- [ ] [`01_arduino/12_closed_loop_joint`](samples/01_arduino/12_closed_loop_joint/README.md) Closed-loop joint: P then PID on a motor + pot, step response plotted in Python, printed coupler
- [ ] [`01_arduino/13_serial_protocol`](samples/01_arduino/13_serial_protocol/README.md) Serial protocol: host command line, reply, timeout, checksum

## 02 Smart car

- [ ] [`02_smart_car/00_assemble_power`](samples/02_smart_car/00_assemble_power/README.md) Assemble and power budget: chassis, battery, current per motor, wheels up before the floor
- [ ] [`02_smart_car/01_differential_drive`](samples/02_smart_car/01_differential_drive/README.md) Differential drive: (v, w) to wheel speeds, trim the motor mismatch
- [ ] [`02_smart_car/02_serial_drive_watchdog`](samples/02_smart_car/02_serial_drive_watchdog/README.md) Serial drive and watchdog: host drive commands, 300 ms timeout stop
- [ ] [`02_smart_car/03_obstacle_scan`](samples/02_smart_car/03_obstacle_scan/README.md) Obstacle stop and range scan: servo-swept ultrasonic, state machine
- [ ] [`02_smart_car/04_line_bang_bang`](samples/02_smart_car/04_line_bang_bang/README.md) Line follow, bang-bang: IR line sensors, on/off control
- [ ] [`02_smart_car/05_line_pid`](samples/02_smart_car/05_line_pid/README.md) Line follow, PID: error from the sensor row, PID tuning, logs compared with 04
- [ ] [`02_smart_car/06_odometry`](samples/02_smart_car/06_odometry/README.md) Odometry: dead reckoning from encoders, measured drift
- [ ] [`02_smart_car/07_heading_hold`](samples/02_smart_car/07_heading_hold/README.md) Heading hold: gyro heading PID, fused with odometry

## 03 Raspberry Pi

- [ ] [`03_raspberry_pi/00_os_ssh_uv`](samples/03_raspberry_pi/00_os_ssh_uv/README.md) Pi setup: OS image, SSH from the Mac, uv, clone vnelab, run the tests
- [ ] [`03_raspberry_pi/01_gpio_jitter`](samples/03_raspberry_pi/01_gpio_jitter/README.md) GPIO and jitter: gpiozero, timing jitter measured against the Uno
- [ ] [`03_raspberry_pi/02_i2c_imu`](samples/03_raspberry_pi/02_i2c_imu/README.md) I2C IMU on the Pi: smbus2, a sensor driver in Python
- [ ] [`03_raspberry_pi/03_camera_capture`](samples/03_raspberry_pi/03_camera_capture/README.md) Camera capture: Picamera2, resolution, fps, exposure, end-to-end latency
- [ ] [`03_raspberry_pi/04_pi_drives_car`](samples/03_raspberry_pi/04_pi_drives_car/README.md) Pi drives the car: Pi to Uno serial; the car implements the vnelab Robot protocol
- [ ] [`03_raspberry_pi/05_rerun_telemetry`](samples/03_raspberry_pi/05_rerun_telemetry/README.md) Telemetry in Rerun: stream camera and sensors to the Mac
- [ ] [`03_raspberry_pi/06_teleop_car`](samples/03_raspberry_pi/06_teleop_car/README.md) Teleop the car: keyboard or gamepad on the Mac, live video
- [ ] [`03_raspberry_pi/07_record_episodes`](samples/03_raspberry_pi/07_record_episodes/README.md) Record episodes: timestamped (image, command) pairs, episode boundaries, sync
- [ ] [`03_raspberry_pi/08_behavior_cloning`](samples/03_raspberry_pi/08_behavior_cloning/README.md) Behavior cloning: small CNN from image to steering, trained on Mac or Spark, run on the Pi, laps scored

## 04 Perception

- [ ] [`04_perception/00_pinhole_projection`](samples/04_perception/00_pinhole_projection/README.md) Pinhole projection: intrinsics by hand vs cv2.projectPoints
- [ ] [`04_perception/01_intrinsics_calibration`](samples/04_perception/01_intrinsics_calibration/README.md) Calibrate intrinsics: checkerboard, reprojection error, undistort
- [ ] [`04_perception/02_color_segmentation`](samples/04_perception/02_color_segmentation/README.md) Color segmentation: HSV threshold, contours, a box on the red cube
- [ ] [`04_perception/03_aruco_pose`](samples/04_perception/03_aruco_pose/README.md) ArUco pose: solvePnP, 6-DOF marker pose, axes drawn on the image
- [ ] [`04_perception/04_pixel_to_robot`](samples/04_perception/04_pixel_to_robot/README.md) Pixel to robot frame: homography to the table plane, extrinsics, frames
- [ ] [`04_perception/05_depth`](samples/04_perception/05_depth/README.md) Depth: ToF or stereo depth, point cloud in Rerun
- [ ] [`04_perception/06_learned_detector`](samples/04_perception/06_learned_detector/README.md) Learned detector: pretrained detector, latency vs accuracy on Pi and Mac

## 05 SO-101 follower

- [ ] [`05_follower/00_print_parts`](samples/05_follower/00_print_parts/README.md) Print parts: print settings, supports, tolerances, BOM check
- [ ] [`05_follower/01_servo_bus`](samples/05_follower/01_servo_bus/README.md) Servo bus: one STS3215 on the bus: ID, baud, position, load, temperature
- [ ] [`05_follower/02_assemble`](samples/05_follower/02_assemble/README.md) Assemble the follower: assembly order, cable routing, horn alignment
- [ ] [`05_follower/03_diagnostics`](samples/05_follower/03_diagnostics/README.md) Diagnostics: supply under load, ports, IDs, the hardware file
- [ ] [`05_follower/04_calibrate`](samples/05_follower/04_calibrate/README.md) Calibrate: zero offsets, ranges, calibration backup
- [ ] [`05_follower/05_joint_trajectories`](samples/05_follower/05_joint_trajectories/README.md) Joint trajectories: trapezoid and min-jerk profiles, tracking error
- [ ] [`05_follower/06_forward_kinematics`](samples/05_follower/06_forward_kinematics/README.md) Forward kinematics: 6-DOF FK from measured links, joint-state message
- [ ] [`05_follower/07_inverse_kinematics`](samples/05_follower/07_inverse_kinematics/README.md) Inverse kinematics: Jacobian, damped least squares, limits, singularities
- [ ] [`05_follower/08_scripted_pick`](samples/05_follower/08_scripted_pick/README.md) Scripted pick: camera + IK + phase machine with failure codes

## 06 Teleop

- [ ] [`06_teleop/00_leader_build`](samples/06_teleop/00_leader_build/README.md) Build the leader: print and assemble the leader arm
- [ ] [`06_teleop/01_calibrate_leader`](samples/06_teleop/01_calibrate_leader/README.md) Calibrate the leader: leader ranges matched to the follower
- [ ] [`06_teleop/02_teleop`](samples/06_teleop/02_teleop/README.md) Teleop: leader to follower, measured latency
- [ ] [`06_teleop/03_cameras`](samples/06_teleop/03_cameras/README.md) Cameras: top and wrist cameras, fixed mounts, task file
- [ ] [`06_teleop/04_demo_practice`](samples/06_teleop/04_demo_practice/README.md) Demo practice: consistent, smooth demos, practiced without recording

## 07 Imitation learning

- [ ] [`07_imitation/00_record_dataset`](samples/07_imitation/00_record_dataset/README.md) Record dataset: LeRobot record, manifest pinned to the hardware
- [ ] [`07_imitation/01_inspect_dataset`](samples/07_imitation/01_inspect_dataset/README.md) Inspect dataset: replay, joint plots, find and drop bad episodes
- [ ] [`07_imitation/02_train_act`](samples/07_imitation/02_train_act/README.md) Train ACT: ACT on the Spark, inputs and outputs named
- [ ] [`07_imitation/03_eval_rollouts`](samples/07_imitation/03_eval_rollouts/README.md) Eval rollouts: tagged trials: ok, estop, camera_moved, limit, policy_miss
- [ ] [`07_imitation/04_held_out`](samples/07_imitation/04_held_out/README.md) Held-out positions: positions kept out of training, scored after
- [ ] [`07_imitation/05_diffusion_vs_act`](samples/07_imitation/05_diffusion_vs_act/README.md) Diffusion Policy vs ACT: same data, two policies, success and smoothness compared
- [ ] [`07_imitation/06_second_task`](samples/07_imitation/06_second_task/README.md) Second task: a new task file through the same recorder and eval

## 08 Simulation

- [ ] [`08_sim/00_mujoco_basics`](samples/08_sim/00_mujoco_basics/README.md) MuJoCo basics: MJCF, bodies, joints, actuators, step, viewer
- [ ] [`08_sim/01_so101_model`](samples/08_sim/01_so101_model/README.md) SO-101 model: load the SO-101 MJCF, joint names matched to configs
- [ ] [`08_sim/02_mujoco_robot`](samples/08_sim/02_mujoco_robot/README.md) MuJoCo Robot adapter: a sim robot that implements read() and write()
- [ ] [`08_sim/03_system_id`](samples/08_sim/03_system_id/README.md) System identification: fit servo gains, friction, and delay from real step logs
- [ ] [`08_sim/04_sim_vs_real`](samples/08_sim/04_sim_vs_real/README.md) Sim vs real: same trajectory on both, error logged
- [ ] [`08_sim/05_ros2_basics`](samples/08_sim/05_ros2_basics/README.md) ROS 2 basics: nodes, topics, services, tf2 on the Spark
- [ ] [`08_sim/06_ros2_control_rviz`](samples/08_sim/06_ros2_control_rviz/README.md) ros2_control and RViz: SO-101 URDF in RViz, joint states from vnelab

## 09 Reinforcement learning

- [ ] [`09_rl/00_rl_basics`](samples/09_rl/00_rl_basics/README.md) RL basics: Gymnasium, CartPole, random agent, returns
- [ ] [`09_rl/01_ppo_from_scratch`](samples/09_rl/01_ppo_from_scratch/README.md) PPO from scratch: one-file PPO on CartPole and Pendulum
- [ ] [`09_rl/02_reach_env`](samples/09_rl/02_reach_env/README.md) Reach environment: SO-101 reach task in MuJoCo, reward and termination design
- [ ] [`09_rl/03_train_reach`](samples/09_rl/03_train_reach/README.md) Train reach: PPO on the reach env, learning curves
- [ ] [`09_rl/04_isaac_lab_setup`](samples/09_rl/04_isaac_lab_setup/README.md) Isaac Lab setup: Isaac Sim 6.2 and Isaac Lab 3 on the Spark
- [ ] [`09_rl/05_parallel_training`](samples/09_rl/05_parallel_training/README.md) Parallel training: Isaac Lab or mjlab, many envs, rsl_rl or skrl
- [ ] [`09_rl/06_domain_randomization`](samples/09_rl/06_domain_randomization/README.md) Domain randomization: randomized mass, friction, delay, lighting
- [ ] [`09_rl/07_sim_to_real`](samples/09_rl/07_sim_to_real/README.md) Sim to real: deploy the sim policy on the real arm, eval tags

## 10 Vision-language-action models

- [ ] [`10_vla/00_vla_concepts`](samples/10_vla/00_vla_concepts/README.md) VLA concepts: read RT-2, OpenVLA, pi0, GR00T; run one pretrained model
- [ ] [`10_vla/01_language_dataset`](samples/10_vla/01_language_dataset/README.md) Language dataset: episodes recorded with task sentences
- [ ] [`10_vla/02_finetune_smolvla`](samples/10_vla/02_finetune_smolvla/README.md) Fine-tune SmolVLA: LeRobot SmolVLA on your dataset
- [ ] [`10_vla/03_finetune_large_vla`](samples/10_vla/03_finetune_large_vla/README.md) Fine-tune a larger VLA: pi0 or GR00T on the Spark
- [ ] [`10_vla/04_eval_by_sentence`](samples/10_vla/04_eval_by_sentence/README.md) Eval by sentence: two tasks chosen by sentence, tagged trials

## 11 Capstone

- [ ] [`11_capstone/00_choose_the_robot`](samples/11_capstone/00_choose_the_robot/README.md) Choose the robot: the problem, users, success measure
- [ ] [`11_capstone/01_design`](samples/11_capstone/01_design/README.md) Design: CAD, BOM, system diagram, safety
- [ ] [`11_capstone/02_build`](samples/11_capstone/02_build/README.md) Build: print, wire, bring up
- [ ] [`11_capstone/03_integrate`](samples/11_capstone/03_integrate/README.md) Integrate: Robot adapter, recorder, policy, eval
- [ ] [`11_capstone/04_twin_viewer`](samples/11_capstone/04_twin_viewer/README.md) VertexNova twin viewer: C++ viewer of live robot state with vnescene/vneusd
- [ ] [`11_capstone/05_demo_writeup`](samples/11_capstone/05_demo_writeup/README.md) Demo and write-up: video, numbers, what failed

## Parts

On the bench: Uno, breadboard, smart car kit, Raspberry Pi with camera, SO-101 kit, multimeter, soldering iron, 3D printer, bench supply.

Inventory the kit in [`hardware/bom.md`](hardware/bom.md) at `01_arduino/00`. Buy only what a task needs and the kit lacks. Likely: MPU6050 IMU (`01_arduino/10`), wheel encoders or encoder motors (`01_arduino/11`), VL53L0X ToF (`04_perception/05`), INA219 current sensor. Print a checkerboard and ArUco markers for `04_perception`.

## Reading

- Control: Brian Douglas, Control Systems Lectures (YouTube). Tracks 01, 02.
- Robotics: Lynch and Park, Modern Robotics (free PDF and Coursera). Tracks 05, 08.
- RL: OpenAI Spinning Up; Sutton and Barto, Reinforcement Learning. Track 09.
- Robot learning papers: ACT (ALOHA), Diffusion Policy, OpenVLA, pi0, GR00T N1. Tracks 07, 10.
- Docs: LeRobot, MuJoCo, Isaac Lab, mjlab.
