# 08 - DC Motor and H-Bridge

An Arduino Uno runs one DC gear motor through an L298N bridge: forward, brake, reverse, brake, each for 1.5 s. The motor has its own supply, the estop frees the shaft, and after a reset the motor waits for a button before it moves again.

## What This Sample Shows

1. **Three pins make a motor go**: `IN1` and `IN2` choose the direction; the PWM duty on `ENA` chooses the speed. Equal inputs are not a direction: they are a brake.
2. **Brake is not release**: both inputs high with the enable on shorts the motor's terminals and stops it fast. The enable off lets go of the shaft. The estop does the second, so a person can turn the shaft by hand.
3. **Ramp, and never reverse directly**: the duty climbs 8 counts a tick (0 to 160 in 0.4 s), and forward and reverse are always separated by a brake.
4. **A reset must not start motion**: after the estop is cleared the motor stays released until the `D4` button is pressed.
5. **Physical AI step**: torque is current. A policy's action ends here as three pin levels and a duty; the supply, the bridge and the motor decide what it costs.

## Circuit and Output

![Schematic](images/08_dc_motor_hbridge_schematic.svg)
*Figure 1: The circuit. The Uno drives `ENA`, `IN1` and `IN2` of the L298N. The motor pack feeds the `12V` screw. Two 10k resistors halve the pack voltage for `A1`. The Uno and the pack share only ground.*

![One logged session](images/08_dc_motor_hbridge_run.png)
*Figure 2: One 60 s session, from [`data/run.csv`](data/run.csv). `ph` walks 0 to 3 (forward, brake, reverse, brake), then 5 on the stop and 4 while idle after the re-arm. `en` ramps to 160 in the run phases and sits at 255 in brake. The estop opens mid-reverse; after reset the motor stays released until `D4`. `lo` is the lowest pack sample in each 20 ms window, in ADC counts.*

## Hardware and Wiring

- The L298N red board, one DC gear motor and the motor pack from the car kit, **under 9 V**; two 10k ohm and a 100 uF capacitor rated 16 V or more; boards A and B from 07; the 06 estop and reset, the 00 lamp, the 01 button as start; multimeter (a 10 A jack for the stall test)

Before you wire, with the meter:

| Check | Why |
|---|---|
| Pack voltage, DC volts | **Over 9 V: stop.** The divider would put more than 4.5 V on `A1`. |
| `5V-EN` jumper cap | Pack 7 V or more: leave it on. Under 7 V the regulator drops out: remove the cap and wire the `5V` screw to the Uno `5V` (bridge logic only, tens of mA). |
| **Remove the `ENA` and `ENB` jumper caps** | A capped `ENA` is tied high: the motor runs flat out whatever `D5` does. |
| Four small diodes (1N4007) by the `OUT` screws | The flyback path. A bare L298 chip has none. |
| Motor winding resistance, power off, shaft turned slowly | The stall-current prediction for Try It. |

Unplug the Uno and disconnect the pack before you move a wire. **Never connect the pack to the Uno `5V` pin.** Only the grounds are shared.

![Wiring diagram](images/08_dc_motor_hbridge_wiring.svg)
*Figure 3: Wiring. Board A carries the estop, the buttons and the lamp; board B the capacitor and the pack divider. The motor current runs from the pack through the screws and the motor, not through a breadboard. Read the screw order printed on your board.*

| # | From | To |
|---|---|---|
| 1 | Pack `+`, pack `-` | L298N `12V` screw, `GND` screw |
| 2 | L298N `12V` screw, `GND` screw | board B top `+` rail, top `-` rail (divider and capacitor current only) |
| 3 | Uno `GND` (a second GND pin) | board B top `-` rail (the common ground) |
| 4 | Uno `D5`, `D7`, `D8` | `ENA`, `IN1`, `IN2` |
| 5 | Uno `D6` | `ENB` (held low; `IN3` and `IN4` unconnected) |
| 6 | Motor | `OUT1`, `OUT2` |
| 7 | Board B: 10k `+` rail to `a7`, 10k `c7` to `c10`, jumper `a10` to `-` rail | the pack divider |
| 8 | Board B `e7` | Uno `A1` |
| 9 | Capacitor long leg, short leg | board B top `+` rail, top `-` rail |
| 10 | Board A | lamp on `A2`, estop `NC` to `D2`, reset to `A3`, start button to `D4`, all to the `-` rail as in 06 |

Check before power, USB unplugged, pack disconnected: pack `+` to `-` no beep; Uno `5V` to the pack's `+` lead no beep; Uno `GND` to the L298N `GND` screw beeps; `ENA` and `ENB` caps gone. Then USB, then the pack: the motor does **not** move at power-up, the `12V` screw reads the pack, and `A1` reads half of it. Power off: the pack first. Keep fingers and loose wires clear of the shaft.

## Building, Uploading, Running

From the repo root. During a log: press `D4`, let the cycle run, open the estop mid-run, close it, hold reset, wait, press `D4` again.

```bash
arduino-cli compile --fqbn arduino:avr:uno --warnings all --library samples/01_arduino/libraries/vnelab samples/01_arduino/08_dc_motor_hbridge
arduino-cli board list
arduino-cli upload -p <port> --fqbn arduino:avr:uno samples/01_arduino/08_dc_motor_hbridge
uv run --extra hardware vnelab-log <port> --seconds 60 --out samples/01_arduino/08_dc_motor_hbridge/data/run.csv
uv run --extra plot vnelab-plot samples/01_arduino/08_dc_motor_hbridge/data/run.csv --channels ph,en,es,lo --save run.png
```

## Expected Output

Compile: `Sketch uses 5744 bytes (17%)`, `Global variables use 316 bytes (15%)`, no warnings. The motor stays released until `D4`, then cycles until the estop opens: every drive pin low, the shaft free. After a reset the lamp returns to 1 Hz and the motor stays idle until `D4`. `vnelab-plot` on the committed run (recorded before the sketch moved onto the vnelab library; the line is the same, except that the board clock `t` is now `t_ms`, renamed in the file too), selected channels:

```
run.csv: 3003 lines over 60.0 s, 50.0 lines/s
  ph       min      0.00  max      5.00  mean      2.08
  en       min      0.00  max    255.00  mean    157.35
  lo       min    743.00  max    793.00  mean    777.58
```

Pack volts = counts x 2 x 5 / 1023. Idle sat near 7.71 V; the lowest sample, 743 counts, is 7.26 V, in a run phase: about 450 mV of sag. Brake barely moved the rail.

## Try It

1. **Release vs brake.** Spin the shaft by hand with the motor released, then during a brake phase. Predict which resists.
2. **No ramp.** Set `kRampStepPwm` to 255 and record. Predict the lowest `lo` against the ramped run.
3. **Stall current.** Predict I = V / R from the pack and the winding resistance. Measure it on the 10 A jack, shaft held, for one second only.

## Key Concepts

### Arduino

- **`HBridgeMotor`**: forward, reverse, brake, release on one channel. A change of direction drops the enable first, so a brake's full enable never reaches the new direction.
- **Estop make-safe**: `pins::motorPinsLow()` drives the enables low first; `digitalWrite()` on `D5` also disconnects its PWM.
- **Re-arm is not start**: the start counts only on a tick after the re-arm, so a reset alone never moves the motor.
- **`D5` PWM on Timer0**: it shares the timer with `millis()`, so its 976.6 Hz stays as it is.

### Circuit 101

- **H-bridge**: four switches around the motor; closing opposite pairs sets the direction.
- **Back-EMF**: a spinning motor is a generator. A held shaft makes none, so only the winding limits the current: stall I = V / R.
- **Flyback**: switching an inductor off makes a voltage spike; the diodes give its current a path.
- **Shared ground, separate supply**: the pack powers the motor, the Uno powers logic; only ground joins them.

## Code Structure

- [`08_dc_motor_hbridge.ino`](08_dc_motor_hbridge.ino): the sketch. The phase cycle (`enum class Phase`, its numbers are `ph`) and the start rule stay here.
- From [`vnelab`](../libraries/vnelab/README.md): [`HBridgeMotor`](../libraries/vnelab/src/arduino/hbridge_motor.h), `SupplyMonitor`, `rampToward`, `Estop`, `Button`, `StatusLamp`, `RateLoop`. [`hbridge_motor_test.cpp`](../../../tests/cpp/arduino/hbridge_motor_test.cpp) tests the pin table, the brake, and the enable-first order.
- [`data/run.csv`](data/run.csv): the recorded session. [`images/`](images/): the schematic, the plot, and the wiring diagram.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| The motor runs flat out whatever the sketch does | The `ENA` jumper cap is still on. Remove it. |
| The Uno resets when the motor starts | The pack sags or motor noise travels on the ground. Check the capacitor; try 100 nF across the motor terminals. |
| Reset works but the motor stays still | That is the design. Press `D4` to start the cycle. |

## Where This Goes

[`10_smart_car`](../10_smart_car/README.md) drives both bridge channels as the left and right wheels, each channel running the two motors of one side.

Next: [`09_ultrasonic`](../09_ultrasonic/README.md).
