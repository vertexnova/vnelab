# Arduino tasks

Write one sketch at a time. This file is the order and the done check. The sketches are not in the repo yet.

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

Install LiquidCrystal I2C before the first upload. The address to try is `0x27`, then `0x3F`.

Any sketch that does not mean to move a motor still sets the H-bridge pins low in `setup`. A floating input can spin a motor.

## What Project Hub is for

These are servo arms. Yours is two DC motors plus one gripper servo. Take the habit, and leave the extra joints.

- [Arduino Robotic Arm](https://projecthub.arduino.cc/milespeterson101/arduino-robotic-arm-8b8601). Set the pots to a safe angle before the arm is allowed to move. Save a few poses and play them back slowly. A light block is enough for a grasp.
- [6 DOF arm with LCD](https://projecthub.arduino.cc/lenfromtoronto/6-degrees-of-freedom-robot-arm-system-24faad). Show the joint angles on the LCD. Step one degree at a time so the arm does not slam. A home command returns to a known pose. Pick-and-place is a stored sequence.
- [Simple servo arm](https://projecthub.arduino.cc/funbotix/simple-servo-robotic-arm-b9ee9e). A pot or joystick leads a joint. An ultrasonic can start or stop a motion.
- [DFRobot 6 DOF build](https://projecthub.arduino.cc/lee_curiosity/how-to-build-6-dof-robot-arm-from-dfrobot-kit-f14fca). Servo power is a separate supply. Logic ground and motor ground are tied. Do not power the motors from the Uno 5 V pin.
- [Object-avoiding FSM arm](https://projecthub.arduino.cc/Rboinho/object-avoiding-fsm-robot-arm-2640c2). Name each phase, and leave a phase only when the sensor says the phase is done.

Leave these out of this pass: a 6 DOF kit, a PCA9685, an IR remote, Lissajous drawings, a rolling base, and a Feetech driver for the SO-101.

## Lab contract

[`serial_joint.py`](../../src/vertexnova/lab/robots/serial_joint.py) sends `shoulder 90.00` at 115200 and reads one number back. Task 5 speaks that line. [`planar_fingertip`](../../src/vertexnova/lab/kinematics.py) is the two-link model tasks 9 and 10 invert. Link lengths start at 100 mm. Measure the real links and change those two numbers before trusting a point.

## Tasks

### 1. Estop and LCD

Folder `01_estop_lcd`.

The lamp and the LCD are the operator panel. Press estop and the latch stays at `STOP` until estop is released and reset is pressed. Boot may show `ARMED`. No motor moves. The H-bridge pins are driven low.

Done when a press latches `STOP` and reset is the only way back to `ARMED`.

### 2. Motor supply

Folder `02_motor_supply`.

One car-kit motor on the H-bridge. Cycle forward, brake, reverse, brake. The motor pack is on the H-bridge screws. Estop releases the driver so the shaft can be turned by hand. Brake holds the shaft.

Done when the shaft reverses on the kit pack, the Uno 5 V pin is not feeding that pack, and estop frees the shaft.

### 3. Joint sensor

Folder `03_joint_sensor`.

The shoulder pot is the joint angle. Outer legs to 5 V and ground, wiper to A0. Show volts and degrees on the LCD. Hold the last angle until it changes by at least two degrees, so noise does not look like motion. The motor stays released.

Done when turning the joint by hand moves the angle, and a still joint stays on one number.

### 4. One joint

Folder `04_one_joint`.

Drive the shoulder until the pot reads 90 degrees, then brake. Cap the PWM so a large error does not slam the gearbox. Inside two degrees, brake and hold. If the joint runs away from 90, swap the two motor wires. Estop releases the driver at once.

This is the Project Hub warning from the [pose-playback arm](https://projecthub.arduino.cc/milespeterson101/arduino-robotic-arm-8b8601): do not let the first motion be a jump. The one-degree stepping in the [LCD arm](https://projecthub.arduino.cc/lenfromtoronto/6-degrees-of-freedom-robot-arm-system-24faad) is the same idea. A speed cap is the DC-motor version of that step.

Done when the joint stops near 90 and estop lets you turn the shaft by hand.

### 5. Serial host

Folder `05_serial_host`, and `examples/pi/serial_host.py`.

The Pi sends `shoulder 90.00` and the Uno replies with the measured angle only. No other text on that serial line, or the lab cannot parse it. Clamp the command to 0 through 180 before the motor moves. Baud 115200.

```bash
PYTHONPATH=src python3 examples/pi/serial_host.py /dev/ttyACM0 shoulder 90
```

Done when the printed reply matches the LCD, and a new number becomes the new target.

### 6. Home and limits

Folder `06_home_limits`.

The shoulder switch is zero. On boot the motor creeps toward the switch. The pot reading at the click is zero. Hold 40 degrees after that. Cut targets to 8 through 120 so the joint does not grind the switch or run off the pot. Reverse motion must move into the switch and the pot number must fall. Eight seconds without a click shows `NO HOME` and releases the motor. Reset tries again.

The red home button on the [LCD arm](https://projecthub.arduino.cc/lenfromtoronto/6-degrees-of-freedom-robot-arm-system-24faad) is this same idea. Yours is a switch, because a DC joint has no built-in zero.

Done when the LCD reads `HOMED` and the joint stops off the switch, near 40.

### 7. Two joints

Folder `07_two_joints`.

Add the elbow: enable D6, direction D10 and D11, pot A1, home switch D4. Both joints home, then hold 40. The Pi can move one joint at a time:

```bash
PYTHONPATH=src python3 examples/pi/serial_host.py /dev/ttyACM0 shoulder 60
PYTHONPATH=src python3 examples/pi/serial_host.py /dev/ttyACM0 elbow 50
```

The reply is that joint's measured angle. The LCD shows both angles.

Done when both joints home and each command moves only the joint you named.

### 8. Gripper

Folder `08_gripper`.

The kit servo signal is D9. Power it from a 5 V line that is not the Uno pin, and tie the grounds. Ultrasonic trigger is D12 and echo is D13. Hold the servo open. When the range is 12 cm or less, hold the close angle. If the object is still there after half a second, the LCD reads `GRASP`. The servo has no angle wire, so the ultrasonic is the grasp check. Out of range, open again and show `FAR`.

The range check is the useful part of the [simple servo arm](https://projecthub.arduino.cc/funbotix/simple-servo-robotic-arm-b9ee9e) and the [FSM arm](https://projecthub.arduino.cc/Rboinho/object-avoiding-fsm-robot-arm-2640c2).

Done when a hand at the sensor closes the gripper, and pulling the hand away opens it.

### 9. Reach

Folder `09_reach`.

Set the two link lengths from the arm you built. After both joints home, solve a point in the plane and drive both motors in small steps. Use the same fingertip model as `planar_fingertip`: the elbow angle is relative to the first link. Start with x = 50 mm and y = 130 mm, which lands near 23 degrees and 92 degrees for 100 mm links. Finish when the fingertip is inside 8 mm. Show `UNREACH` if the point does not fit the links.

Project Hub arms replay saved joint angles. This task is the extra step the lab needs: a point, not a list of servo numbers.

Done when the LCD reads `REACH` for that point, and `UNREACH` for a point outside the links.

### 10. Pick and place

Folder `10_pick_place`, and `examples/pi/see_object.py`.

Boot holds. The lamp stays off until the Pi sends `enable`. Then home, ready pose, approach, descend, grasp, lift, place, release, retreat. A motion phase advances only when the fingertip is inside 8 mm. Descend waits for `see 1`. Grasp advances only if the ultrasonic still reads 12 cm or less. A phase that does not finish latches the lamp and the LCD names it: `NO SEE`, `NO GRASP`, `NO HOME`, `TIMEOUT`, `UNREACH`, or `STOP`.

Points in millimetres, for 100 mm links: ready (60, 140), approach (50, 125), descend (50, 105), place (80, 115). If you change the link lengths, recheck that both joint angles stay inside 8 to 130.

One process owns the serial port:

```bash
python3 examples/pi/see_object.py --port /dev/ttyACM0 --enable
```

The camera only answers whether a red object is in the center of the frame. Joint targets are ignored in this sketch. Reset after a failure returns to `WAIT ENABLE`.

The pose list in the [playback arm](https://projecthub.arduino.cc/milespeterson101/arduino-robotic-arm-8b8601) and the named phases in the [FSM arm](https://projecthub.arduino.cc/Rboinho/object-avoiding-fsm-robot-arm-2640c2) are the pattern. Yours adds the measured fingertip check and the camera line.

Done when the LCD reads `DONE`, or a missing object fails with `NO SEE` or `NO GRASP` instead of closing on empty air.
