# Parts

Fill in the kit list at `samples/01_arduino/00_blink`. A task asks you to buy a part only when it is not here.

## Bench

- [x] Multimeter
- [x] Soldering iron
- [x] 3D printer
- [x] Bench power supply

## Boards and computers

- [x] Arduino Uno
- [x] Raspberry Pi, model: ___
- [x] Raspberry Pi camera, model: ___
- [x] DGX Spark
- [x] Mac

## Breadboard parts

- [x] Breadboard, jumper wires, LED (blue), resistors 1k, 10k, 220k
- [x] A red LED and a green LED (`01_arduino/09_ultrasonic`)
- [ ] A second 10k resistor, for the supply divider of `01_arduino/07_servo`
- [ ] SG90 servo (`01_arduino/07_servo`)
- [ ] A second breadboard, and a 5 V breadboard power module if there is no bench supply for the servo
- [x] Tactile push button, 4-pin (`01_arduino/01_button`)
- [x] 16x2 character LCD with an I2C backpack, QAPASS 1602A (`01_arduino/06_estop_lcd`). Backpack address: 0x27 or 0x3F, found by the sketch
- [x] 3-pin switch for the estop (`01_arduino/06_estop_lcd`). Identify with the meter: it must be SPDT, with a common pin and a normally-closed pin. Type: ___
- [ ] Female-to-male jumper wires, at least 4, for the LCD backpack (`01_arduino/06_estop_lcd`)
- [x] One capacitor, 1 to 100 uF, for the optional RC filter in `01_arduino/04_pwm`. Value: ___
- [x] Potentiometers, 3 legs, several (`01_arduino/03_analog_pot`). In use: B50K, 50 kohm linear. To identify others, see that README. One part with two knobs on one body is for later.

## Smart car kit

Model: ___

| Part | Qty | Notes |
|---|---|---|
| DC gear motors | | |
| H-bridge (model) | 1 | L298N red board (`01_arduino/08_dc_motor_hbridge`). Remove the ENA and ENB jumper caps |
| Servo (SG90?) | | `01_arduino/07_servo`; two, as shoulder and elbow, in `01_arduino/10_two_joint_arm` |
| Ultrasonic | 1 | HC-SR04, 4 pins, 5 V (`01_arduino/09_ultrasonic`) |
| Line sensors | | |
| IMU (MPU6050?) | | |
| Wheel encoders or speed discs | | |
| Battery pack and holder | | Motor power in `01_arduino/08_dc_motor_hbridge`. Voltage: ___ (measure it; the sample needs under 9 V) |
| Other | | |

## SO-101

- [ ] Follower kit (6x STS3215, bus board, 12 V supply)
- [ ] Leader kit
- [ ] Printed parts: follower, leader
- [ ] Cameras: top, wrist
- [ ] Clamps

## Maybe later

Buy only when the task comes up and the kit lacks it.

| Part | For task |
|---|---|
| MPU6050 IMU | `02_raspberry_pi/02_i2c_imu` |
| Two-axis input (a dual-knob part or joystick module) | teleop and the smart car |
| VL53L0X ToF sensor | `03_perception/05_depth` |
| INA219 current sensor | `01_arduino/08_dc_motor_hbridge` (optional) |
| Printed checkerboard and ArUco markers | `03_perception/01`, `03` |
