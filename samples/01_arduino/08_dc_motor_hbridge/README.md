# 08 - DC Motor and H-Bridge

An Arduino Uno runs one DC gear motor through an L298N bridge: forward, brake, reverse, brake, each for 1.5 s. The motor has its own supply, the estop frees the shaft, and after a reset the motor waits for a button before it moves again. `main.py` replays a recorded session against the bridge rules.

## What This Sample Shows

1. **Three pins make a motor go**: `IN1` and `IN2` choose the direction, and the PWM duty on `ENA` chooses the speed. Equal inputs are not a direction: they are a brake.
2. **Brake is not release**: both inputs high with the enable on shorts the motor's own terminals and it stops fast. The enable off lets go of the shaft completely. The estop does the second, so a person can turn the shaft by hand.
3. **Ramp the action**: the duty climbs 8 counts per 20 ms tick, 0 to 160 in 0.4 s. A step to full duty is a current spike that the supply, the wires and the bridge all feel.
4. **Never reverse directly**: forward and reverse are always separated by a brake phase. Turning a spinning motor around asks the supply to push against the motor's back-EMF as well.
5. **Separate supply, shared ground**: the motor runs from a pack, never the Uno `5V` pin. The Uno and the pack share only ground. The L298N module carries four flyback diodes that catch the spike when the motor's current is switched off.
6. **Stall is the worst case**: a held shaft makes no back-EMF, so only the winding resistance limits the current: `I = V / R`.
7. **A reset must not start motion**: after the estop is cleared the motor stays released until the `D4` button is pressed. The 07 servo restarts on reset. A real emergency stop must not.
8. **A model in Python**: [`motor.py`](../../../src/vertexnova/lab/motor.py) repeats the bridge table and the ramp. `main.py` feeds it the log, requires every line to match, and reports the pack's sag in each phase.
9. **Link to physical AI**: torque is current. A policy's action ends here as three pin levels and a duty, and the supply, the bridge and the motor decide what it costs. The stop that frees the shaft, and the restart that needs a new command, are the safety pattern under every learned controller.

## Circuit and Output

![Schematic](images/08_dc_motor_hbridge_schematic.svg)
*Figure 1: The circuit. The Uno drives `ENA`, `IN1` and `IN2` of the L298N. The motor pack feeds the `12V` screw. Two 10k resistors halve the pack voltage for `A1`. The Uno and the pack share only ground.*

![One logged session](images/08_dc_motor_hbridge_run.png)
*Figure 2: One 60 s session on the bench, from [`data/run.csv`](data/run.csv). `phase` walks 0 to 3 (forward, brake, reverse, brake), then 5 on the stop and 4 while idle after re-arm. `duty` ramps to 160 in the run phases and sits at 255 in brake. The estop opens mid-reverse; after reset the motor stays released until `D4`. `pack_low_v` is the lowest sample in each 20 ms window.*

## Hardware

- Arduino Uno and a USB data cable
- The L298N red board and one DC gear motor from the car kit
- The kit's motor pack, **under 9 V** (measure it first, see below)
- Two breadboards: board A holds the Uno's inputs, board B holds the pack sense
- The estop switch (06), the reset button (06), the lamp (00) and the start button (01)
- Two 10k ohm resistors and a 100 uF electrolytic capacitor rated above the pack voltage (16 V or more)
- Multimeter. For the stall test, one with a 10 A current jack

Board A is the board you wired for 06 and 07. Board B is the board you used for the servo supply: its divider and capacitor stay as they were, and the motor pack takes the place of the servo supply. The servo, the knob and the power module are not used here.

### Before you wire

With the meter, before anything is connected:

| Check | Why |
|---|---|
| Pack voltage, with the meter on DC volts | **Over 9 V: stop.** The divider would put more than 4.5 V on `A1`. Under 7 V, see the `5V-EN` row below. |
| `5V-EN` jumper cap, next to the `5V` screw | Pack 7 V or more: leave it on. The board's regulator makes its own logic 5 V, and the `5V` screw stays empty. Pack under 7 V (for example 4 x AA): the regulator drops out, so remove the cap and wire the `5V` screw to the Uno `5V`. That feeds the bridge's logic only, a few tens of mA. |
| **Remove the `ENA` and `ENB` jumper caps** | The red board ships with them on. A capped `ENA` is tied high, so the motor runs flat out whatever `D5` does. |
| Four small diodes (1N4007) beside the `OUT` screws | They are the flyback path. A bare L298 chip has none. |
| Motor winding resistance, power off, shaft free | It varies as the shaft turns, so turn it slowly and note the range. It gives the stall-current prediction for Try It. |
| Reset button on `A3` | It needs a 1 s hold, as in 07. |

### Wiring

Unplug the Uno and disconnect the pack before you move a wire. **Never connect the pack to the Uno `5V` pin.** Only the grounds are shared.

![Wiring diagram](images/08_dc_motor_hbridge_wiring.svg)
*Figure 3: Wiring. Board A (top left) carries the estop, the reset and start buttons and the lamp. The Uno's right-hand pins drive the bridge. Board B carries the capacitor and the pack-sense divider. The motor current runs from the pack through the `12V` and `GND` screws and the motor, and not through a breadboard. Your column numbers can differ: only the connections matter. The order of the screws differs between boards: read the printing on yours.*

#### Power and the bridge

| # | From | To |
|---|---|---|
| 1 | Pack `+` | L298N `12V` screw |
| 2 | Pack `-` | L298N `GND` screw |
| 3 | L298N `12V` screw | board B top `+` rail (this wire carries only the divider and capacitor current) |
| 4 | L298N `GND` screw | board B top `-` rail |
| 5 | Uno `GND` (a second GND pin) | board B top `-` rail (the common ground) |
| 6 | Uno `D5`, `D7`, `D8` | `ENA`, `IN1`, `IN2` |
| 7 | Uno `D6` | `ENB` (held low; `IN3` and `IN4` stay unconnected) |
| 8 | Motor | `OUT1`, `OUT2` |
| 9 | Board B `e7` | Uno `A1` |

#### Board B: the pack-sense side

| # | From | To |
|---|---|---|
| 1 | 10k resistor | top `+` rail to `a7` |
| 2 | 10k resistor | `c7` to `c10` |
| 3 | Jumper | `a10` to top `-` rail |
| 4 | Capacitor long leg, short leg | top `+` rail, top `-` rail |

#### Board A: the Uno side

| Part | Holes | Wires from there |
|---|---|---|
| Uno `GND` | bottom `-` rail | |
| LED long leg, short leg | `f2`, `f3` | `j2` to `A2` |
| 1k resistor | `j3` to the bottom `-` rail | |
| Estop switch (NC, COM, NO) | `h5`, `h6`, `h7` | `j5` to `D2`, `j6` to the bottom `-` rail |
| Reset button, across the gap | `e9`, `e11`, `f9`, `f11` | `c9` to the bottom `-` rail, `i11` to `A3` |
| Start button, across the gap | `e14`, `e16`, `f14`, `f16` | `c14` to the bottom `-` rail, `i16` to `D4` |

### Check before power

With the meter, USB unplugged and the pack disconnected:

| Check | Expect |
|---|---|
| Pack `+` to pack `-`, continuity | no beep |
| Uno `5V` to the pack's `+` lead, continuity | no beep |
| Uno `GND` to the L298N `GND` screw, continuity | beeps |
| `ENA` and `ENB` jumper caps | gone |

Then plug in USB, connect the pack, and check:

| Check | Expect |
|---|---|
| The motor | does **not** move at power-up |
| L298N `12V` screw to `GND` screw | the pack voltage |
| Uno `A1` to `GND` | half the pack voltage |

Power on: USB first, then the pack. Power off: the pack first. Keep fingers and loose wires clear of the shaft.

## Building

```bash
arduino-cli compile --fqbn arduino:avr:uno --warnings all --library samples/01_arduino/libraries/vnelab samples/01_arduino/08_dc_motor_hbridge
```

## Uploading

```bash
arduino-cli board list
arduino-cli upload -p <port> --fqbn arduino:avr:uno samples/01_arduino/08_dc_motor_hbridge
```

`<port>` is the Port column for the Uno (`/dev/cu.usbmodem...` on a Mac, `/dev/ttyACM0` on the Spark). It changes with the USB socket, so look it up before each upload. Disconnect the pack while you upload. Install and port notes are in [setup.md](../setup.md).

## Running

The Uno runs the sketch as soon as the upload finishes, with the motor released. Close the serial monitor first: it shares the port. Start the logger before you touch a button:

```bash
uv sync --extra hardware
uv run vnelab-log <port> --seconds 60 --out samples/01_arduino/08_dc_motor_hbridge/data/run.csv
```

Opening the port resets the Uno. Wait for `logging at 115200 baud for 60 s`, then, within the 60 s: press `D4` to start the cycle. Open the estop while the motor is running, close it, hold reset for a second, and check that nothing moves. Press `D4` again, and repeat.

Then replay with no board attached. `--ref-v` is the voltage your meter reads between the Uno's `5V` and `GND`. This committed run used 5.0:

```bash
uv sync
uv run python samples/01_arduino/08_dc_motor_hbridge/main.py --ref-v 5.0
uv run --extra plot python samples/01_arduino/08_dc_motor_hbridge/main.py --ref-v 5.0 --save samples/01_arduino/08_dc_motor_hbridge/images/08_dc_motor_hbridge_run.png
```

`main.py` exits 0 for a good session. It exits 1 if a channel is missing, a flag is not 0 or 1, time does not advance, or a line breaks the stop rule, the pin rules, the speed ramp, the phase order or the phase time. It also exits 1 if the session never showed a start, all four phases, a stop while the motor was running, a re-arm that left the motor idle, and a start after a stop. It exits 2 for a missing file or a bad option. If you change `kResetHoldMs`, `kPhaseMs`, `kRampStepPwm` or `kRunPwm`, pass the same numbers as `--hold-ms`, `--phase-ms`, `--ramp-step` and `--run-pwm`.

## Expected Output

On the Uno: the motor stays released until `D4`. A press starts forward, brake, reverse, brake, and after the second brake the cycle returns to forward and repeats. Only the estop ends it: there is no pause key. Open the estop mid-run: every drive pin goes low and the shaft is free. Close the estop and hold reset for 1 s: the lamp returns to 1 Hz and the motor stays idle, released, until `D4` starts the cycle again.

From `main.py`, on the committed run:

```
run.csv: 3003 lines over 60.0 s of board time, tick 20 ms (largest gap 21 ms)
transitions:
  t=   15459 ms  STOP   from reverse at duty 96, every pin low, the shaft is free
  t=   25359 ms  ARMED  idle, the motor stays released (2160 ms)
  t=   27520 ms  START  D4 pressed, forward from zero
the log keeps the stop rule on all 3003 lines
the log keeps the pin rules on all 3003 lines
the log keeps the speed ramp on all 3003 lines
the log keeps the phase order on all 3003 lines
the log keeps the phase time on all 3003 lines
supply: 7.71 V at idle (mean), with the Uno's 5 V taken as 5 V
  forward                7.57 V mean, 7.27 V lowest, a dip of 441 mV against idle
  brake (after forward)  7.73 V mean, 7.66 V lowest, a dip of 50 mV against idle
  reverse                7.58 V mean, 7.26 V lowest, a dip of 451 mV against idle
  brake (after reverse)  7.73 V mean, 7.66 V lowest, a dip of 50 mV against idle
  (one ADC count is 10 mV)
```

What it says:

- **The rules hold on every line.** Stop, pins, ramp, phase order and phase time all match.
- **A reset is not a start.** After the clear at 25359 ms the motor stayed released for 2160 ms, until `D4` at 27520 ms.
- **The stop cut a reverse.** Duty was 96 when the estop opened; every pin went low.
- **The pack sagged under load.** Idle sat at 7.71 V; the lowest samples in forward and reverse were about 450 mV below that. Brake barely moved the rail.

## Try It (quick checklist)

1. **Drop across the bridge.** Predict the motor's terminal voltage in the forward phase from the pack voltage, the duty and about 2 V of L298N drop (`motor_volts` in `motor.py`). Measure it with the meter on the `OUT` screws, then explain the gap. A meter shows the average of a switching signal.
2. **Direction.** Swap the two motor wires. The motor turns the other way in the forward phase. The code did not change.
3. **Brake or coast.** Watch the shaft after the forward phase, where the brake holds it, and after an estop, where it spins down freely. Time both with your eyes.
4. **The motor as a generator.** Put the meter across the motor terminals just after an estop. The reading is the back-EMF of the spinning shaft, and it falls as the shaft slows.
5. **Stall.** Predict the stall current as the pack voltage over the winding resistance you measured. Then, with the meter in series on its 10 A jack, hold the shaft for no more than 2 seconds at the lowest duty. The real number is lower than the prediction. Put the probe back in V/ohm afterwards.
6. **No ramp.** Set `kRampStepPwm` to 255, re-upload, record, and compare the lowest `A1` sample with the ramped run. Pass `--ramp-step 255` to `main.py`.
7. **No capacitor.** Take the 100 uF out and look again at the lowest sample in each phase.
8. **Estop mid-run.** Press it in forward, then in reverse. The enable goes low first, so the bridge lets go before anything else changes.

## Key Concepts

- **Bridge table**: for the L298N, enable off is coast. Enable on with `IN1` high and `IN2` low is forward, the reverse is reverse, and equal inputs brake. Both low brakes too, through the lower switches, so only the enable gives a real release.
- **PWM on the enable**: the duty chops the drive. In the off part of each cycle the bridge lets go, so the motor sees an average voltage, less the bridge drop. `D5` runs from Timer0 at about 976 Hz and shares that timer with `millis()`, which is why its frequency is left alone (see 04).
- **Ramp**: `vne::lab::rampToward` moves the duty toward its target by at most `kRampStepPwm` per tick. A fresh run phase starts from zero, never from the brake's 255.
- **Flyback**: a coil resists a sudden stop of its current with a voltage spike. The diodes on the module give that current a path.
- **Stall current**: `I = V / R`, limited by the winding, the bridge and the pack. A stall also heats the L298N, so keep it short.
- **Common ground**: the Uno's logic and the bridge's inputs only mean something against the same zero volts.
- **A reset is not a command**: the sketch starts the cycle only on a `D4` press on a tick after the re-arm, so a button held down through a reset does nothing.

## Code Structure

- [`08_dc_motor_hbridge.ino`](08_dc_motor_hbridge.ino): the sketch. `ENA` on `D5`, `IN1` and `IN2` on `D7` and `D8`, motor B held low, pack on `A1`, estop, reset and lamp as in 06, start on `D4`. The bridge is `vne::lab::HBridgeMotor` and the pack window is `vne::lab::SupplyMonitor`, both from [`vnelab`](../libraries/vnelab/README.md).
- [`main.py`](main.py): replays `data/run.csv` and checks it against `LatchTracker` and `vertexnova.lab.motor`. Run it with `--csv` for another file.
- [`motor.py`](../../../src/vertexnova/lab/motor.py): the bridge table, the ramp, motor volts and stall current.
- [`serial_log.py`](../../../src/vertexnova/lab/serial_log.py) and [`plot.py`](../../../src/vertexnova/lab/plot.py): the logger and plotter from earlier samples.
- [`images/`](images/): the schematic, the wiring diagram and the logged session.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| The motor runs flat out whatever the sketch does | The `ENA` jumper cap is still on. Remove it. |
| The motor hums but does not turn | The duty is low for this motor, the pack is weak, or the shaft is held. Check the pack under load. |
| The motor turns the wrong way | Swap the two motor wires. |
| The Uno resets when the motor starts | The pack sags or the motor's noise travels on the ground. Check the capacitor, and try a 100 nF ceramic across the motor terminals. |
| The lamp blinks at 5 Hz and nothing moves | The stop is latched. Close the estop and hold reset for 1 s, then press `D4`. |
| Reset works but the motor stays still | That is the design. Press `D4` to start the cycle. |
| `D4` does nothing | Check the start button's wires: `c14` to the `-` rail and `i16` to `D4`. |
| The L298N is hot | The motor is stalled or the run is too long. Stop and let it cool. |
| `A1` reads 0 or the full scale | The divider is not between the pack and ground, or the pack is over 9 V. |
| `main.py` says the run started without a D4 press | The log is not from this sketch, or a column was edited. Record again. |
| No lines in `vnelab-log`, or `pyserial is missing` | Close the serial monitor. Run `uv sync --extra hardware`. |

## Where This Goes

- **Firmware.** The bridge functions graduate into [`vnelab`](../libraries/vnelab/README.md) as `HBridgeMotor` in task 11, when a second motor needs them.
- **The car.** In [`11_smart_car`](../11_smart_car/README.md) the two channels of this bridge become the left and right wheels, and a (v, w) command becomes two duties.
- **Safety.** A stop that frees the actuator, and a restart that needs a fresh command, are the pattern under every learned policy.

Next: [`09_ultrasonic`](../09_ultrasonic/README.md).
