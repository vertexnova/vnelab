# 10 - Smart Car

The assembled ELEGOO Smart Robot Car V3.0 Plus, grown from a car that only spins each wheel into a robot that follows a line and stops for obstacles. One sketch grows over four steps, one branch each, and every step adds one tested `vnelab` module.

## Steps

| Step | Branch | What it adds | Library module | Physical AI | State |
|---|---|---|---|---|---|
| 1 Bring-up | `VNE_LAB_EXAMPLE_SMART_CAR_KIT` | shield pin map, power path, each side alone with the wheels off | `car_pins` | how every robot starts | docs merged; the code lands with step 2 |
| 2 Drive | `VNE_LAB_EXAMPLE_SMART_CAR_DRIVE` | (v, w) to wheel duties, deadband, five scripted scenarios, measured speed and turn rate | `mixDiffDrive`, `HBridgeMotor::drive` | (v, w) is the action space of every later policy | this step |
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
| **On the floor** (step 2 on): a clear area about 2 x 2 m, away from stairs and table edges | A scenario runs once and then holds still, and `x` in the Serial Monitor stops it (`1` to `5` start one), but a wrong sign or duty still drives the car into whatever is near. Switch off to stop it at any point. |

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
uv run --extra plot vnelab-plot samples/01_arduino/10_smart_car/data/run.csv --channels sg,l,r --save run.png
```

## Step 1 - Bring-up

The car spins each side alone, forward and then in reverse, then both sides forward and in reverse, then brakes, and repeats. The wheels stay off until every direction is right. The cycle is the `car_pin_map` library example, the car's wheel check, so it can be uploaded again whenever a motor or cable changes:

```bash
arduino-cli compile --fqbn arduino:avr:uno --warnings all --library samples/01_arduino/libraries/vnelab samples/01_arduino/libraries/vnelab/examples/car_pin_map
arduino-cli upload -p <port> --fqbn arduino:avr:uno samples/01_arduino/libraries/vnelab/examples/car_pin_map
```

### What This Step Shows

1. **The shield fixes the pin map**: the car's pins come from the shield's ports, so they get their own map, `car_pins`. The bench map `pins` stays for the breadboard; on the car its `motorPinsBegin()` would drive D10, which is a line-sensor output there.
2. **Two channels, four motors**: each L298N channel drives the two motors on one side in parallel. The voltage is the same for both, so their currents add.
3. **Forward is set in code**: the right motors are mounted mirrored, so their forward is IN3 low and IN4 high. The sketch builds the right side as `HBridgeMotor(kEnb, kIn4, kIn3)`, so the swap is one line of code, not a rewire.
4. **RESET is the start, the switch is the stop**: there is no free interrupt pin for an estop and no room on the car for a button. Switching on or pressing RESET is the deliberate start. The motors stay released for 3 s, with the lamp on the stop pattern, so there is time to step back.
5. **Physical AI step**: every robot is brought up this way: write down its map and power path, move each actuator alone in a safe pose, and measure the numbers. The SO-101 gets the same in `04_follower/03_diagnostics`.

### Expected Output

After RESET the D13 lamp blinks at 5 Hz for 3 s and nothing moves. Then the cycle repeats every 13 s, with the lamp at 1 Hz: left forward 2 s (`ph` 1), left reverse, right forward, right reverse, both forward, both reverse (`ph` 6), each 2 s, then both brake 1 s (`ph` 7). Forward means the top of the wheel moves toward the front of the car. Each duty ramps 8 counts a tick to 150, and a reversal ramps down through 0 first. Each telemetry line carries `t_ms`, the phase `ph` and the signed duties `l` and `r`; watch them in the Serial Monitor at 115200. A predicted line (the real lines and the compile size line go here after the first run):

```
t_ms:3400,ph:1,l:150,r:0
```

### Try It

1. **Which way is forward.** Before the first run, predict from Figure 1 which way each side turns in `ph` 1 and 3. Watch. If a side turns backward, swap its two IN pins where the sketch builds that `HBridgeMotor`, and nowhere else.
2. **Four plugs, two channels.** Predict that the module joins its four motor plugs two per channel, so the two motors of a side always turn together. Check it with the battery off: unplug both motors of one side, set the meter to continuity, and touch the same pin of the two empty plugs. A beep (near 0 ohms) means the board joins them; one plug from each side should stay silent. Then plug back all but one motor, switch on and press RESET: in each phase, which wheel stays still? Write the map in [`hardware/bom.md`](../../../hardware/bom.md).
3. **Where the volts go.** Measure the pack at rest (`ph` 0), the pack during `ph` 5, and one motor port during `ph` 5. The meter averages the PWM, so predict that the port reads about 150/255 x (pack - bridge drop). Then set `kTestPwm` to 255 for one run: the difference between pack and port is now the bridge drop. Write the three numbers in `hardware/bom.md`.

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

- [`examples/car_pin_map/car_pin_map.ino`](../libraries/vnelab/examples/car_pin_map/car_pin_map.ino): the wheel check. The phase cycle (`enum class Phase`, whose numbers are `ph`, and `nextPhase()`), the arm delay, one signed duty per side through `rampToward()`, and `HBridgeMotor::drive()` from step 2. It replaces ELEGOO's Lesson 1 sketches: each side's rotation and forward-back are phases, and the speed sweep is the ramp.
- [`car_pin_map.h`](../libraries/vnelab/src/arduino/car_pin_map.h) and [`car_pin_map.cpp`](../libraries/vnelab/src/arduino/car_pin_map.cpp), modelled on [`pin_map.h`](../libraries/vnelab/src/arduino/pin_map.h) and included from `vnelab.h`. They hold `namespace vne::lab::car_pins` with `kEna`, `kEnb`, `kIn1` to `kIn4`, `kPanServo`, `kTrigger`, `kEcho`, `kLineLeft`, `kLineMiddle`, `kLineRight`, `kIrReceiver`, `kLamp`, `kMotorPins[]` (enables first), `motorPinsBegin()` and `motorPinsLow()`.
- [`car_pin_map_test.cpp`](../../../tests/cpp/arduino/car_pin_map_test.cpp), modelled on [`pin_map_test.cpp`](../../../tests/cpp/arduino/pin_map_test.cpp) with `fake::mode()` and `fake::level()`. It checks that after `motorPinsBegin()` every motor pin is an output and low, that the enables come first, that every function has its own pin, that no line-sensor pin, `kEcho`, `kIrReceiver`, D0 or D1 becomes an output, and that the bench map's `kMotorBIn1` is the car's `kLineRight`.
- Reused unchanged: `HBridgeMotor` (two), `rampToward`, `RateLoop` at 50 Hz, `StatusLamp` on D13, `TelemetryLine`.

## Step 2 - Drive

The car takes two numbers, forward speed `v` and turn rate `w`, each from -1 to 1, and turns them into two signed wheel duties. The twists come from five scripted scenarios, tables of (v, w, time) rows. Each starts with the 3 s wait and ends with the car held still:

| `sc` | Scenario | Rows after the wait | What it tests |
|---|---|---|---|
| 1 | square | forward 1 s at `v` 0.5, pause 0.5 s, spin left `kTurnMs` at `w` 0.5, pause, four times | open loop: does it close? |
| 2 | straight | forward 2 s at `v` 0.5, pause, reverse 2 s | both sides the same way; speed at 0.5 |
| 3 | spins | left 2 s at `w` 0.5, pause, right 2 s | the sides opposite; turn rate at 0.5 |
| 4 | arcs | `v` 0.8, `w` 0.5 for 4 s, pause, the mirror arc | scaling keeps the arc |
| 5 | steps | `v` 0.1, 0.2, 0.4, 0.7, 1.0, 1 s each | the deadband, duty to speed |

The square runs after every reset. In the Serial Monitor at 115200 (or `arduino-cli monitor -p <port> -c baudrate=115200`), `1` to `5` release both sides and start that scenario from its wait. `x` stops the car at once, with no ramp (so does any key other than a scenario's digit and the line ending).

### What This Step Shows

1. **(v, w) is a twist**: `v` drives forward, `w` turns, positive to the left (counter-clockwise seen from above). The pose (x, y, heading) is a 2D transform, and each tick composes a small motion onto it, as a camera integrates its own velocity: x += v cos(th) dt, y += v sin(th) dt, th += w dt. The turn radius is v / w.
2. **Mixing keeps the arc**: left = v - w, right = v + w. When one wheel would pass full, both are scaled down by the same factor, so their ratio, and the arc, stay as commanded. Clipping only the fast wheel would make the arc wider than asked.
3. **Deadband**: below some duty a wheel does not turn, because the gearbox's static friction and the bridge drop take the voltage. `dutyFromCommand()` lifts every non-zero command above `min_duty`, so a small `v` still moves the car. The floor needs more than the box.
4. **Open loop drifts**: the car has no wheel encoders. Equal duties are not equal speeds: two motors never match, the pack sags, and four fixed wheels scrub sideways in every turn. A timed square never closes, and that gap is the case for feedback (step 4).
5. **Physical AI step**: (v, w) in [-1, 1] is the action space of every later policy on this car, teleop and behavior cloning included, like a Box action in Gymnasium. The firmware owns mixing, deadband and ramp, so a policy never sees a duty. The measured speed and turn rate convert the action to m/s and rad/s for a sim twin.

### Expected Output

The lamp blinks at 5 Hz whenever the wheels are commanded still (the wait, the pauses, the end) and at 1 Hz while they are told to move. Telemetry: `t_ms`, the scenario `sc` (0 when none runs), its row `sg` (0 is the wait), `v`, `w`, and the signed duties `l` and `r`. With `kMinDuty` 60, 0.5 maps to 60 + 0.5 x 195 = 157.5, rounded to 158; the ramp gets there in 20 ticks, 0.4 s. The predicted lines were `t_ms:3400` with `l:158,r:158` in row 1, and `t_ms:4900` with `l:-158` in row 3. The first upload, on the box with the wheels off, logged:

```
Sketch uses 7104 bytes (22%) of program storage space. Maximum is 32256 bytes.
Global variables use 626 bytes (30%) of dynamic memory, leaving 1422 bytes for local variables. Maximum is 2048 bytes.
t_ms:3399,sc:1,sg:1,v:0.50,w:0.00,l:158,r:158
t_ms:4899,sc:1,sg:3,v:0.00,w:0.50,l:-158,r:158
```

Typing `3` started the spins (`sc:3,sg:0` for 3 s, then `sg:1` ramping to `l:-158,r:158`), and typing `x` gave `sc:0,sg:0,l:0,r:0` on the next tick. These lines are the firmware's commands, not wheel speeds: the car has no encoders.

For the logged run: on the box with USB in, switch on and let the square end (lamp at 5 Hz). Move the car to the floor with the cable laid out behind it, then start `vnelab-log`. Opening the port resets the Uno, so the wait and the square start fresh. Measured car numbers, filled in after Try It: floor `kMinDuty` ___, speed ___ m/s at `v` 0.5, turn rate ___ rad/s at `w` 0.5.

### Try It

1. **Deadband.** On the box, set `kMinDuty` to 0 and run `sc` 5: the steps are then duties 26, 51, 102, 179 and 255. Predict the step at which each side starts to turn, and write down its duty. Set `kMinDuty` a little above the larger of the two and run again: now every step turns, the first at the new `kMinDuty`. Repeat on the floor and keep the floor value.
2. **Scale, not clip.** With the floor `kMinDuty` from Try It 1, run `sc` 4 on the floor and measure the circle's diameter (lengthen the row if 4 s is less than a full circle). Then make `mixDiffDrive()` clip the fast wheel to 1 instead of dividing both, and run again. The radius goes as (right + left) / (right - left). If wheel speed follows the command, which holds when `kMinDuty` matches the real deadband, that is 1.23 / 0.77 = 1.6 scaled and 1.3 / 0.7 = 1.86 clipped: predict the clipped circle about 16 percent larger. If speed followed the duty instead (105 and 255 scaled, 119 and 255 clipped), the ratios are 360 / 150 = 2.4 and 374 / 136 = 2.75, about 15 percent. Wheel slip changes both radii, so compare the two runs, not the formula.
3. **Speeds and the square.** Run `sc` 2 on the floor and measure how far the forward row goes: over its 2 s, less a little for the ramp, that is the speed at `v` 0.5. Run `sc` 3 and mark the heading before and after the left spin: the angle over 2 s is the turn rate at `w` 0.5. Set `kTurnMs` to 90 degrees (pi / 2 rad) over that rate. Run the square three times without touching the car, and measure how far it ends from where it started. Explain the gap.

### Key Concepts

#### Arduino

- **Floats on an 8-bit chip**: the Uno has no floating-point unit, so avr-gcc does float math in software, a few to a few tens of microseconds per operation. A handful per 20 ms tick is nothing. `core/diff_drive` stays plain C++11 and is tested on the host.
- **Signed duty**: one `int` carries direction and size. `HBridgeMotor::drive()` maps it onto the bridge table and clamps at 255: `analogWrite()` keeps only the low 8 bits, so 300 would come out as 44.
- **Ramp the signed duty**: `DiffDrive` ramps each side with `rampToward()` and holds exactly 0 for one tick when the sign flips, where `drive()` releases the side, so the direction pins never flip under a duty.
- **A script is a table**: rows of (v, w, ms) in a `const` array, one per scenario. It is an open-loop policy indexed by time: the first policy this car runs.
- **Const tables live in RAM**: avr-gcc copies a `const` global array into RAM at startup, because flash needs other instructions to read. The five scripts take 34 rows x 10 bytes = 340 of the 2048 bytes. `PROGMEM` would keep them in flash, at the cost of copying each row out with `memcpy_P()`.
- **Keys without waiting**: `Serial.available()` and `Serial.read()` return at once, so reading keys fits in the 20 ms tick. A stop key releases both sides on that tick, with no ramp.

#### Circuit 101

- **Duty to speed**: above the deadband, wheel speed roughly follows the average motor voltage, duty / 255 x (pack - bridge drop).
- **Battery sag**: the same duty is slower on a tired pack, one more reason open loop drifts.
- **Static friction**: starting a wheel takes more duty than keeping it turning. The deadband is the starting value.
- **Skid steering**: in a turn the four fixed wheels slide sideways, so a spin draws more current than a straight run, and the floor decides how far the car actually turns.

### Code Structure

- [`10_smart_car.ino`](10_smart_car.ino): the sample sketch from this step on. It holds the five scripts (`struct Segment { float v; float w; uint16_t ms; };`, one `const` table each whose first row is the wait, indexed by `struct Scenario`), `kMinDuty`, `kMaxDuty` (255), `kTurnMs` and `kStartScenario`. Each tick runs `readKeys()`, then `ScriptPlayer::update()` gives the row's twist and `DiffDrive::update()` turns it into two ramped duties for `drive()`. The right side is `HBridgeMotor(kEnb, kIn4, kIn3)` unless the wheel check says otherwise.
- [`diff_drive.h`](../libraries/vnelab/src/core/diff_drive.h) and [`diff_drive.cpp`](../libraries/vnelab/src/core/diff_drive.cpp) in `core/`: two functions, `Twist`, `WheelDuty` and the `DiffDrive` class, no Arduino. A twist or command that is not a number counts as 0, so a bad command stops the wheel.
- [`script_player.h`](../libraries/vnelab/src/core/script_player.h) in `core/`: `Segment` and `ScriptPlayer`, which holds each row for its time on a fixed grid and ends still after the last row. The scenario tables stay in the sketch.

  ```cpp
  struct WheelCommand { float left; float right; };  // each -1 to 1, positive forward
  WheelCommand mixDiffDrive(float v, float w) noexcept;  // v, w clamped to -1..1, then scaled to fit
  int dutyFromCommand(float u, int min_duty, int max_duty) noexcept;  // 0 stays 0, else min to max, signed
  ```

- `HBridgeMotor::drive(int signed_pwm)` in [`hbridge_motor.h`](../libraries/vnelab/src/arduino/hbridge_motor.h) (written with the wheel check): forward above 0, reverse below, release at 0, clamped to 255.
- [`diff_drive_test.cpp`](../../../tests/cpp/core/diff_drive_test.cpp) covers:
  - straight (0.5, 0) gives (0.5, 0.5), a spin (0, 0.5) gives (-0.5, 0.5), and positive `w` turns left;
  - (0.8, 0.5) gives (0.231, 1.0) with the ratio kept, (2, 0) gives (1, 1), and no wheel passes 1 anywhere on a grid;
  - duties 0 -> 0, 1 -> 255, -1 -> -255 and 0.5 -> 158 (rounded), and 0.2 -> 51 with no deadband;
  - 0.01 -> 62, never below `min_duty`, and 1.5 -> 255;
  - a twist or command that is not a number gives a still wheel.
- The `drive()` cases in [`hbridge_motor_test.cpp`](../../../tests/cpp/arduino/hbridge_motor_test.cpp) check that a positive duty goes forward, a negative one reverses with the positive duty, `drive(0)` releases, and 300 or -300 gives 255.
- [`examples/diff_drive/diff_drive.ino`](../libraries/vnelab/examples/diff_drive/diff_drive.ino): no motors. After a reset it prints one line per twist: (v, w), the wheel commands and the duties.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| Upload fails with `not in sync` or a timeout | The Bluetooth module is still on D0, D1. Unplug it. |
| The lamp blinks but no wheel turns | The battery switch is off or the pack is flat: USB runs the Uno but not the motors. |
| One side turns backward | Mirrored mount. Swap that side's IN pins in the sketch. |
| The Uno resets when the motors start | The pack is low and Vin dips under what the regulator needs. Charge it. |
| A wheel hums but does not turn at small `v` | `kMinDuty` is below the deadband. Raise it (step 2, Try It 1). |
| Typing a digit does nothing | The monitor is not at 115200, or another program (`vnelab-log`) holds the port. |
| The car curves on a straight row | The two sides never match in open loop. Measure the curve; step 4 closes a loop around it. |

## Where This Goes

Step 3 puts the ultrasonic guard between the scenario and the mixer, so a forward `v` stops short of a wall. [`02_raspberry_pi/04_pi_drives_car`](../../02_raspberry_pi/04_pi_drives_car/README.md) later sends the same two numbers from the Pi.

Next: step 3 on its own branch, then [`11_two_joint_arm`](../11_two_joint_arm/README.md).
