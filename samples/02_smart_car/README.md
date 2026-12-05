# 02 Smart car

The kit car on the Uno. A mobile robot teaches drive control, safety, state machines, and estimation, and it becomes the cheap platform for the first learned policy in 03_raspberry_pi.

- Hardware: Smart car kit (chassis, two DC motors, H-bridge, ultrasonic on a servo, line sensors), Uno, battery pack. Host: Mac.
- Back to Engineering nodes: Autonomous Robot Car, Mechanical Fundamentals (https://www.backtoengineering.com/)

## Tasks

One folder per task, in order. Finish a task's Done when line before the next folder.

| Task | Concept | Physical AI |
|---|---|---|
| [`00_assemble_power`](00_assemble_power/README.md) Assemble and power budget | chassis, battery, current per motor, wheels up before the floor | power limits what a robot can do and for how long |
| [`01_differential_drive`](01_differential_drive/README.md) Differential drive | (v, w) to wheel speeds, trim the motor mismatch | an action space: policies output v and w, not wheel PWM |
| [`02_serial_drive_watchdog`](02_serial_drive_watchdog/README.md) Serial drive and watchdog | host drive commands, 300 ms timeout stop | a robot must stop when its policy stops talking |
| [`03_obstacle_scan`](03_obstacle_scan/README.md) Obstacle stop and range scan | servo-swept ultrasonic, state machine | a 1D scan is a tiny lidar; a state machine is the baseline a learned policy must beat |
| [`04_line_bang_bang`](04_line_bang_bang/README.md) Line follow, bang-bang | IR line sensors, on/off control | the simplest controller, kept as a baseline |
| [`05_line_pid`](05_line_pid/README.md) Line follow, PID | error from the sensor row, PID tuning, logs compared with 04 | tune from data, not by feel |
| [`06_odometry`](06_odometry/README.md) Odometry | dead reckoning from encoders, measured drift | estimates drift; robots need outside references such as a camera |
| [`07_heading_hold`](07_heading_hold/README.md) Heading hold | gyro heading PID, fused with odometry | sensor fusion on a moving robot |
