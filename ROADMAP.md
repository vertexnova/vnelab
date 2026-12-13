# Roadmap

From a blinking LED to a robot that learns. One task at a time, in order. Each task is a folder under `samples/`.

Current task: [`samples/02_raspberry_pi/00_os_ssh_uv`](samples/02_raspberry_pi/00_os_ssh_uv/README.md), the first task of the Raspberry Pi track. The Arduino track is done. Next: the rest of the Pi track, then the SO-101.

## How we work

- You do the hardware setup and write the code. Notes are optional: add a `notes.md` to any task folder if you want one.
- Claude writes the task README before you start, answers questions during it, reviews the code after, then ticks the box here and moves "Current task" to the next folder.
- A task is done when you have run it, seen the expected output, and understood the Key Concepts. Then the next folder. A track can be closed with some measurements still open: they are listed under the track as follow-ups, and are not part of what made it done.
- A large task is built in steps, one branch and pull request per step. Its sketch grows by one step each time; its folder has an overview `README.md` and one `stepN_<name>.md` per step (`01_arduino/10_smart_car`).
- Code that works and gets reused moves from `samples/` into `src/vertexnova/lab/` (Python) or `samples/01_arduino/libraries/vnelab/` (Arduino C++), with a test.

## Choices

The long-term picture (layers, loops, firmware growth, invariants) is in [docs/architecture.md](docs/architecture.md).

- Python first: LeRobot, MuJoCo, Isaac Lab, and every VLA are Python. C++ for firmware, and later a VertexNova digital-twin viewer.
- Simulation: MuJoCo first, on the Mac and the Spark. Isaac Sim 6.2 / Isaac Lab 3 on the DGX Spark from `08_rl`. mjlab (Isaac Lab API on MuJoCo Warp) sits between them.
- Every robot implements `Robot` (`read() -> Observation`, `write(Action)`), so the recorder, eval, and policies run on the car, the SO-101, and whatever comes next.
- CAD: Onshape. `onshape-to-robot` turns an assembly into URDF/MJCF.
- Map: the Back to Engineering tech tree, https://www.backtoengineering.com/. Each track lists its nodes.

## 01 Arduino

- [x] [`01_arduino/00_blink`](samples/01_arduino/00_blink/README.md) Blink and the toolchain: compile, upload, Ohm's law, LED current on the meter
- [x] [`01_arduino/01_button`](samples/01_arduino/01_button/README.md) Button: digital input, pull-up, debounce, edge detection
- [x] [`01_arduino/02_serial_plot`](samples/01_arduino/02_serial_plot/README.md) Serial print and plotter: telemetry, baud rate, Serial Plotter
- [x] [`01_arduino/03_analog_pot`](samples/01_arduino/03_analog_pot/README.md) Analog pot: ADC, voltage divider, quantization, counts to degrees
- [x] [`01_arduino/04_pwm`](samples/01_arduino/04_pwm/README.md) PWM: duty cycle, frequency, average volts on the meter
- [x] [`01_arduino/05_fixed_rate_loop`](samples/01_arduino/05_fixed_rate_loop/README.md) Fixed-rate loop: millis() scheduling without delay(), loop jitter
- [x] [`01_arduino/06_estop_lcd`](samples/01_arduino/06_estop_lcd/README.md) Estop and LCD: interrupt, latch, I2C bus, LCD
- [x] [`01_arduino/07_servo`](samples/01_arduino/07_servo/README.md) Servo: hobby servo pulses, position loop inside the servo, supply dip
- [x] [`01_arduino/08_dc_motor_hbridge`](samples/01_arduino/08_dc_motor_hbridge/README.md) DC motor and H-bridge: direction, speed, brake vs coast, stall current, flyback, shared ground
- [x] [`01_arduino/09_ultrasonic`](samples/01_arduino/09_ultrasonic/README.md) Ultrasonic range: time of flight, speed of sound, median filter
- [x] [`01_arduino/10_smart_car`](samples/01_arduino/10_smart_car/README.md) Smart car (ELEGOO V3.0 Plus), in four steps: bring-up (shield pin map, power path, each wheel with the wheels off), drive ((v, w) to wheel duties), obstacle stop (stopping distance, guard), line follow (first feedback controller)

Follow-ups: the track is closed with these runs still open, and the READMEs mark them as predicted or blank. Smart car step 4 (line follow) has run only in the host tests, not yet on the car.

- `09_ultrasonic`: record a run with tape-measured holds, then commit `data/run.csv` and the plot.
- `10_smart_car` step 2: measure the floor `kMinDuty`, the speed at `v` 0.5 and the turn rate at `w` 0.5.
- `10_smart_car` step 3: calibrate `kPanAheadUs` by eye (still the 1500 default) and run avoid mode with real looks.
- `10_smart_car` step 4: run line follow on the car.
- `10_smart_car`: paste the real telemetry lines and compile sizes over the predicted ones.

## 02 Raspberry Pi

- [ ] [`02_raspberry_pi/00_os_ssh_uv`](samples/02_raspberry_pi/00_os_ssh_uv/README.md) Pi setup: OS image, SSH from the Mac, uv, clone vnelab, run the tests
- [ ] [`02_raspberry_pi/01_gpio_jitter`](samples/02_raspberry_pi/01_gpio_jitter/README.md) GPIO and jitter: gpiozero, timing jitter measured against the Uno
- [ ] [`02_raspberry_pi/02_i2c_imu`](samples/02_raspberry_pi/02_i2c_imu/README.md) I2C IMU on the Pi: smbus2, a sensor driver in Python
- [ ] [`02_raspberry_pi/03_camera_capture`](samples/02_raspberry_pi/03_camera_capture/README.md) Camera capture: Picamera2, resolution, fps, exposure, end-to-end latency
- [ ] [`02_raspberry_pi/04_pi_drives_car`](samples/02_raspberry_pi/04_pi_drives_car/README.md) Pi drives the car: Pi to Uno serial; the car implements the vnelab Robot protocol
- [ ] [`02_raspberry_pi/05_rerun_telemetry`](samples/02_raspberry_pi/05_rerun_telemetry/README.md) Telemetry in Rerun: stream camera and sensors to the Mac
- [ ] [`02_raspberry_pi/06_teleop_car`](samples/02_raspberry_pi/06_teleop_car/README.md) Teleop the car: keyboard or gamepad on the Mac, live video
- [ ] [`02_raspberry_pi/07_record_episodes`](samples/02_raspberry_pi/07_record_episodes/README.md) Record episodes: timestamped (image, command) pairs, episode boundaries, sync
- [ ] [`02_raspberry_pi/08_behavior_cloning`](samples/02_raspberry_pi/08_behavior_cloning/README.md) Behavior cloning: small CNN from image to steering, trained on Mac or Spark, run on the Pi, laps scored

## 03 Perception

- [ ] [`03_perception/00_pinhole_projection`](samples/03_perception/00_pinhole_projection/README.md) Pinhole projection: intrinsics by hand vs cv2.projectPoints
- [ ] [`03_perception/01_intrinsics_calibration`](samples/03_perception/01_intrinsics_calibration/README.md) Calibrate intrinsics: checkerboard, reprojection error, undistort
- [ ] [`03_perception/02_color_segmentation`](samples/03_perception/02_color_segmentation/README.md) Color segmentation: HSV threshold, contours, a box on the red cube
- [ ] [`03_perception/03_aruco_pose`](samples/03_perception/03_aruco_pose/README.md) ArUco pose: solvePnP, 6-DOF marker pose, axes drawn on the image
- [ ] [`03_perception/04_pixel_to_robot`](samples/03_perception/04_pixel_to_robot/README.md) Pixel to robot frame: homography to the table plane, extrinsics, frames
- [ ] [`03_perception/05_depth`](samples/03_perception/05_depth/README.md) Depth: ToF or stereo depth, point cloud in Rerun
- [ ] [`03_perception/06_learned_detector`](samples/03_perception/06_learned_detector/README.md) Learned detector: pretrained detector, latency vs accuracy on Pi and Mac

## 04 SO-101 follower

- [ ] [`04_follower/00_print_parts`](samples/04_follower/00_print_parts/README.md) Print parts: print settings, supports, tolerances, BOM check
- [ ] [`04_follower/01_servo_bus`](samples/04_follower/01_servo_bus/README.md) Servo bus: one STS3215 on the bus: ID, baud, position, load, temperature
- [ ] [`04_follower/02_assemble`](samples/04_follower/02_assemble/README.md) Assemble the follower: assembly order, cable routing, horn alignment
- [ ] [`04_follower/03_diagnostics`](samples/04_follower/03_diagnostics/README.md) Diagnostics: supply under load, ports, IDs, the hardware file
- [ ] [`04_follower/04_calibrate`](samples/04_follower/04_calibrate/README.md) Calibrate: zero offsets, ranges, calibration backup
- [ ] [`04_follower/05_joint_trajectories`](samples/04_follower/05_joint_trajectories/README.md) Joint trajectories: trapezoid and min-jerk profiles, tracking error
- [ ] [`04_follower/06_forward_kinematics`](samples/04_follower/06_forward_kinematics/README.md) Forward kinematics: 6-DOF FK from measured links, joint-state message
- [ ] [`04_follower/07_inverse_kinematics`](samples/04_follower/07_inverse_kinematics/README.md) Inverse kinematics: Jacobian, damped least squares, limits, singularities
- [ ] [`04_follower/08_scripted_pick`](samples/04_follower/08_scripted_pick/README.md) Scripted pick: camera + IK + phase machine with failure codes

## 05 Teleop

- [ ] [`05_teleop/00_leader_build`](samples/05_teleop/00_leader_build/README.md) Build the leader: print and assemble the leader arm
- [ ] [`05_teleop/01_calibrate_leader`](samples/05_teleop/01_calibrate_leader/README.md) Calibrate the leader: leader ranges matched to the follower
- [ ] [`05_teleop/02_teleop`](samples/05_teleop/02_teleop/README.md) Teleop: leader to follower, measured latency
- [ ] [`05_teleop/03_cameras`](samples/05_teleop/03_cameras/README.md) Cameras: top and wrist cameras, fixed mounts, task file
- [ ] [`05_teleop/04_demo_practice`](samples/05_teleop/04_demo_practice/README.md) Demo practice: consistent, smooth demos, practiced without recording

## 06 Imitation learning

- [ ] [`06_imitation/00_record_dataset`](samples/06_imitation/00_record_dataset/README.md) Record dataset: LeRobot record, manifest pinned to the hardware
- [ ] [`06_imitation/01_inspect_dataset`](samples/06_imitation/01_inspect_dataset/README.md) Inspect dataset: replay, joint plots, find and drop bad episodes
- [ ] [`06_imitation/02_train_act`](samples/06_imitation/02_train_act/README.md) Train ACT: ACT on the Spark, inputs and outputs named
- [ ] [`06_imitation/03_eval_rollouts`](samples/06_imitation/03_eval_rollouts/README.md) Eval rollouts: tagged trials: ok, estop, camera_moved, limit, policy_miss
- [ ] [`06_imitation/04_held_out`](samples/06_imitation/04_held_out/README.md) Held-out positions: positions kept out of training, scored after
- [ ] [`06_imitation/05_diffusion_vs_act`](samples/06_imitation/05_diffusion_vs_act/README.md) Diffusion Policy vs ACT: same data, two policies, success and smoothness compared
- [ ] [`06_imitation/06_second_task`](samples/06_imitation/06_second_task/README.md) Second task: a new task file through the same recorder and eval

## 07 Simulation

- [ ] [`07_sim/00_mujoco_basics`](samples/07_sim/00_mujoco_basics/README.md) MuJoCo basics: MJCF, bodies, joints, actuators, step, viewer
- [ ] [`07_sim/01_so101_model`](samples/07_sim/01_so101_model/README.md) SO-101 model: load the SO-101 MJCF, joint names matched to configs
- [ ] [`07_sim/02_mujoco_robot`](samples/07_sim/02_mujoco_robot/README.md) MuJoCo Robot adapter: a sim robot that implements read() and write()
- [ ] [`07_sim/03_system_id`](samples/07_sim/03_system_id/README.md) System identification: fit servo gains, friction, and delay from real step logs
- [ ] [`07_sim/04_sim_vs_real`](samples/07_sim/04_sim_vs_real/README.md) Sim vs real: same trajectory on both, error logged
- [ ] [`07_sim/05_ros2_basics`](samples/07_sim/05_ros2_basics/README.md) ROS 2 basics: nodes, topics, services, tf2 on the Spark
- [ ] [`07_sim/06_ros2_control_rviz`](samples/07_sim/06_ros2_control_rviz/README.md) ros2_control and RViz: SO-101 URDF in RViz, joint states from vnelab

## 08 Reinforcement learning

- [ ] [`08_rl/00_rl_basics`](samples/08_rl/00_rl_basics/README.md) RL basics: Gymnasium, CartPole, random agent, returns
- [ ] [`08_rl/01_ppo_from_scratch`](samples/08_rl/01_ppo_from_scratch/README.md) PPO from scratch: one-file PPO on CartPole and Pendulum
- [ ] [`08_rl/02_reach_env`](samples/08_rl/02_reach_env/README.md) Reach environment: SO-101 reach task in MuJoCo, reward and termination design
- [ ] [`08_rl/03_train_reach`](samples/08_rl/03_train_reach/README.md) Train reach: PPO on the reach env, learning curves
- [ ] [`08_rl/04_isaac_lab_setup`](samples/08_rl/04_isaac_lab_setup/README.md) Isaac Lab setup: Isaac Sim 6.2 and Isaac Lab 3 on the Spark
- [ ] [`08_rl/05_parallel_training`](samples/08_rl/05_parallel_training/README.md) Parallel training: Isaac Lab or mjlab, many envs, rsl_rl or skrl
- [ ] [`08_rl/06_domain_randomization`](samples/08_rl/06_domain_randomization/README.md) Domain randomization: randomized mass, friction, delay, lighting
- [ ] [`08_rl/07_sim_to_real`](samples/08_rl/07_sim_to_real/README.md) Sim to real: deploy the sim policy on the real arm, eval tags

## 09 Vision-language-action models

- [ ] [`09_vla/00_vla_concepts`](samples/09_vla/00_vla_concepts/README.md) VLA concepts: read RT-2, OpenVLA, pi0, GR00T; run one pretrained model
- [ ] [`09_vla/01_language_dataset`](samples/09_vla/01_language_dataset/README.md) Language dataset: episodes recorded with task sentences
- [ ] [`09_vla/02_finetune_smolvla`](samples/09_vla/02_finetune_smolvla/README.md) Fine-tune SmolVLA: LeRobot SmolVLA on your dataset
- [ ] [`09_vla/03_finetune_large_vla`](samples/09_vla/03_finetune_large_vla/README.md) Fine-tune a larger VLA: pi0 or GR00T on the Spark
- [ ] [`09_vla/04_eval_by_sentence`](samples/09_vla/04_eval_by_sentence/README.md) Eval by sentence: two tasks chosen by sentence, tagged trials

## 10 Capstone

- [ ] [`10_capstone/00_choose_the_robot`](samples/10_capstone/00_choose_the_robot/README.md) Choose the robot: the problem, users, success measure
- [ ] [`10_capstone/01_design`](samples/10_capstone/01_design/README.md) Design: CAD, BOM, system diagram, safety
- [ ] [`10_capstone/02_build`](samples/10_capstone/02_build/README.md) Build: print, wire, bring up
- [ ] [`10_capstone/03_integrate`](samples/10_capstone/03_integrate/README.md) Integrate: Robot adapter, recorder, policy, eval
- [ ] [`10_capstone/04_twin_viewer`](samples/10_capstone/04_twin_viewer/README.md) VertexNova twin viewer: C++ viewer of live robot state with vnescene/vneusd
- [ ] [`10_capstone/05_demo_writeup`](samples/10_capstone/05_demo_writeup/README.md) Demo and write-up: video, numbers, what failed

## Parts

On the bench: Uno, breadboard, smart car kit, Raspberry Pi with camera, SO-101 kit, multimeter, soldering iron, bench supply. There is no 3D printer: printed parts come with a kit or from a print service.

Inventory the kit in [`hardware/bom.md`](hardware/bom.md) at `01_arduino/00`. Buy only what a task needs and the kit lacks. Likely: MPU6050 IMU (`02_raspberry_pi/02`), VL53L0X ToF (`03_perception/05`), INA219 current sensor. Print a checkerboard and ArUco markers for `03_perception`.

## Reading

- Control: Brian Douglas, Control Systems Lectures (YouTube). Tracks 01, 04.
- Robotics: Lynch and Park, Modern Robotics (free PDF and Coursera). Tracks 04, 07.
- RL: OpenAI Spinning Up; Sutton and Barto, Reinforcement Learning. Track 08.
- Robot learning papers: ACT (ALOHA), Diffusion Policy, OpenVLA, pi0, GR00T N1. Tracks 06, 09.
- Docs: LeRobot, MuJoCo, Isaac Lab, mjlab.
