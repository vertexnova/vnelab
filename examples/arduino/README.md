# Arduino tasks

Tool install for Windows, macOS, and Linux is in [setup.md](setup.md). Write one sketch at a time. Start at `00_uno_breadboard`. Each folder is one task, and the next folder waits until that task's done line is true. The sketches are not in the repo yet.

Put each sketch in `examples/arduino/<folder>/<folder>.ino` so the Arduino IDE accepts it. The Pi scripts, written at tasks 5 and 10, go in `examples/pi/`. The Uno owns the pins. The Pi only sends lines and reads the camera.

The SO-101 stays packed until this arm can home, reach, and finish a pick.

## Parts

- Arduino Uno, breadboard, LED, 220 or 330 ohm resistor, estop button, reset button
- Two DC gear motors from the smart robot car kit, and the kit H-bridge
- One potentiometer on each joint shaft
- The kit servo as the gripper, and the kit ultrasonic as the range sensor
- A 16x2 LCD with an I2C backpack
- A separate motor pack. The Uno 5 V pin feeds the LCD and the pots, not the motors. Tie the grounds together.
- Raspberry Pi with a camera, used only at tasks 5 and 10

## Pins

Keep this map for every sketch. A4 and A5 stay on the LCD because the backpack is I2C. That is the same limit called out in the [DFRobot 6 DOF build](https://projecthub.arduino.cc/lee_curiosity/how-to-build-6-dof-robot-arm-from-dfrobot-kit-f14fca).

| Pin | Function |
|---|---|
| D2 | Estop button to ground |
| D3 | Shoulder home switch to ground |
| D4 | Elbow home switch to ground |
| D5 | Shoulder enable, PWM |
| D6 | Elbow enable, PWM |
| D7, D8 | Shoulder direction |
| D9 | Gripper servo signal |
| D10, D11 | Elbow direction |
| D12, D13 | Ultrasonic trigger, echo |
| A0 | Shoulder potentiometer wiper |
| A1 | Elbow potentiometer wiper |
| A2 | Status lamp, through 220 or 330 ohm |
| A3 | Reset button to ground |
| A4, A5 | LCD SDA, SCL |

Install LiquidCrystal I2C at task 01, not for the blink. The address to try is `0x27`, then `0x3F`.

Any sketch that does not mean to move a motor still sets the H-bridge pins low in `setup`. A floating input can spin a motor.

## What Project Hub is for

These are servo arms. Yours is two DC motors plus one gripper servo. Take the habit, and leave the extra joints.

- [Arduino Robotic Arm](https://projecthub.arduino.cc/milespeterson101/arduino-robotic-arm-8b8601). Set the pots to a safe angle before the arm is allowed to move. Save a few poses and play them back slowly. A light block is enough for a grasp.
- [Recordable Cardboard Robot Arm](https://projecthub.arduino.cc/ryan6534/recordable-cardboard-robot-arm-4b6783). The computer sends one saved pose at a time. The board moves the joints.
- [Robot Arm Automation](https://projecthub.arduino.cc/danielgass/robot-arm-automation-c4e0cb). Stored poses survive power-off. A target past a mechanical stop heats the motor.
- [6 DOF arm with LCD](https://projecthub.arduino.cc/lenfromtoronto/6-degrees-of-freedom-robot-arm-system-24faad). Show the joint angles on the LCD. Step one degree at a time so the arm does not slam. A home command returns to a known pose. Pick-and-place is a stored sequence.
- [Simple servo arm](https://projecthub.arduino.cc/funbotix/simple-servo-robotic-arm-b9ee9e). A pot or joystick leads a joint. An ultrasonic can start or stop a motion.
- [DFRobot 6 DOF build](https://projecthub.arduino.cc/lee_curiosity/how-to-build-6-dof-robot-arm-from-dfrobot-kit-f14fca). Servo power is a separate supply. Logic ground and motor ground are tied. Do not power the motors from the Uno 5 V pin.
- [Object-avoiding FSM arm](https://projecthub.arduino.cc/Rboinho/object-avoiding-fsm-robot-arm-2640c2). Name each phase, and leave a phase only when the sensor says the phase is done.

Leave these out of this pass: a 6 DOF kit, a PCA9685, an IR remote, Lissajous drawings, a rolling base, and a Feetech driver for the SO-101.

## Lab contract

[`serial_joint.py`](../../src/vertexnova/lab/robots/serial_joint.py) sends `shoulder 90.00` at 115200 and reads one number back. Task 5 speaks that line. [`planar_fingertip`](../../src/vertexnova/lab/kinematics.py) is the two-link model tasks 10 and 11 invert. Link lengths start at 100 mm. Measure the real links and change those two numbers before trusting a point.

## Tasks

Each row is one folder. Open that folder's README and finish it before the next row.

| Folder | One task |
|---|---|
| `00_uno_breadboard` | Install the CLI, then blink a breadboard LED. |
| `01_estop_lcd` | Latch `STOP` on the LCD. |
| `02_motor_supply` | One motor on the kit pack. |
| `03_joint_sensor` | Potentiometer reads degrees. |
| `04_one_joint` | Shoulder drives to 90 and brakes. |
| `05_serial_host` | Spark sends `shoulder 90.00`. |
| `06_home_limits` | Switch click is zero. |
| `07_two_joints` | Elbow joins the shoulder. |
| `08_gripper` | Servo closes only when the ultrasonic is close. |
| `09_teach_replay` | Store up to five poses and play them back. |
| `10_reach` | Fingertip stops near one point. |
| `11_pick_place` | One pick, phase by phase. |
