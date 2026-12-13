# Parts

Fill in the kit list at `samples/01_arduino/00_blink`. A task asks you to buy a part only when it is not here.

## Bench

- [x] Multimeter
- [x] Soldering iron
- [ ] 3D printer: none. Printed parts come with a kit or from a print service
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

Model: ELEGOO Smart Robot Car Kit V3.0 Plus, assembled (`01_arduino/10_smart_car`). The kit's own sketches and datasheets came as a download (2021.01.29); vnelab uses them only as a reference.

| Part | Qty | Notes |
|---|---|---|
| Uno R3 + ELEGOO Smart Car Shield V3.0 | 1 | The shield fixes the car pin map: [Car pins](../samples/01_arduino/README.md#car-pins) |
| DC gear motors (yellow TT) | 4 | Two per side, in parallel on one L298N channel |
| H-bridge on the car | 1 | The kit's L298N module: 4 motor ports on 2 channels. ELEGOO's docs put ENA on the left side; on our car ENA drives the right side and ENB the left (measured with the remote, see `10_smart_car`) |
| H-bridge on the breadboard | 1 | L298N red board (`01_arduino/08_dc_motor_hbridge`). Remove the ENA and ENB jumper caps |
| SG90 servo | 1 | Pans the ultrasonic on the car (D3), and `01_arduino/07_servo`. The first one jammed and was replaced |
| Ultrasonic | 1 | HC-SR04, 4 pins, 5 V (`01_arduino/09_ultrasonic`). On the car: trigger A5, echo A4 |
| Line tracking module | 1 | 3 IR reflectance channels: D2, D4, D10 (step 4) |
| IR receiver and remote | 1 | D12. Not used in vnelab |
| Bluetooth module (BT16, BLE) | 1 | D0, D1. Unplug it to upload or to log over USB |
| Battery box, 2 x 18650 Li-ion, with switch | 1 | 8.4 V full, 7.4 V nominal, about 6 V empty. The switch is the car's hard stop. Measured in step 1: at rest ___ V, both sides running ___ V, at a motor port ___ V |
| IMU, wheel encoders | 0 | Not in this kit: the car drives open loop |

For the car steps: black electrical tape, 19 mm, and a light floor or poster board (step 4); a 2 to 3 m USB A-B cable for tethered logs; a tape measure and a stopwatch (steps 2 and 3).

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
