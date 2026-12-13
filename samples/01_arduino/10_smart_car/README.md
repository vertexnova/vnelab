# 10 - Smart Car

The assembled ELEGOO Smart Robot Car V3.0 Plus, grown from a car that only spins each wheel into a robot that follows a line and stops for obstacles. One sketch grows over four steps, one branch each, and every step adds one tested `vnelab` module.

## Steps

| Step | Branch | What it adds | Library module | Physical AI | State |
|---|---|---|---|---|---|
| 1 Bring-up | `VNE_LAB_EXAMPLE_SMART_CAR_KIT` | shield pin map, power path, each side alone with the wheels off | `car_pins` | how every robot starts | merged |
| 2 Drive | `VNE_LAB_EXAMPLE_SMART_CAR_DRIVE` | (v, w) to wheel duties, deadband, five scripted scenarios | `mixDiffDrive`, `DiffDrive`, `ScriptPlayer`, `HBridgeMotor::drive` | (v, w) is the action space of every later policy | merged; speeds and deadband still to measure |
| 3 Obstacle stop | `VNE_LAB_EXAMPLE_SMART_CAR_STOP` | the IR remote, free and guarded driving, the mode state machine, stopping distance, avoid mode | `CarModeMachine`, `Deadman`, `NecDecoder`, `IrReceiver`, `ObstacleGuard`, `AvoidBehavior` | the layer no policy can override | this branch: code and host tests done, not yet run on the car |
| 4 Line follow | the same branch | line position from 3 sensors, P and PD control, tuning | `linePosition`, `LineFollower`, `Pid`, `LineSensors` | the first hand-written policy | this branch: code and host tests done, not yet run on the car |

Steps 3 and 4 share one branch because the remote needed both to be useful, so the car can be driven by hand, by the guard and by its two autonomous modes from the same sketch. What has run on the car is marked in each Expected Output.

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
| **On the floor** (step 2 on): a clear area about 2 x 2 m, away from stairs and table edges | A scenario runs once and then holds still, and OK, 0 or `x` stops it (`3` to `7` start one; `1` and `2` start line follow and avoid, see [Driving the car](#driving-the-car)), but a wrong sign or duty still drives the car into whatever is near. Switch off to stop it at any point. |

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

From the repo root, with the Bluetooth module out and the car on its box. Opening the port for `vnelab-log` resets the Uno, so the log starts idle: press a key after it opens.

```bash
arduino-cli compile --fqbn arduino:avr:uno --warnings all --library samples/01_arduino/libraries/vnelab samples/01_arduino/10_smart_car
arduino-cli board list
arduino-cli upload -p <port> --fqbn arduino:avr:uno samples/01_arduino/10_smart_car
uv run --extra hardware vnelab-log <port> --seconds 60 --out samples/01_arduino/10_smart_car/data/run.csv
uv run --extra plot vnelab-plot samples/01_arduino/10_smart_car/data/run.csv --channels v,w,l,r --save run.png
```

## Driving the car

After every reset the car is idle: the motors are released and nothing moves until a key says so. Drive it with the ELEGOO remote, or with the same keys in the Serial Monitor at 115200 (`arduino-cli monitor -p <port> -c baudrate=115200`). A stop wins over everything, including an arrow still held on the remote.

| Command | Remote | Serial key |
|---|---|---|
| Drive while held: forward, back, left, right | up, down, left, right | `w`, `s`, `a`, `d` |
| Stop: idle, motors released | OK or 0 | `x`, `0` or space |
| Manual driving: guarded (the default) or free | 9 | `9` |
| Manual speed level, 0.3 to 1.0 | `*` slower, `#` faster | `-`, `+` |
| Line follow | 1 | `1` |
| Obstacle avoid | 2 | `2` |
| Test scenarios 1 to 5 (square, straight, spins, arcs, steps) | 3 to 7 | `3` to `7` |

Any other serial key stops the car, and a code from another remote is ignored. The remote's codes are in [`remote_keys.h`](remote_keys.h) and can be read from your own remote with the [`ir_receiver`](../libraries/vnelab/examples/ir_receiver/ir_receiver.ino) example.

| `md` | Mode | What moves the car | Limited by the guard | Ends |
|---|---|---|---|---|
| 0 | idle | nothing | - | - |
| 5 | guarded | a held arrow | yes | 0.3 s after the last repeat, or a stop |
| 4 | free | a held arrow | no | the same |
| 1 | line | `LineFollower`, after 3 s | yes | a stop, or 1 s off the line |
| 2 | avoid | `AvoidBehavior`, after 3 s | yes | a stop |
| 3 | script | a scenario, after 3 s | yes | its last row, or a stop |

An arrow takes over from any mode. Manual driving starts guarded after every reset. Pressing `9` switches guarded and free, and outside manual driving it only chooses the mode of the next arrow; the choice lasts until reset, so a stop does not undo it. In free mode no sensor limits the car, and you watch it. In guarded and script modes forward stops short of anything closer than 200 mm and is allowed again above 300 mm, turning and reversing always work, and with no echo (nothing in 2 m, or something that absorbs the sound) forward is capped at `v` 0.25. The car has no sensor behind it, so reversing is never checked.

```
 reset -> IDLE <--- OK / 0 / x, from every state
            |  arrow                  9
            +-----------> GUARDED <---------> FREE          (an arrow takes over from every state)
            |  1
            +-----------> LINE:   [arming 3 s] -> [on the line <-> searching] --off the line 1 s--> IDLE
            |  2
            +-----------> AVOID:  [arming 3 s] -> [settle -> cruise -> halt -> look R -> look L -> decide -> turn] (loops)
            |  3 .. 7
            +-----------> SCRIPT: [arming 3 s] -> [rows] -> last row -> IDLE
```

**Avoid mode** is a state machine of its own, `AvoidBehavior`, inside the AVOID mode. It cruises at `v` 0.4. A range under 350 mm stops the car, then the pan servo looks right, then left, waiting 0.7 s each time because the sensor's median of the last five pings needs that long to refill, and the car turns toward the side with more room. If both sides are under 350 mm it backs up first. After a turn it stands still for 0.7 s with the servo ahead, so it never drives on a stale reading. A side with no echo counts as far. A sideways reading never moves the car forward: after the servo has looked to a side, the guard holds forward until 7 pings have been taken with it ahead (two while it swings back, then the whole median window), about 0.4 s. That covers an arrow that takes over mid-look; avoid itself waits longer, in its turn and settle. The trigger (350 mm) is above the guard's stop range (200 mm), so the car looks before the guard has to catch it; the guard stays on underneath as the last line.

Telemetry: `t_ms`, `md` (the mode above), `arm` (1 while a mode waits to start), `st` (in line mode 1 while no sensor sees the line; in avoid mode the step 0 to 7; in script mode the row; otherwise 1 while the guard blocks forward), the twist `v` and `w` after the guard, `mm` (the range in millimetres, 0 for no reading), `ln` (the line sensors as a number: left 4, middle 2, right 1), `ir` (the last remote command byte, -1 for none) and the signed duties `l` and `r`. For a logged run, start `vnelab-log`, then press a key.

**Line follow mode** reads the three sensors of the ELEGOO line module, which pull their output LOW over a dark line, and turns them into a position from -1 (line far to the left) to +1 with five values: left alone -1, left and middle -0.5, middle 0, middle and right +0.5, right alone +1. A `Pid` on that position gives the turn rate, with the sign flipped so that a line on the left turns the car left, and the speed falls from 0.3 to 0.15 at the edge of the line. With no sensor on the line the car keeps turning toward the side it was last seen on, and after 1 s it stops and goes back to idle, so a car that has left the track does not wander off. Set the module up first with the [`line_sensors`](../libraries/vnelab/examples/line_sensors/line_sensors.ino) example: turn each trimmer until `l`, `m` and `r` read 1 over black tape (19 mm electrical tape on a light floor works) and 0 over the floor, with the module 1 to 2 cm above it.

## Step 1 - Bring-up

The car spins each side alone, forward and then in reverse, then both sides forward and in reverse, then brakes, and repeats. The wheels stay off until every direction is right. The cycle is the `car_pin_map` library example, the car's wheel check, so it can be uploaded again whenever a motor or cable changes:

```bash
arduino-cli compile --fqbn arduino:avr:uno --warnings all --library samples/01_arduino/libraries/vnelab samples/01_arduino/libraries/vnelab/examples/car_pin_map
arduino-cli upload -p <port> --fqbn arduino:avr:uno samples/01_arduino/libraries/vnelab/examples/car_pin_map
```

### What This Step Shows

1. **The shield fixes the pin map**: the car's pins come from the shield's ports, so they get their own map, `car_pins`. The bench map `pins` stays for the breadboard; on the car its `motorPinsBegin()` would drive D10, which is a line-sensor output there.
2. **Two channels, four motors**: each L298N channel drives the two motors on one side in parallel. The voltage is the same for both, so their currents add.
3. **Forward and the sides are set in code**: which channel drives which side, and which IN pin is forward, depend on how the motor leads were plugged in. On our car channel B drives the left wheels and channel A the right, the other way round from ELEGOO's docs, and forward is IN3 high on the left and IN2 high on the right. The sketch builds them as `HBridgeMotor g_left(kEnb, kIn3, kIn4)` and `g_right(kEna, kIn2, kIn1)`, so a different car is fixed in two lines of code, not a rewire.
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
- **Why these pins**: both enables are on Timer0 (D5, D6, 976.6 Hz, shared with `millis()`). The Servo library takes Timer1, so D9 and D10 lose PWM, and the shield uses them only as a direction pin and a sensor input. ELEGOO's IR library takes Timer2 (D3, D11), which carry only a servo signal and a direction pin; ours does not, because the receiver on D12 is read with a pin-change interrupt (`IrReceiver`, group PCINT0), so Timer2 stays free. Every PWM output sits on a timer that nothing else needs.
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

The car takes two numbers, forward speed `v` and turn rate `w`, each from -1 to 1, and turns them into two signed wheel duties. A held arrow gives a twist at the manual speed level, and five scripted scenarios give tables of (v, w, time) rows. Each scenario waits 3 s with the motors released, runs once and ends with the car held still. The keys are in [Driving the car](#driving-the-car); the tables are in [`scripts.h`](scripts.h):

| Key | Scenario | Rows after the wait | What it tests |
|---|---|---|---|
| 3 | square | forward 1 s at `v` 0.5, pause 0.5 s, spin left `kTurnMs` at `w` 0.5, pause, four times | open loop: does it close? |
| 4 | straight | forward 2 s at `v` 0.5, pause, reverse 2 s | both sides the same way; speed at 0.5 |
| 5 | spins | left 2 s at `w` 0.5, pause, right 2 s | the sides opposite; turn rate at 0.5 |
| 6 | arcs | `v` 0.8, `w` 0.5 for 4 s, pause, the mirror arc | scaling keeps the arc |
| 7 | steps | `v` 0.1, 0.2, 0.4, 0.7, 1.0, 1 s each | the deadband, duty to speed |

A scenario is limited by the obstacle guard like any autonomous mode: it needs a wall or object between 300 mm and 2 m ahead, and with no echo it creeps at `v` 0.25. For a measurement that must not depend on the room, drive by hand in free mode.

### What This Step Shows

1. **(v, w) is a twist**: `v` drives forward, `w` turns, positive to the left (counter-clockwise seen from above). The pose (x, y, heading) is a 2D transform, and each tick composes a small motion onto it, as a camera integrates its own velocity: x += v cos(th) dt, y += v sin(th) dt, th += w dt. The turn radius is v / w.
2. **Mixing keeps the arc**: left = v - w, right = v + w. When one wheel would pass full, both are scaled down by the same factor, so their ratio, and the arc, stay as commanded. Clipping only the fast wheel would make the arc wider than asked.
3. **Deadband**: below some duty a wheel does not turn, because the gearbox's static friction and the bridge drop take the voltage. `dutyFromCommand()` lifts every non-zero command above `min_duty`, so a small `v` still moves the car. The floor needs more than the box.
4. **Open loop drifts**: the car has no wheel encoders. Equal duties are not equal speeds: two motors never match, the pack sags, and four fixed wheels scrub sideways in every turn. A timed square never closes, and that gap is the case for feedback (step 4).
5. **Physical AI step**: (v, w) in [-1, 1] is the action space of every later policy on this car, teleop and behavior cloning included, like a Box action in Gymnasium. The firmware owns mixing, deadband and ramp, so a policy never sees a duty. The measured speed and turn rate convert the action to m/s and rad/s for a sim twin.

### Expected Output

The lamp blinks at 5 Hz whenever the wheels are commanded still (idle, the wait, the pauses, blocked) and at 1 Hz while they are told to move. With `kMinDuty` 60, 0.5 maps to 60 + 0.5 x 195 = 157.5, rounded to 158; the ramp gets there in 20 ticks, 0.4 s. At the manual level 0.4 an arrow gives 60 + 0.4 x 195 = 138. Predicted lines (the real ones and the compile size line go here after the first run of this version):

```
t_ms:9000,md:5,arm:0,st:0,v:0.40,w:0.00,mm:1210,ir:70,l:138,r:138
t_ms:12000,md:3,arm:1,st:0,v:0.00,w:0.00,mm:1210,ir:13,l:0,r:0
t_ms:15040,md:3,arm:0,st:0,v:0.50,w:0.00,mm:1210,ir:13,l:158,r:158
```

The first is the up arrow held in guarded mode, the default, with nothing closer than 300 mm (`ir:70` is 0x46), the others the square after key 3 (`ir:13` is 0x0D): arming for 3 s, then row 0. These lines are the firmware's commands, not wheel speeds: the car has no encoders. Measured car numbers, filled in after Try It: floor `kMinDuty` ___, speed ___ m/s at `v` 0.5, turn rate ___ rad/s at `w` 0.5.

### Try It

1. **Deadband.** On the box, set `kMinDuty` to 0 and run scenario 5 (key 7): the steps are then duties 26, 51, 102, 179 and 255. Predict the step at which each side starts to turn, and write down its duty. Set `kMinDuty` a little above the larger of the two and run again: now every step turns, the first at the new `kMinDuty`. Repeat on the floor and keep the floor value.
2. **Scale, not clip.** With the floor `kMinDuty` from Try It 1, run scenario 4 (key 6) on the floor and measure the circle's diameter (lengthen the row if 4 s is less than a full circle). Then make `mixDiffDrive()` clip the fast wheel to 1 instead of dividing both, and run again. The radius goes as (right + left) / (right - left). If wheel speed follows the command, which holds when `kMinDuty` matches the real deadband, that is 1.23 / 0.77 = 1.6 scaled and 1.3 / 0.7 = 1.86 clipped: predict the clipped circle about 16 percent larger. If speed followed the duty instead (105 and 255 scaled, 119 and 255 clipped), the ratios are 360 / 150 = 2.4 and 374 / 136 = 2.75, about 15 percent. Wheel slip changes both radii, so compare the two runs, not the formula.
3. **Speeds and the square.** Run scenario 2 (key 4) on the floor and measure how far the forward row goes: over its 2 s, less a little for the ramp, that is the speed at `v` 0.5. Run scenario 3 (key 5) and mark the heading before and after the left spin: the angle over 2 s is the turn rate at `w` 0.5. Set `kTurnMs` to 90 degrees (pi / 2 rad) over that rate. Run the square (key 3) three times without touching the car, and measure how far it ends from where it started. Explain the gap.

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

- [`10_smart_car.ino`](10_smart_car.ino): the sample sketch. Each tick reads keys (`readKeys()`, which feeds `CarModeMachine`), takes the mode's twist, limits it with `ObstacleGuard` unless the mode is free, and `DiffDrive::update()` turns it into two ramped duties for `drive()`. `enterMode()` holds the entry actions of every transition: release both sides, clear the deadman, the guard and the script. It holds `kMinDuty`, `kMaxDuty` (255), the guard's 200 / 300 mm and the ping timing. The sides are `g_left(kEnb, kIn3, kIn4)` and `g_right(kEna, kIn2, kIn1)`, as measured on our car (step 1, item 3).
- [`scripts.h`](scripts.h): the five scenario tables and `kTurnMs`. [`remote_keys.h`](remote_keys.h): the remote's command bytes and the serial keys, as data about this car.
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

## Step 3 - Obstacle Stop

The car stops for what is in front of it, in every mode but the one where you watch it yourself. A guard limits forward speed by the range ahead, a deadman ends a held arrow 0.3 s after the last repeat, and an avoid mode uses the pan servo to find a way round. Keys and modes are in [Driving the car](#driving-the-car).

### What This Step Shows

1. **Stopping distance is time x speed plus braking**: a range reading is old by the time the car acts on it. The median of five pings lags two pings (120 ms), a tick adds up to 20 ms, and the ramp takes 0.4 s to bring the duty from 158 to 0, during which the car still rolls. At a speed `s` m/s that is about `s` x 0.14 s + `s` x 0.2 s = 0.34 `s`, so 10 cm at 0.3 m/s; the guard's 200 mm must be more than that. These are predictions to measure, because the car's speed is not measured yet.
2. **Hysteresis**: forward blocks below 200 mm and clears only above 300 mm, so a reading that wobbles around one distance cannot make the car stutter.
3. **No echo is not clear**: the sensor reads nothing for a distant wall, for a surface that deflects the sound (a slanted one, a soft one) and for an object closer than 2 cm. The guard cannot tell these from open space, so with no echo forward is capped at a creep. A block survives a short loss of echo, and 0.5 s of no echo in a row releases it to the creep: on our bench a hand at 159 mm blocked forward, the open room then read no echo, and before the release the car sat still in avoid mode for good. The next echo under 200 mm blocks again at once.
4. **The guard checks one direction**: it limits forward `v` only, so a blocked car can still turn and back away, and reverse is never checked: the car has no sensor behind it.
5. **A state machine inside a state machine**: the top level, `CarModeMachine`, chooses the mode; `AvoidBehavior` steps through settle, cruise, halt, look right, look left, decide, back up and turn. Every transition runs one function, `enterMode()`, that releases both sides first, so a mode never inherits the last one's motion, and a stop is never undone by a held arrow.
6. **Physical AI step**: the guard is the layer that no policy can override. A script, the avoid mode, the line follower and later a learned policy all pass through it, and only a human in free mode can skip it, on purpose. The same split, a policy above a safety filter that clips its action, is how a learned policy is run on a real robot.

### Expected Output

The first run is on the box, wheels off. There the guard has stopped the wheels at a hand and avoid mode has run its steps; the lines below are still predictions. For a hand held 150 mm in front of the sensor in guarded mode (the default) with the up arrow held (`ir:70`; the arrow's level is 0.4):

```
t_ms:21160,md:5,arm:0,st:0,v:0.40,w:0.00,mm:480,ln:0,ir:70,l:138,r:138
t_ms:21180,md:5,arm:0,st:1,v:0.00,w:0.00,mm:150,ln:0,ir:70,l:130,r:130
t_ms:21520,md:5,arm:0,st:1,v:0.00,w:0.00,mm:150,ln:0,ir:70,l:0,r:0
```

The twist drops to 0 on the tick the range falls under 200 mm, but the duty ramps down by 8 a tick, so the wheels take 17 more ticks (0.34 s) to stop; that is the braking part of the stopping distance. In avoid mode (key 2) with a wall ahead: 3 s of arming, 0.7 s settling, cruising at `v` 0.4 (duty 138), then below 350 mm `st` goes 1 (halt), 2 (look right, the servo turns when `kHasPanServo` is true), 3 (look left), 4, then 6 with `w` of 0.5 toward the larger side, then 7 and cruising again.

### Try It

1. **Stopping distance.** Wheels on, on the floor, 1 m from a wall with a box at its foot. In guarded mode (the default), drive the car at the wall by holding the up arrow at levels 0.4, 0.7 and 1.0 (`#`, `*`), and measure from the wall to the front of the car. Predict 0.34 `s` + the stop range, and compare. Then change `kGuardStopMm` so that the highest level stops 5 cm short of the wall.
2. **The band.** Hold a hand at 250 mm in front of the sensor while driving forward: it should not block (it was clear). Move it to 150 mm, then back to 250 mm: it stays blocked until 300 mm. Watch `st` and `mm`.
3. **No echo.** Aim the car at a slanted piece of cardboard, then at a cushion, and read `mm`. Which one gives 0? What does forward do then?
4. **Blind reverse.** In guarded mode reverse toward a wall. Does the car stop? Explain, and say what you would add to make it safe.
5. **Avoid.** Put two boxes ahead, one near on the left and one far on the right. Predict the turn direction from the look-right and look-left ranges in `mm`, then run key 2. Measure how many degrees the turn rotates the car and set `turn_ms` in `kAvoidConfig` so a turn is about 90 degrees.

### Key Concepts

#### Arduino

- **A pin-change interrupt, not a timer**: the IR receiver on D12 is read by a pin-change interrupt, one `ISR(PCINT0_vect)` in the sketch that calls `IrReceiver::onPinChange()`. It reads the pin and time-stamps each falling edge with `micros()`; `NecDecoder`, plain C++ with integers only, turns the times into codes. No timer is used, so the Servo library (Timer1) and the PWM pins are left alone.
- **A mailbox between the interrupt and the loop**: the interrupt writes one code into `volatile` fields; the loop copies it out with interrupts off, as `Estop` does, so it never reads half a code. A repeat does not replace a press still waiting.
- **NEC timing**: a falling edge to the next is 13.5 ms for the lead, 1.125 ms for a 0 and 2.25 ms for a 1, and 11.25 ms for a repeat. The decoder accepts 8 percent either way and starts again from any edge that fits nothing, so a glitch costs one code.
- **Hold-to-drive**: a held key sends a repeat about every 108 ms. The `Deadman` holds the twist 300 ms from the last one, so two lost repeats are not a stop and a released key is.
- **Ping rate**: the HC-SR04 needs about 60 ms between pings, so the sketch pings every third tick. `pulseIn()` waits for the echo, up to 12 ms here, inside the 20 ms tick.
- **A switch on an enum is a state machine**: no class per state, no virtual calls and no RAM for them. The transitions are in one `handle()` and one `update()`, and the tests walk each row.

#### Circuit 101

- **The IR receiver module**: a photodiode, an amplifier and a 38 kHz band-pass filter, so room light and sunlight do not trigger it. It idles HIGH and goes LOW while it sees the carrier, which is why the decoder times falling edges.
- **A beam, not a line**: the HC-SR04 sees a cone about 15 degrees either side. A thin chair leg between its edges, or a surface angled away, reflects nothing back.
- **The servo**: pulses of 900, 1500 and 2100 us put the pan servo about 60 degrees right, ahead and 60 degrees left. A servo that is pushed against its end stop draws its stall current and buzzes, so keep the pulses inside 700 to 2300 us.

### Code Structure

- [`10_smart_car.ino`](10_smart_car.ino): `readKeys()`, `enterMode()` and `loop()` as above.
- [`car_modes.h`](../libraries/vnelab/src/core/car_modes.h): `CarMode`, `CarCommand` and `CarModeMachine`, tested row by row in [`car_modes_test.cpp`](../../../tests/cpp/core/car_modes_test.cpp).
- [`obstacle_guard.h`](../libraries/vnelab/src/core/obstacle_guard.h) and [`deadman.h`](../libraries/vnelab/src/core/deadman.h).
- [`avoid_behavior.h`](../libraries/vnelab/src/core/avoid_behavior.h): `AvoidConfig`, `Look` and `AvoidBehavior`; its test includes a randomized run that checks a forward twist only ever comes from cruise.
- [`nec_decoder.h`](../libraries/vnelab/src/core/nec_decoder.h) and [`ir_receiver.h`](../libraries/vnelab/src/arduino/ir_receiver.h); the host fake in [`tests/cpp/fake/`](../../../tests/cpp/fake/) gained the pin-change registers so the receiver can be tested.
- [`ir_receiver.ino`](../libraries/vnelab/examples/ir_receiver/ir_receiver.ino): prints every code a remote sends, to learn its buttons.

## Step 4 - Line Follow

Key 1: after 3 s the car follows a dark line on a light floor, and goes back to idle if it has been off the line for 1 s. It is the car's first hand-written policy: three sensors in, a twist out.

### What This Step Shows

1. **Three bits make five positions**: left alone, left and middle, middle, middle and right, right alone. A bang-bang follower (turn hard whichever sensor sees the line) weaves, because the signal jumps from one to the next; a proportional follower turns by how far off it is.
2. **P, I and D**: `kp` turns by the position, `kd` by how fast it is changing (a step of 0.5 in 20 ms is 25 a second, so `kd` is small), and `ki` is 0 because a steady offset is a curve, not a drift. The integral is clamped and the first derivative is skipped, so the controller cannot wind up or kick.
3. **Speed against gain**: the faster the car, the less distance a tick covers and the further off the line it is by the time it reacts, so a gain that follows at 0.3 weaves at 0.6. The speed falls from 0.3 to 0.15 at the edge of the line to give the turn time.
4. **Lost is a state**: with no sensor on the line the follower keeps turning toward the side it last saw, then stops and says so. A policy that has left its training distribution should stop, not wander.
5. **Physical AI step**: this is the first policy that closes a loop on a sensor. Behaviour cloning later replaces its body with a network that sees a camera image and gives the same twist; the guard below and the action it produces stay the same.

### Expected Output

Not yet run on the car. With the sensors set up by the `line_sensors` example, and the car centred on the tape, key 1 gives after the 3 s arming time, with `ln:2` (middle sensor only) and the speed at the 0.3 cruise (60 + 0.3 x 195 = 118):

```
t_ms:40580,md:1,arm:0,st:0,v:0.30,w:0.00,mm:480,ln:2,ir:22,l:119,r:119
t_ms:40600,md:1,arm:0,st:0,v:0.23,w:-0.40,mm:480,ln:3,ir:22,l:127,r:111
t_ms:41200,md:1,arm:0,st:0,v:0.23,w:-0.15,mm:480,ln:3,ir:22,l:133,r:75
```

The cruise duty is 60 + 0.3 x 195 = 118.5, rounded to 119. The second line is the line drifting to the right (`ln:3`, middle and right): the position is 0.5, so the speed falls to 0.225 and the turn is to the right (negative). On the tick of the step the derivative adds 0.01 x 0.5 / 0.02 = 0.25 to the 0.15 from `kp`, so `w` is -0.40 for one tick and then -0.15; the duties ramp 8 a tick toward 133 and 75. Off the line, `st` goes to 1 and after 1 s `md` goes to 0. These numbers come from the host code (`DiffDrive` and `LineFollower` run on a laptop), not from the car.

### Try It

1. **Set up the sensors.** Run `line_sensors`, put the car over tape and floor, and turn each trimmer until `l`, `m` and `r` read 1 over the tape and 0 over the floor. Write down the height of the module above the floor.
2. **Tune by hand.** On a loop of tape with two curves, start at the sketch's `kp` 0.3 and `kd` 0.01 and raise `kp` until the car follows the curves, then until it weaves, and keep a value a little below the weave. Then add `kd` in steps of 0.005 and see if the weave lessens.
3. **Speed against gain.** At the `kp` you kept, raise `cruise_v` from 0.3 in steps of 0.1 until it leaves a curve. Which gain brings it back, and how much does the speed gain?
4. **Lost.** Lift the car off the line and put it down 20 cm to the side. What happens in the first second, and after it? Where does `st` show it?

### Key Concepts

#### Arduino

- **A controller as a class**: `Pid` holds its integral and last error, and takes `dt` as an argument, so the same class works at any tick rate and is tested with exact numbers on the host.
- **Digital reads in one place**: `LineSensors` reads the three pins and hides the module's polarity, so the follower never sees a voltage level.
- **Sign conventions**: `w` is positive to the left, a line on the left is a negative position, so the turn is minus the Pid's output. One test pins the sign so a later change cannot flip it.

#### Circuit 101

- **Reflectance sensing**: an infrared LED shines on the floor and a phototransistor sees how much comes back; black tape returns little. A comparator on the module turns that into a bit against the trimmer's threshold, and lights its red LED when the bit is on.
- **Distance and ambient light**: the reading depends on the height above the floor and on the light in the room, so set the trimmers where the car will run.

### Code Structure

- [`line_follower.h`](../libraries/vnelab/src/core/line_follower.h) and [`pid.h`](../libraries/vnelab/src/core/pid.h), tested in [`line_follower_test.cpp`](../../../tests/cpp/core/line_follower_test.cpp) and [`pid_test.cpp`](../../../tests/cpp/core/pid_test.cpp).
- [`line_sensors.h`](../libraries/vnelab/src/arduino/line_sensors.h), tested against the fake core in [`line_sensors_test.cpp`](../../../tests/cpp/arduino/line_sensors_test.cpp).
- [`line_sensors.ino`](../libraries/vnelab/examples/line_sensors/line_sensors.ino): prints the three bits, to set the trimmers.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| Upload fails with `not in sync` or a timeout | The Bluetooth module is still on D0, D1. Unplug it. |
| The lamp blinks but no wheel turns | The battery switch is off or the pack is flat: USB runs the Uno but not the motors. |
| One side turns backward | Mirrored mount. Swap that side's IN pins in the sketch. |
| Up drives backward and down forward | Both sides are wired the other way. Swap the IN pins of both `HBridgeMotor` lines. |
| Up and down are right, but left and right turn the wrong way | The channels drive the other sides. Swap the pins of the `g_left` and `g_right` lines as a whole. |
| The Uno resets when the motors start | The pack is low and Vin dips under what the regulator needs. Charge it. |
| A wheel hums but does not turn at small `v` | `kMinDuty` is below the deadband. Raise it (step 2, Try It 1). |
| Typing a key does nothing | The monitor is not at 115200, or another program (`vnelab-log`) holds the port. |
| A remote button does nothing | The `ir` column shows the last code received. A different number means a different remote: read its codes with the `ir_receiver` example and edit `remote_keys.h`. If `ir` never changes, check the receiver's three wires and that the module faces the remote. |
| The pan servo buzzes but does not turn, or always points the same way | It is jammed or its gears are stripped. A stalled servo heats and puts noise on the 5 V the IR receiver uses. Set `kHasPanServo` to false: the servo gets no pulses, the sensor stays where it is set by hand (straight ahead), and avoid mode, blocked, backs up and turns right. Fit a new SG90, then set it back to true and calibrate `kPanAheadUs`. Our first one jammed and was replaced. |
| The remote works only close to the car | A weak signal reaches the receiver with pulses missing, and such a press cannot be decoded: on our bench about 1 press in 4 at a distance. Aim at the receiver from within about 50 cm; a fresh coin cell in the remote helps. Hold an arrow to drive: the first code must arrive whole, then its repeats keep the car moving. |
| Avoid mode never turns, or looks the wrong way | Check `kPanAheadUs` by eye: the sensor must look along the car when the servo is ahead. If right and left are swapped, swap `kPanRightUs` and `kPanLeftUs`. |
| Line mode stops after a second, or never turns | The sensors never see the line. Check `ln` in the telemetry over the tape: it should show 2 for the middle sensor alone and 7 over a wide mark. Adjust the trimmers, and the height of the module over the floor. |
| Line mode weaves, or leaves a curve | `kp` too high weaves and too low leaves the curve; `kd` too high shakes (the position moves in steps of 0.5). Tune `kp` first, at a low `kLineConfig` cruise speed. |
| A scenario or guarded driving crawls at 0.25 | No echo: nothing within 2 m, or a soft or slanted surface. The guard treats no echo as unknown, not clear. Drive by hand in free mode, or aim at a wall. |
| The car curves on a straight row | The two sides never match in open loop. Measure the curve; step 4 closes a loop around it. |

## Where This Goes

The twist is the car's action space, and the guard is the layer under it that no source of motion can skip. A script, the avoid mode, the line follower and a hand on the remote all produce a twist the same way. [`02_raspberry_pi/04_pi_drives_car`](../../02_raspberry_pi/04_pi_drives_car/README.md) later sends the same two numbers from the Pi, through the same `Deadman` rule as a host timeout, and `02_raspberry_pi/08_behavior_cloning` replaces the line follower with a learned policy that keeps the same action and the same guard below it.

Next: the Raspberry Pi track, [`02_raspberry_pi/00_os_ssh_uv`](../../02_raspberry_pi/00_os_ssh_uv/README.md).
