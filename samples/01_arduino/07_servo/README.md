# 07 - Servo

A potentiometer commands an SG90 servo, under the latched estop of 06, while the Uno samples the servo's supply. The sketch slews the pulse so a re-arm cannot jump, and `main.py` replays a recorded session against those rules.

## What This Sample Shows

1. **A hobby servo is a closed loop you do not see**: the Uno sends a pulse width; the servo's own gear and control hold the horn. The board never learns where the horn is.
2. **Separate supplies, shared ground**: the servo's current spikes stay off the Uno's 5 V. Only ground, `A1` and the signal cross the two boards. Never run a `+` wire between them.
3. **Slew, not jump**: each 20 ms tick may move the pulse by at most `kMaxStepUs` (36 us). A stop holds the last command; re-arming resumes from there and catches up to the knob.
4. **Estop cuts pulses**: `makeSafe()` waits for the pulse under way, then `detach()` and drives `D9` low. The horn goes limp. The lamp blinks at 5 Hz while stopped.
5. **Supply dip**: two 10k resistors halve the servo rail for `A1`. The sketch logs the lowest and mean ADC counts each tick. A weak supply shows up as volts, not as a guess.
6. **A model in Python**: [`servo.py`](../../../src/vertexnova/lab/servo.py) repeats the pulse map and the slew rule. `main.py` feeds it the log and requires every line to match, and reports the dip.
7. **Link to physical AI**: every later joint is a commanded position under a stop the policy cannot override. This sample is that pattern with a cheap servo and a knob.

## Circuit and Output

![Schematic](images/07_servo_schematic.svg)
*Figure 1: The circuit. The servo has its own 5 V supply. The Uno and that supply share only ground. Two 10k resistors halve the servo supply for `A1`.*

![One logged session](images/07_servo_run.png)
*Figure 2: One 60 s session on the bench, from [`data/run.csv`](data/run.csv). `state` and `estop` show four trips and four clears. `knob_us` is the pot mapped to the pulse range; `pulse_us` follows it while armed and holds while stopped. `supply_low_v` is the lowest sample in each 20 ms window: it sits near 5.3 V at rest and dips when the servo moves.*

## Parts

- Arduino Uno and a USB data cable
- SG90 servo
- Two breadboards: one for the Uno, one for the servo's power
- A 5 V supply for the servo, one of:
  - a bench supply set to 5.0 V with a 1.0 A current limit (the better choice), or
  - a breadboard power module (MB102 type) fed by a 9 V battery
- The B50K potentiometer of 03
- Two 10k ohm resistors
- An electrolytic capacitor, 100 uF if you have one
- The estop switch and reset button of 06, and the 00 lamp
- Multimeter

**The 9 V battery.** Never connect it straight to the rails or the servo: an SG90 takes 4.8 to 6 V. It goes into the power module, which makes 5 V. A 9 V battery is weak for a motor, so the voltage may sag and the servo may twitch or stall when it moves, and the battery drains quickly. It also has no current limit.

## Wiring

Unplug the Uno and switch the servo supply off before you move a wire. **Never run a `+` wire between the two boards.** Only ground, `A1` and the servo signal cross over.

![Wiring diagram](images/07_servo_wiring.svg)
*Figure 3: Wiring on two breadboards. Board A holds the Uno's inputs and lamp. Board B holds the servo's supply, capacitor and divider. The estop, reset and lamp are the parts already wired for 06 and 00. Your column numbers can differ: only the connections matter.*

### Power module jumpers

Set these before you connect anything else. The module feeds the top rails and the bottom rails separately.

| Jumper | Setting |
|---|---|
| Top rails side | `5V` (3.3 V is not enough for the servo) |
| Bottom rails side | `OFF`, or the jumper removed |

Check that the module's `+` and `-` marks match the rail colours. With a bench supply instead, connect it to board B's top rails.

### Board B: servo supply side

Rows `a` to `e` of one column are joined, and so are rows `f` to `j`.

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

### Board A: Uno side

| Part | Holes | Wires from there |
|---|---|---|
| Uno `5V`, `GND` | bottom `+`, bottom `-` | |
| Pot legs (GND, wiper, 5V) | `f2`, `f4`, `f6` | `j2` to `-`, `j4` to `A0`, `j6` to `+` |
| LED long leg, short leg | `f8`, `f9` | `j8` to `A2` |
| 1k resistor | `j9` to `-` | |
| Estop switch (NC, COM, NO) | `h11`, `h12`, `h13` | `j11` to `D2`, `j12` to `-` |
| Reset button, across the gap | `e16`, `e18`, `f16`, `f18` | `c16` to `-`, `i18` to `A3` |

### Check before power

With the meter, USB unplugged:

| Check | Expect |
|---|---|
| Board B top `+` to top `-`, supply on | about 5.0 V |
| Board A `+` to `-`, supply on, USB unplugged | 0 V |
| Board A `-` to board B top `-`, supply off, continuity | beeps |
| Board A `+` to board B top `+`, supply off, continuity | no beep |

Power on: USB first, then the servo supply. Power off: servo supply first. Keep the horn free to turn, and never hold it against a stop.

## Building

```bash
arduino-cli lib install Servo
arduino-cli compile --fqbn arduino:avr:uno --warnings all --library firmware/libraries/VneLab samples/01_arduino/07_servo
```

## Uploading

```bash
arduino-cli board list
arduino-cli upload -p <port> --fqbn arduino:avr:uno samples/01_arduino/07_servo
```

`<port>` is the Port column for the Uno (`/dev/cu.usbmodem...` on a Mac, `/dev/ttyACM0` on the Spark). It changes with the USB socket, so look it up before each upload. Install and port notes are in [setup.md](../setup.md).

## Running

The Uno runs the sketch as soon as the upload finishes. Close the serial monitor first: it shares the port. Turn the knob both ways, open the estop while the servo is still moving, close it, hold reset for a second, and repeat:

```bash
uv sync --extra hardware
uv run vnelab-log <port> --seconds 60 --out samples/01_arduino/07_servo/data/run.csv
```

Then replay with no board attached:

```bash
uv sync
uv run python samples/01_arduino/07_servo/main.py
uv run --extra plot python samples/01_arduino/07_servo/main.py --save samples/01_arduino/07_servo/images/07_servo_run.png
```

`main.py` exits 0 for a good session. It exits 1 if a channel is missing, a flag is not 0 or 1, time does not advance, the board's state or pulse breaks the rules, or the session never showed rising and falling pulses, a stop while moving, and a re-arm. It exits 2 for a missing file or a bad option. If you change `kResetHoldMs` or `kMaxStepUs`, pass the same numbers as `--hold-ms` and `--max-step-us`.

## Expected Output

On the Uno: the knob moves the servo at a steady slew. Open the estop while it is moving: pulses stop, the horn goes limp, the lamp blinks at 5 Hz. Turn the knob while stopped: nothing moves. Close the estop and hold reset for a second: the servo starts from the held pulse and catches up to the knob.

From `main.py`, on the committed run:

```
run.csv: 3005 lines over 60.1 s of board time, tick 20 ms (largest gap 21 ms)
transitions:
  t=    2799 ms  STOP   at rest, pulse held at 2300 us (170 deg), pulses off
  t=   15500 ms  ARMED  pulses back at 2264 us, the knob asks 1860 us (-440 us away)
  t=   23199 ms  STOP   at rest, pulse held at 2253 us (165 deg), pulses off
  t=   30759 ms  ARMED  pulses back at 2289 us, the knob asks 2300 us (+47 us away)
  t=   37479 ms  STOP   at rest, pulse held at 2300 us (170 deg), pulses off
  t=   44800 ms  ARMED  pulses back at 2264 us, the knob asks 1621 us (-679 us away)
  t=   51659 ms  STOP   at rest, pulse held at 978 us (38 deg), pulses off
  t=   57560 ms  ARMED  pulses back at 1014 us, the knob asks 1220 us (+242 us away)
the board's state matches the stop rule on all 3005 lines
the pulse follows the command rules on all 3005 lines
the session never showed a stop while the servo was moving
commanded: 851 to 2300 us, about 25 to 170 degrees on the nominal scale
supply: 5.32 V at rest (mean), 3.81 V the lowest sample with pulses on (t=15620 ms), a dip of 1511 mV (one ADC count is 10 mV)
the supply fell below 4.4 V: the servo was short of current
```

What it says:

- **The rules hold on every line.** State matches the latch, and the pulse never jumps or runs through a stop.
- **This recording missed a stop while moving.** All four trips landed after the command had settled, so `main.py` exits 1. Open the estop while the knob is still turning for a session that passes.
- **The supply was short.** Rest sat at 5.32 V; the lowest sample with pulses on was 3.81 V (a 1511 mV dip). A 9 V battery into a power module often does that. Prefer a bench supply with a current limit, and keep the capacitor across the servo rails.

## Try It (quick checklist)

1. **Slew.** Twist the knob as fast as you can. The horn follows at a steady speed, not as a jump.
2. **Stop while moving.** Open the estop mid-turn. Predict that `pulse_us` freezes and `on` goes to 0, then check the next log.
3. **Re-arm.** With the stop latched, turn the knob far away, then clear. The first pulses after re-arm match the held width, not the knob.
4. **Supply.** Compare rest `av` with the lowest `lo` while moving. Predict the dip in mV, then read it from `main.py`.
5. **Ends.** Drive toward each end of the pot. If the servo buzzes or heats, the pulse range is past that part's stops: stay inside 700 to 2300 us.

## Key Concepts

- **Pulse width as position**: about 700 to 2300 us maps to the travel the sketch allows. Degrees on the label are nominal.
- **Slew limit**: `kMaxStepUs` per tick caps how fast the command can change, so a re-arm cannot slam the horn.
- **Detach on stop**: cutting a pulse mid-way shortens it and the servo jumps; waiting then detaching leaves the pin low and the horn limp.
- **Divider on A1**: volts at the servo = `count * 2 * (Uno 5 V) / 1023`. The factor of two undoes the 10k / 10k half.

## Code Structure

- [`07_servo.ino`](07_servo.ino): the sketch. Pot on `A0`, supply on `A1`, servo on `D9`, estop and reset as in 06. `Estop` is now in `VneLab`.
- [`main.py`](main.py): replays `data/run.csv` and checks it against `LatchTracker` and `vertexnova.lab.servo`. Run it with `--csv` for another file.
- [`servo.py`](../../../src/vertexnova/lab/servo.py): the pulse map, slew and supply maths.
- [`serial_log.py`](../../../src/vertexnova/lab/serial_log.py) and [`plot.py`](../../../src/vertexnova/lab/plot.py): the logger and plotter from earlier samples.
- [`images/`](images/): the schematic, the wiring diagram and the logged session.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| Servo twitches or stalls when it moves | Weak supply (9 V battery). Use a bench supply, check the capacitor polarity, watch `supply_low_v`. |
| Nothing moves, lamp at 5 Hz | Stop is latched. Close the estop and hold reset for 1 s. |
| Horn jumps on re-arm | The sketch should slew. Confirm this sketch is uploaded, not a plain `Servo.write`. |
| `main.py` says no stop while moving | Open the estop during a turn, then re-log. |
| Board A `+` reads near 5 V with USB unplugged | A `+` wire joined the two boards. Remove it before powering again. |
| No lines in `vnelab-log`, or `pyserial is missing` | Close the serial monitor. Run `uv sync --extra hardware`. |

## Where This Goes

- **Firmware.** `Estop` graduated into [`VneLab`](../../../firmware/README.md) in this task. Later sketches keep the same latch.
- **Joints.** Task 12 closes a loop on a motor and pot. The SO-101 and the follower tracks replace the SG90 with bus servos that report position.
- **Safety.** A stop that cuts the actuator and holds the last command is the pattern under every learned policy.

Next: [`08_dc_motor_hbridge`](../08_dc_motor_hbridge/README.md).
