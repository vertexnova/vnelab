# 01 Arduino

Electronics and embedded control on the Uno, with the smart car kit's motors, H-bridge, servo, and ultrasonic on a breadboard. The track ends with two small robots: a two-joint arm and the smart car. Every later robot rests on these skills.

- Hardware: Uno, breadboard, kit parts, multimeter, bench supply. Host: Mac or DGX Spark.
- Back to Engineering nodes: Electronics Fundamentals, Circuits, Blink an LED, Soldering (https://www.backtoengineering.com/)

## Tasks

One folder per task, in order. Run and understand a sample before the next folder.

| Task | Concept | Physical AI |
|---|---|---|
| [`00_blink`](00_blink/README.md) Blink and the toolchain | compile, upload, Ohm's law, LED current on the meter | every robot starts as code you can build, flash, and trust |
| [`01_button`](01_button/README.md) Button | digital input, pull-up, debounce, edge detection | a clean digital signal is the simplest observation |
| [`02_serial_plot`](02_serial_plot/README.md) Serial print and plotter | telemetry, baud rate, Serial Plotter | your first observation stream; every dataset starts as logged telemetry |
| [`03_analog_pot`](03_analog_pot/README.md) Analog pot | ADC, voltage divider, quantization, counts to degrees | a joint sensor is an angle sensor; this is the cheapest one |
| [`04_pwm`](04_pwm/README.md) PWM | duty cycle, frequency, average volts on the meter | PWM is how an action becomes power at a motor |
| [`05_fixed_rate_loop`](05_fixed_rate_loop/README.md) Fixed-rate loop | millis() scheduling without delay(), loop jitter | controllers and policies run at a fixed rate; jitter is noise in time |
| [`06_estop_lcd`](06_estop_lcd/README.md) Estop and LCD | interrupt, latch, I2C bus, LCD | a robot that learns needs a stop the policy cannot override |
| [`07_servo`](07_servo/README.md) Servo | hobby servo pulses, position loop inside the servo, supply dip | SO-101 joints are smart servos; this is the simple version |
| [`08_dc_motor_hbridge`](08_dc_motor_hbridge/README.md) DC motor and H-bridge | direction, speed, brake vs coast, stall current, flyback, shared ground | torque is current; the motor is where actions meet physics |
| [`09_ultrasonic`](09_ultrasonic/README.md) Ultrasonic range | time of flight, speed of sound, median filter | real sensors are noisy; filtering trades noise for latency |
| [`10_two_joint_arm`](10_two_joint_arm/README.md) Two-joint arm | two servos as shoulder and elbow, joint limits, forward and inverse kinematics, smooth moves | the SO-101 is this arm with more joints; IK turns a target point into joint angles |
| [`11_smart_car`](11_smart_car/README.md) Smart car | both bridge channels as wheels, (v, w) to wheel duties, ultrasonic obstacle stop, estop | the first whole robot: sense, decide, act, with a stop the driver cannot override |

## Setup

Tool install for macOS, Linux (including the DGX Spark), and Windows is in [setup.md](setup.md). Each sketch lives in `samples/01_arduino/<folder>/<folder>.ino`. The folder name and the `.ino` name must match.

Code the sketches share is the [`vnelab` Arduino library](libraries/vnelab/README.md), beside them in `libraries/` (compile with `--library samples/01_arduino/libraries/vnelab`, or point the IDE sketchbook at this folder). A run is logged with `vnelab-log` into the sample's `data/run.csv`, drawn with `vnelab-plot`, and `vnelab-diagnose` (a run, or the port while the board runs) says what looks wrong. Every line follows [docs/telemetry.md](../../docs/telemetry.md); from 06 on it starts with the board clock `t_ms`.

## Pins

One map for the whole track, so a later sketch never fights an earlier wire. In code it is `vne::lab::pins` in [`pin_map.h`](libraries/vnelab/src/arduino/pin_map.h), which mirrors this table. Motor A and motor B are the two kit motors. In `11_smart_car` they are the left and right wheels.

| Pin | Function | From task |
|---|---|---|
| D2 | Estop button to ground (interrupt 0) | 06 |
| D3 | Elbow servo signal | 10 |
| D4 | Button to ground. In 08 it starts the motor cycle | 01 (08) |
| D5 | Motor A enable, PWM | 08 |
| D6 | Motor B enable, PWM | 08 |
| D7, D8 | Motor A direction | 08 |
| D9 | Servo signal. In 10 the shoulder servo | 07 (10) |
| D10, D11 | Motor B direction. D11 is also the PWM test output of 04, on Timer2 | 08 (04) |
| D12, D13 | Ultrasonic trigger, echo | 09 |
| A0 | Potentiometer wiper. In 09, with no pot wired, the green LED through 1k | 03 (09) |
| A1 | Telemetry analog probe: open, or a jumper to GND, 3V3, or 5V. In 04 it is the PWM loopback input from D11. In 09 the red LED through 1k | 02 (04, 09) |
| A2 | Status lamp: heartbeat and status patterns ([contract](libraries/vnelab/README.md#status-lamp-contract)), through 220 ohm to 1 kohm; compute the current first | 00 |
| A3 | Reset button to ground | 06 |
| A4, A5 | I2C SDA, SCL for the LCD | 06 |

The Servo library takes Timer1, so D9 and D10 lose `analogWrite`. D10 is only a direction pin here, so nothing breaks. The same timer drives both servos in 10, whatever pins they use.

## Rules for every sketch

- From 06 on, a sketch that does not mean to move a motor still drives the H-bridge pins low in `setup` (`pins::motorPinsBegin()`). A floating input can spin a motor.
- Motors run from the motor pack or the bench supply, never the Uno 5 V pin. Tie the grounds.
- Serial runs at 115200.
- No long `delay()` once a motor is wired. An estop press must act at once.

## Host contract

[`serial_joint.py`](../../src/vertexnova/lab/robots/serial_joint.py) sends `shoulder 90.00` at 115200 and reads one number back. No sketch in this track speaks that line: every task here runs on the board alone. The host command line and its timeout arrive in [`02_raspberry_pi/04_pi_drives_car`](../02_raspberry_pi/04_pi_drives_car/README.md). Later, the car and the SO-101 use the same `Robot` interface on the host side.

## Habits from Arduino Project Hub

- [Robot Arm Automation](https://projecthub.arduino.cc/danielgass/robot-arm-automation-c4e0cb): a target past a mechanical stop heats the motor.
- [DFRobot 6 DOF build](https://projecthub.arduino.cc/lee_curiosity/how-to-build-6-dof-robot-arm-from-dfrobot-kit-f14fca): actuators get their own supply; logic ground and motor ground are tied.
- [6 DOF arm with LCD](https://projecthub.arduino.cc/lenfromtoronto/6-degrees-of-freedom-robot-arm-system-24faad): step one degree at a time so a joint does not slam; a home command returns to a known pose.
- [Object-avoiding FSM arm](https://projecthub.arduino.cc/Rboinho/object-avoiding-fsm-robot-arm-2640c2): name each phase, and leave a phase only when a sensor says it is done.
