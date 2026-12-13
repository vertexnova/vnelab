# 07 - Servo

A potentiometer commands an SG90 servo, under the latched estop of 06, while the Uno samples the servo's supply. The sketch slews the pulse so a re-arm cannot jump, and the log shows the supply dip when the servo works.

## What This Sample Shows

1. **A hobby servo is a closed loop you do not see**: the Uno sends a pulse width; the servo's own controller holds the horn. The board never learns where the horn is.
2. **Separate supplies, shared ground**: the servo's current spikes stay off the Uno's 5 V. Only ground, `A1` and the signal cross the two boards.
3. **Slew, not jump**: each 20 ms tick moves the pulse by at most `kMaxStepUs` (36 us), and not at all inside an 8 us deadband. A stop holds the last command; re-arming resumes from there.
4. **Estop cuts pulses**: `makeSafe()` lets the pulse under way finish, then detaches and drives `D9` low. The horn goes limp; the lamp blinks at 5 Hz.
5. **Physical AI step**: every later joint is a commanded position under a stop the policy cannot override. This is that pattern with a cheap servo and a knob.

## Circuit and Output

![Schematic](images/07_servo_schematic.svg)
*Figure 1: The circuit. The servo has its own 5 V supply. The Uno and that supply share only ground. Two 10k resistors halve the servo supply for `A1`.*

![One logged session](images/07_servo_run.png)
*Figure 2: One 60 s session, from [`data/run.csv`](data/run.csv). `st` and `es` show four trips and three clears, the last trip while the servo was moving. `pot` is the knob; `us` follows it while armed and holds while stopped. `lo` is the lowest supply sample in each 20 ms window, in ADC counts: flat at rest, dipping when the servo works.*

## Hardware and Wiring

- SG90 servo; two breadboards (A for the Uno side, B for the servo power); the B50K pot of 03; two 10k ohm; a 100 uF electrolytic; the 06 estop and reset and the 00 lamp; multimeter
- A 5 V servo supply: a bench supply at 5.0 V with a 1.0 A limit (better), or an MB102 power module fed by a 9 V battery. Never put 9 V on the rails or the servo: an SG90 takes 4.8 to 6 V.

Unplug the Uno and switch the servo supply off before you move a wire. **Never run a `+` wire between the two boards.** Only ground, `A1` and the servo signal cross over. Power module jumpers: top rails `5V`, bottom rails `OFF`.

![Wiring diagram](images/07_servo_wiring.svg)
*Figure 3: Wiring on two breadboards. Board A holds the Uno's inputs and lamp; board B the servo's supply, capacitor and divider. Only the connections matter, not the column numbers.*

Board B, servo side (rows `a` to `e` of a column are joined):

| # | From | To |
|---|---|---|
| 1 | 10k resistor | top `+` rail to `a7` |
| 2 | 10k resistor | `c7` to `c10` |
| 3 | Jumper | `a10` to top `-` rail |
| 4 | Jumper | `e7` to Uno `A1` |
| 5 | Capacitor long leg, short leg | top `+` rail, top `-` rail |
| 6 | Servo red, brown | top `+` rail, top `-` rail |
| 7 | Servo orange | Uno `D9` |
| 8 | Common ground wire | board B top `-` rail to board A `-` rail |

Board A, Uno side: `5V` and `GND` to the bottom rails; pot outer legs to the rails and wiper to `A0`; lamp on `A2` through 1k; estop `NC` to `D2` and `COM` to `-`; reset diagonals to `A3` and `-` (as in 03, 00 and 06).

Check before power, USB unplugged:

| Check | Expect |
|---|---|
| Board B top `+` to top `-`, supply on | about 5.0 V |
| Board A `+` to `-`, supply on, USB unplugged | 0 V |
| Board A `-` to board B top `-`, supply off, continuity | beeps |
| Board A `+` to board B top `+`, supply off, continuity | no beep |

Power on: USB first, then the servo supply. Power off: the servo supply first. Keep the horn free to turn; never hold it against a stop.

## Building, Uploading, Running

From the repo root. During a log, turn the knob both ways, open the estop while the servo is moving, close it, hold reset, repeat.

```bash
arduino-cli lib install Servo
arduino-cli compile --fqbn arduino:avr:uno --warnings all --library samples/01_arduino/libraries/vnelab samples/01_arduino/07_servo
arduino-cli board list
arduino-cli upload -p <port> --fqbn arduino:avr:uno samples/01_arduino/07_servo
uv run --extra hardware vnelab-log <port> --seconds 60 --out samples/01_arduino/07_servo/data/run.csv
uv run --extra plot vnelab-plot samples/01_arduino/07_servo/data/run.csv --channels st,es,pot,us,lo --save run.png
```

## Expected Output

Compile: `Sketch uses 6288 bytes (19%)`, `Global variables use 332 bytes (16%)`, no warnings. The knob moves the servo at a steady slew; a stop makes the horn limp and freezes the command; a re-arm resumes from the held pulse. `vnelab-plot` on the committed run (recorded before the sketch moved onto the vnelab library; the line is the same, except that the board clock `t` is now `t_ms`, renamed in the file too), selected channels:

```
run.csv: 3004 lines over 60.0 s, 50.0 lines/s
  n        min      0.00  max      4.00  mean      2.19
  us       min   1608.00  max   2300.00  mean   2004.19
  lo       min    390.00  max    562.00  mean    550.56
  av       min    457.00  max    564.00  mean    552.87
```

Volts at the servo = counts x 2 x (Uno 5 V) / 1023; the Uno's 5 V read 4.61 V on this bench. So the mean is 4.98 V, and the lowest sample, 390, is 3.51 V, right after a re-arm: the limp motor starts hard. An SG90 wants at least 4.8 V. The dips are too brief for a multimeter to show.

## Try It

1. **Supply.** Predict whether a bench supply at 5.0 V, 1 A changes the lowest `lo` after a re-arm. Swap it for the battery module and log again.
2. **Slew.** Set `kMaxStepUs` to 500, upload, and flick the knob. Predict what the horn and `lo` do.
3. **Deadband.** Set `kDeadbandUs` to 0 and leave the knob alone. Listen: the knob's noise makes the servo buzz.

## Key Concepts

### Arduino

- **Servo pulses**: a 1 to 2 ms pulse every 20 ms; the width is the position. The Servo library makes them from Timer1, which takes `analogWrite` from `D9` and `D10`.
- **A make-safe that waits**: cutting a pulse short sends a shorter pulse, which the servo reads as a new position. `makeSafe()` waits for the pulse under way (at most `kMaxPulseUs`), then detaches.
- **Interrupts off around the command**: the latch check and the servo write happen with interrupts off, so a stop cannot land between them and be undone.
- **`rampToward`**: the slew step, shared with 08's speed ramp.

### Circuit 101

- **Voltage divider for a measurement**: two equal resistors halve the servo rail so it fits the 0 to 5 V ADC range: V = counts x 2 x Vref / 1023.
- **Shared ground, separate supplies**: a signal is only a voltage against a reference, so the grounds must join; the supplies must not.
- **Decoupling capacitor**: 100 uF across the servo rail feeds the current spikes the supply cannot follow. Long leg to `+`.

## Code Structure

- [`07_servo.ino`](07_servo.ino): the sketch. The pulse map, the deadband and `makeSafe()` stay here.
- From [`vnelab`](../libraries/vnelab/README.md): `Estop`, `Button`, `StatusLamp`, `RateLoop`, [`SupplyMonitor`](../libraries/vnelab/src/arduino/supply_monitor.h) for `lo` and `av`, and [`rampToward`](../libraries/vnelab/src/core/ramp.h). Tests in [`tests/cpp/`](../../../tests/cpp/).
- [`data/run.csv`](data/run.csv): the recorded session. [`images/`](images/): the schematic, the plot, and the wiring diagram.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| Servo twitches or stalls when it moves | Weak supply (9 V battery). Use a bench supply, check the capacitor polarity, watch `lo`. |
| Nothing moves, lamp at 5 Hz | The stop is latched. Close the estop and hold reset for 1 s. |
| Board A `+` reads near 5 V with USB unplugged | A `+` wire joined the two boards. Remove it before powering again. |

## Where This Goes

The SO-101's bus servos ([`04_follower/01_servo_bus`](../../04_follower/01_servo_bus/README.md)) hold a position the same way and add what this one lacks: they report their position, load and temperature.

Next: [`08_dc_motor_hbridge`](../08_dc_motor_hbridge/README.md).
