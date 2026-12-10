# 02 Raspberry Pi

The Pi is the robot computer: Linux, a camera, and Python. The track ends with the full physical-AI loop on the car: teleop, record, train, deploy.

- Hardware: Raspberry Pi with camera, the smart car from `01_arduino/11_smart_car`, Uno. Training: Mac or DGX Spark.
- Back to Engineering nodes: Sensor Station, Data Fundamentals, ML Fundamentals, Neural Networks (https://www.backtoengineering.com/)

## Tasks

One folder per task, in order. Run and understand a sample before the next folder.

| Task | Concept | Physical AI |
|---|---|---|
| [`00_os_ssh_uv`](00_os_ssh_uv/README.md) Pi setup | OS image, SSH from the Mac, uv, clone vnelab, run the tests | the onboard computer that runs perception and policies |
| [`01_gpio_jitter`](01_gpio_jitter/README.md) GPIO and jitter | gpiozero, timing jitter measured against the Uno | why the MCU does real time and Linux does the thinking |
| [`02_i2c_imu`](02_i2c_imu/README.md) I2C IMU on the Pi | smbus2, a sensor driver in Python | read sensors where the policy runs |
| [`03_camera_capture`](03_camera_capture/README.md) Camera capture | Picamera2, resolution, fps, exposure, end-to-end latency | the camera is the main policy input; latency is part of the observation |
| [`04_pi_drives_car`](04_pi_drives_car/README.md) Pi drives the car | Pi to Uno serial; the car implements the vnelab Robot protocol | one interface for every robot |
| [`05_rerun_telemetry`](05_rerun_telemetry/README.md) Telemetry in Rerun | stream camera and sensors to the Mac | you debug a robot by watching its data |
| [`06_teleop_car`](06_teleop_car/README.md) Teleop the car | keyboard or gamepad on the Mac, live video | teleoperation is how demonstrations are made |
| [`07_record_episodes`](07_record_episodes/README.md) Record episodes | timestamped (image, command) pairs, episode boundaries, sync | a dataset in the shape imitation learning needs |
| [`08_behavior_cloning`](08_behavior_cloning/README.md) Behavior cloning | small CNN from image to steering, trained on Mac or Spark, run on the Pi, laps scored | the full physical-AI loop on a cheap robot |
