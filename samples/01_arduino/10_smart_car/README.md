# 10 - Smart Car

The assembled ELEGOO Smart Robot Car V3.0 Plus, grown from a car that only spins each wheel into a robot that follows a line and stops for obstacles. One sketch, four steps, and every step adds tested `vnelab` modules. This page is the whole car: safety, building, and how to drive it. Each step has its own page.

## Steps

| Step | What it adds | Library modules | Physical AI |
|---|---|---|---|
| [1 Bring-up](step1_bring_up.md) | shield pin map, power path, each side alone with the wheels off | `car_pins` | how every robot starts |
| [2 Drive](step2_drive.md) | (v, w) to wheel duties, deadband, five scripted scenarios | `mixDiffDrive`, `DiffDrive`, `ScriptPlayer`, `HBridgeMotor::drive` | (v, w) is the action space of every later policy |
| [3 Obstacle stop](step3_obstacle_stop.md) | the IR remote, free and guarded driving, the mode state machine, stopping distance, avoid mode | `CarModeMachine`, `Deadman`, `NecDecoder`, `IrReceiver`, `ObstacleGuard`, `AvoidBehavior` | the layer no policy can override |
| [4 Line follow](step4_line_follow.md) | line position from 3 sensors, P and PD control, tuning | `linePosition`, `LineFollower`, `Pid`, `LineSensors` | the first hand-written policy |

Read them in order. Each step's Expected Output says what has run on the car and what is still a prediction.

The kit's own lesson sketches (in the ELEGOO download) use the same pins. This sample keeps their pin numbers and nothing else: no `delay()` while a motor runs, no `String`, a fixed-rate loop.

## Circuit

![Power path and pin map](images/10_smart_car_power_pins.svg)
*Figure 1: The car as the shield wires it. The switched pack feeds the shield's Vin net, which powers the Uno through its regulator and the L298N through the L298N_POWER port. D5, D7, D8 drive channel A (the two left motors, in parallel); D6, D9, D11 drive channel B (the two right motors). Left and right are ELEGOO's labels; on our car the channels drive the other sides ([step 1](step1_bring_up.md), item 3). Every sensor has a fixed pin. A0 to A3 are free.*

## Hardware and Safety

- The assembled car, its charged 2 x 18650 pack, a USB A-B cable, a box to stand the car on, multimeter. The pin table is in the track README under [Car pins](../README.md#car-pins).
- Uploading replaces ELEGOO's firmware, so the phone app stops working. To get it back, upload `Main program/SmartCar_Core_20210127` from the kit download in the Arduino IDE. It needs the two libraries in `Main program/Copy Me First`: `IRremote` 2.0.1 (the version it was written for, older than the Library Manager's) and `Servo` 1.1.3. Copy them into the `libraries` folder of a separate sketchbook (for example the IDE's default `Documents/Arduino`), not `samples/01_arduino`, where the old `Servo` would replace the IDE's for the vnelab sketches. In **File > Preferences > Sketchbook location**, select that sketchbook, build and upload `SmartCar_Core_20210127`, then set the location back to `samples/01_arduino` so the vnelab sketches build again.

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

From the repo root, with the Bluetooth module out and the car on its box. Run [step 1](step1_bring_up.md)'s wheel check first. Opening the port for `vnelab-log` resets the Uno, so the log starts idle: press a key after it opens.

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
| Line follow ([step 4](step4_line_follow.md)) | 1 | `1` |
| Obstacle avoid ([step 3](step3_obstacle_stop.md)) | 2 | `2` |
| Test scenarios 1 to 5 (square, straight, spins, arcs, steps; [step 2](step2_drive.md)) | 3 to 7 | `3` to `7` |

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

## Telemetry

One line per 20 ms tick, for example `t_ms:90210,md:5,arm:0,st:0,v:0.40,w:0.00,mm:1210,ln:2,ir:70,l:138,r:138`. For a logged run, start `vnelab-log`, then press a key.

| Field | Meaning |
|---|---|
| `t_ms` | the board's `millis()` |
| `md` | the mode, as in the table above |
| `arm` | 1 while an autonomous mode waits to start |
| `st` | line mode: 1 while no sensor sees the line. Avoid mode: the step, 0 to 7. Script mode: the row. Otherwise 1 while the guard blocks forward |
| `v`, `w` | the twist after the guard |
| `mm` | the ultrasonic range in millimetres, the median of the last pings, 0 for no reading. Ahead, except while avoid mode turns the pan servo to look right or left |
| `ln` | the line sensors as a number: left 4, middle 2, right 1 |
| `ir` | the last remote command byte, -1 for none |
| `l`, `r` | the signed duty on each side: + forward, - reverse, 0 released |

## Code Structure

- [`10_smart_car.ino`](10_smart_car.ino): the sketch. Each tick reads keys (`readKeys()`, which feeds `CarModeMachine`), takes the mode's twist, limits it with `ObstacleGuard` unless the mode is free, and `DiffDrive::update()` turns it into two ramped duties for `drive()`. `enterMode()` holds the entry actions of every transition: release both sides, clear the deadman, the guard and the script. It holds `kMinDuty`, `kMaxDuty` (255), the guard's 200 / 300 mm and the ping timing. The sides are `g_left(kEnb, kIn3, kIn4)` and `g_right(kEna, kIn2, kIn1)`, as measured on our car ([step 1](step1_bring_up.md), item 3).
- [`scripts.h`](scripts.h): the five scenario tables and `kTurnMs`. [`remote_keys.h`](remote_keys.h): the remote's command bytes and the serial keys, as data about this car.
- The library modules of each step, and their tests, are listed in that step's Code Structure. How they fit together: [docs/architecture.md, the car's control pipeline](../../../docs/architecture.md#the-cars-control-pipeline).

## Troubleshooting

Problems that belong to one step are in that step's page.

| Symptom | Likely cause |
|---|---|
| Upload fails with `not in sync` or a timeout | The Bluetooth module is still on D0, D1. Unplug it. |
| The lamp blinks but no wheel turns | The battery switch is off or the pack is flat: USB runs the Uno but not the motors. |
| The Uno resets when the motors start | The pack is low and Vin dips under what the regulator needs. Charge it. |
| Typing a key does nothing | The monitor is not at 115200, or another program (`vnelab-log`) holds the port. |
| A remote button does nothing | The `ir` column shows the last code received. A different number means a different remote: read its codes with the `ir_receiver` example and edit `remote_keys.h`. If `ir` never changes, check the receiver's three wires and that the module faces the remote. |
| The remote works only close to the car | A weak signal reaches the receiver with pulses missing, and such a press cannot be decoded (about 1 press in 4 at a distance on our bench). Aim at the receiver from within about 50 cm; a fresh coin cell in the remote helps. Hold an arrow to drive: the first code must arrive whole, then its repeats keep the car moving. |

## Where This Goes

The twist is the car's action space, and the guard is the layer under it that no source of motion can skip. A script, the avoid mode, the line follower and a hand on the remote all produce a twist the same way. [`02_raspberry_pi/04_pi_drives_car`](../../02_raspberry_pi/04_pi_drives_car/README.md) later sends the same two numbers from the Pi, through the same `Deadman` rule as a host timeout, and `02_raspberry_pi/08_behavior_cloning` replaces the line follower with a learned policy that keeps the same action and the same guard below it.

Next: the Raspberry Pi track, [`02_raspberry_pi/00_os_ssh_uv`](../../02_raspberry_pi/00_os_ssh_uv/README.md).
