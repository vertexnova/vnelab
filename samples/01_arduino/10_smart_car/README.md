# 10 - Smart Car

The assembled ELEGOO Smart Robot Car V3.0 Plus, grown from a car that only spins each wheel into a robot that follows a line and stops for obstacles. One sketch grows over four steps, one branch each, and every step adds one tested `vnelab` module.

## Steps

| Step | Branch | What it adds | Library module | Physical AI | State |
|---|---|---|---|---|---|
| 1 Bring-up | `VNE_LAB_EXAMPLE_SMART_CAR_KIT` | shield pin map, power path, each side alone with the wheels off | `car_pins` | how every robot starts | this step |
| 2 Drive | `VNE_LAB_EXAMPLE_SMART_CAR_DRIVE` | (v, w) to wheel duties, deadband, open-loop square, measured top speed and turn rate | `mixDiffDrive`, `HBridgeMotor::drive` | (v, w) is the action space of every later policy | not started |
| 3 Obstacle stop | `VNE_LAB_EXAMPLE_SMART_CAR_STOP` | stopping distance, a guard with hysteresis, the loop's time budget | `ObstacleGuard` | the layer no policy can override | not started |
| 4 Line follow | `VNE_LAB_EXAMPLE_SMART_CAR_LINE` | line position from 3 sensors, P and PD control, tuning | `linePosition`, `Pid` | the first hand-written policy | not started |

The kit's own lesson sketches (in the ELEGOO download) use the same pins. This sample keeps their pin numbers and nothing else: no `delay()` while a motor runs, no `String`, a fixed-rate loop.

## Circuit

![Power path and pin map](images/10_smart_car_power_pins.svg)
*Figure 1: The car as the shield wires it. The switched pack feeds the shield's Vin net, which powers the Uno through its regulator and the L298N through the L298N_POWER port. D5, D7, D8 drive channel A (the two left motors, in parallel); D6, D9, D11 drive channel B (the two right motors). Every sensor has a fixed pin. A0 to A3 are free.*

## Hardware and Safety

- The assembled car, its charged 2 x 18650 pack, a USB A-B cable, a box to stand the car on, multimeter. The pin table is in the track README under [Car pins](../README.md#car-pins).
- Uploading replaces ELEGOO's firmware, so the phone app stops working. To get it back, upload `Main program/SmartCar_Core_20210127` from the kit download in the Arduino IDE, with the `IRremote` library from `Copy Me First`.

Before the first upload:

| Check | Why |
|---|---|
| **Unplug the Bluetooth module** from its 4-pin port | It drives D0, the Uno's RX. The USB chip reaches D0 through a 1k resistor, so the module wins: uploads fail and logs fill with garbage. |
| **Car on a box, wheels off** (step 1 runs before the wheels go on) | A wrong direction or a stuck loop must not drive the car off the bench. |
| Pack voltage, DC volts, switch on, at the shield's GND/Vin socket | Below about 7 V the Uno's regulator starts to drop out: charge first. Above 8.4 V it is not a 2-cell Li-ion pack: stop. |
| **Power order** | With USB in, the Uno keeps running while the battery is off, so switching the battery on mid-cycle moves the motors at once, before any 3 s wait. Off the box: unplug USB, then switch on; the Uno boots from the pack and waits 3 s. On the box with USB in (uploads, logs): wheels off, switch on, then press RESET. Holding RESET while switching on is no fix: in reset the Uno's pins float, and so do the bridge inputs. |
| Fingers and cables clear of the shafts | The battery switch is the only hard stop. |

Check the assembly, battery off, against the shield's labels:

| # | Shield port | Goes to |
|---|---|---|
| 1 | GND/Vin socket, beside RESET | the battery box, through its switch (follow the cable) |
| 2 | L298N_POWER (GND, Vin) | the L298N power input |
| 3 | L298N_CONTROL (6, 11, 9, 8, 7, 5) | L298N ENB, IN4, IN3, IN2, IN1, ENA |
| 4 | SERVO (GND, +5V, 3) | the SG90 under the ultrasonic |
| 5 | Ultrasonic Sensor (+5V, A5, A4, GND) | HC-SR04 VCC, Trig, Echo, GND |
| 6 | Line Tracking (GND, +5V, 10, 4, 2) | the line module: right, middle, left |
| 7 | Bluetooth (UART) | the Bluetooth module, unplugged for this sample |
| 8 | L298N motor ports | the four motors, two per side |

Short check, battery off and USB out: meter on continuity from the shield's Vin to GND. A short chirp while the capacitors charge is fine; a steady beep is a short: find it first.

## Building, Uploading, Running

From the repo root, with the Bluetooth module out and the car on its box. Opening the port for `vnelab-log` resets the Uno, so the log starts with the 3 s wait.

```bash
arduino-cli compile --fqbn arduino:avr:uno --warnings all --library samples/01_arduino/libraries/vnelab samples/01_arduino/10_smart_car
arduino-cli board list
arduino-cli upload -p <port> --fqbn arduino:avr:uno samples/01_arduino/10_smart_car
uv run --extra hardware vnelab-log <port> --seconds 60 --out samples/01_arduino/10_smart_car/data/run.csv
uv run --extra plot vnelab-plot samples/01_arduino/10_smart_car/data/run.csv --channels ph,l,r --save run.png
```

## Step 1 - Bring-up

The car spins each side alone, forward and then in reverse, then both sides together, then brakes, and repeats. The wheels stay off until every direction is right.

### What This Step Shows

1. **The shield fixes the pin map**: the car's pins come from the shield's ports, so they get their own map, `car_pins`. The bench map `pins` stays for the breadboard; on the car its `motorPinsBegin()` would drive D10, which is a line-sensor output there.
2. **Two channels, four motors**: each L298N channel drives the two motors on one side in parallel. The voltage is the same for both, so their currents add.
3. **Forward is set in code**: the right motors are mounted mirrored, so their forward is IN3 low and IN4 high. The sketch builds the right side as `HBridgeMotor(kEnb, kIn4, kIn3)`, so the swap is one line of code, not a rewire.
4. **RESET is the start, the switch is the stop**: there is no free interrupt pin for an estop and no room on the car for a button. Switching on or pressing RESET is the deliberate start. The motors stay released for 3 s, with the lamp on the stop pattern, so there is time to step back.
5. **Physical AI step**: every robot is brought up this way: write down its map and power path, move each actuator alone in a safe pose, and measure the numbers. The SO-101 gets the same in `04_follower/03_diagnostics`.

### Expected Output

After RESET the D13 lamp blinks at 5 Hz for 3 s and nothing moves. Then the cycle repeats every 11 s, with the lamp at 1 Hz: left forward 2 s, left reverse 2 s, right forward 2 s, right reverse 2 s, both forward 2 s, then both brake 1 s. Forward means the top of the wheel moves toward the front of the car. Each duty ramps 8 counts a tick to 150, and a reversal ramps down through 0 first. Each telemetry line carries `t_ms`, the phase `ph` and the signed duties `l` and `r`. A predicted line (the real lines and the compile size line go here after the first run):

```
t_ms:3400,ph:1,l:150,r:0
```

### Try It

1. **Which way is forward.** Before the first run, predict from Figure 1 which way each side turns in `ph` 1 and 3. Watch. If a side turns backward, swap its two IN pins where the sketch builds that `HBridgeMotor`, and nowhere else.
2. **Map the four ports.** With the battery off, unplug one motor port, then switch on and press RESET: which motor stays still? Predict two ports per channel. Write the map in [`hardware/bom.md`](../../../hardware/bom.md).
3. **Where the volts go.** Measure the pack at rest (`ph` 0), the pack during `ph` 5, and one motor port during `ph` 5. The meter averages the PWM, so predict that the port reads about 150/255 x (pack - bridge drop). Then set the duty to 255 for one run: the difference between pack and port is now the bridge drop. Write the three numbers in `hardware/bom.md`.

### Key Concepts

#### Arduino

- **A pin map per robot**: `vne::lab::car_pins` sits beside `vne::lab::pins` with the same contract (`motorPinsBegin()` first in `setup()`, `motorPinsLow()` drops the enables first) and different numbers. `HBridgeMotor`, `RangeSensor` and `StatusLamp` take their pins as arguments, so they run on both.
- **Why these pins**: both enables are on Timer0 (D5, D6, 976.6 Hz, shared with `millis()`). The Servo library takes Timer1, so D9 and D10 lose PWM, and the shield uses them only as a direction pin and a sensor input. ELEGOO's IR library takes Timer2 (D3, D11), which carry only a servo signal and a direction pin. Every PWM output sits on a timer that nothing else needs.
- **D0 and D1 are the USB serial**: whatever drives D0 talks over the USB chip.
- **Arm delay**: phase 0 holds every motor released for 3 s, and `StatusLamp` shows the stop pattern until motion is allowed.

#### Circuit 101

- **Two Li-ion cells in series**: 4.2 V full, 3.7 V nominal, about 3.0 V empty per cell, so 8.4, 7.4 and 6.0 V for the pack. Running it flat shortens its life.
- **Vin and the regulator**: the Uno makes its 5 V from Vin with a linear regulator, which wants about 7 V in. A tired pack under motor load dips below that, and the Uno resets.
- **Bridge drop**: the L298N has two bipolar transistors in the current path. The datasheet's total is 1.8 V typical at 1 A (3.2 V max); with the wheels off the current is low, so expect less.
- **Parallel motors**: same voltage, currents add. A long stall of both motors on one side can pass the L298N's 2 A per channel.

### Code Structure

- `10_smart_car.ino` (written in step 1): the phase cycle (`enum class Phase`, whose numbers are `ph`), the arm delay, and a small `driveSigned(motor, pwm)` helper: forward above 0, reverse below, release at 0. In step 2 the helper graduates as `HBridgeMotor::drive()`, because the drive needs it too.
- `car_pin_map.h` and `car_pin_map.cpp` in [`libraries/vnelab/src/arduino/`](../libraries/vnelab/src/arduino/), modelled on [`pin_map.h`](../libraries/vnelab/src/arduino/pin_map.h), included from `vnelab.h`. They hold `namespace vne::lab::car_pins` with `kEna`, `kEnb`, `kIn1` to `kIn4`, `kPanServo`, `kTrigger`, `kEcho`, `kLineLeft`, `kLineMiddle`, `kLineRight`, `kIrReceiver`, `kLamp`, `kMotorPins[]` (enables first), `motorPinsBegin()` and `motorPinsLow()`.
- `tests/cpp/arduino/car_pin_map_test.cpp`, modelled on [`pin_map_test.cpp`](../../../tests/cpp/arduino/pin_map_test.cpp) with `fake::mode()` and `fake::level()`. It checks that after `motorPinsBegin()` every motor pin is an output and low, that the enables come first, and that no line-sensor pin, `kEcho`, D0 or D1 is ever an output. It needs one line in each CMakeLists.
- `libraries/vnelab/examples/car_pin_map/car_pin_map.ino`: the smallest use (pins safe, lamp heartbeat). In step 2 the wheel cycle moves there and stays as the car's wheel check.
- Reused unchanged: `HBridgeMotor` (two), `rampToward`, `RateLoop` at 50 Hz, `StatusLamp` on D13, `TelemetryLine`.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| Upload fails with `not in sync` or a timeout | The Bluetooth module is still on D0, D1. Unplug it. |
| The lamp blinks but no wheel turns | The battery switch is off or the pack is flat: USB runs the Uno but not the motors. |
| One side turns backward | Mirrored mount. Swap that side's IN pins in the sketch. |
| The Uno resets when the motors start | The pack is low and Vin dips under what the regulator needs. Charge it. |

## Where This Goes

Step 2 turns the cycle into a (v, w) drive: two numbers in, two signed wheel duties out. [`02_raspberry_pi/04_pi_drives_car`](../../02_raspberry_pi/04_pi_drives_car/README.md) later sends those two numbers from the Pi.

Next: step 2 on its own branch, then [`11_two_joint_arm`](../11_two_joint_arm/README.md).
