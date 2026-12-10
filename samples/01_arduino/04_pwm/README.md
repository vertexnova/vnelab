# 04 - PWM

An Arduino Uno drives a PWM pin, `D11`, up and down a staircase of 17 levels, and measures its own pin back through a loopback wire to `A1`: duty cycle, frequency, and pulse widths, 4 lines a second. A multimeter on the same pin reads the average voltage. It shows how a digital pin makes an analog-looking output, and what the numbers behind `analogWrite()` are.

## What This Sample Shows

1. **Duty cycle**: `analogWrite(pin, v)` holds the pin high for `v / 255` of each period and low for the rest. It is a digital signal that is only ever 0 V or the supply.
2. **Average voltage**: a slow load sees the mean. The LED and the meter both respond to duty x supply, not to the 0 V and 5 V swings.
3. **Frequency and period**: `D11` runs from Timer2 at 16 MHz / (prescaler x 510). The Arduino default, prescaler 64, gives 490.2 Hz and a 2.04 ms period. Changing `kPrescaler` moves it from 30.6 Hz to 31.4 kHz.
4. **Resolution**: 256 levels, so one step is 0.39 percent of the supply, about 18 mV at 4.64 V.
5. **Which timer a pin uses**: `D5` and `D6` share Timer0 with `millis()`, so changing their frequency would change every delay and timeout. `D9` and `D10` belong to the Servo library's Timer1. `D3` and `D11` are on Timer2, which nothing else here needs.
6. **Measuring your own output**: a wire from `D11` back to `A1` lets `pulseIn()` time the high and low parts. `main.py` compares them with the model. This measures the Uno's pin, not the load.
7. **A model in Python**: [`pwm.py`](../../../src/vertexnova/lab/pwm.py) gives duty, frequency, average volts, and the ripple of an RC filter. `main.py` replays a logged run and checks meter readings you type in.
8. **Link to physical AI**: PWM is how an action becomes power at a motor. The motor enable in [`08_dc_motor_hbridge`](../08_dc_motor_hbridge/README.md) is a PWM pin like this one, and a policy's "speed" command ends as a duty cycle.

## Circuit and Output

![Schematic](images/04_pwm_schematic.svg)
*Figure 1: The circuit. Timer2 makes a square wave on D11. The LED, the 1k resistor, and the meter share that pin and see its average. A wire from the same node to A1 lets the Uno time its own pulses.*

![One logged run](images/04_pwm_run.png)
*Figure 2: One 36 s run on the bench, from [`data/run.csv`](data/run.csv): the staircase up and back down, with the duty, frequency and pulse widths the Uno measured on its own pin. At 0 and 255 the pin is held, so the frequency and widths read 0.*

## Hardware

- Arduino Uno and a USB data cable
- The 00_blink circuit: breadboard, one LED, 1k ohm resistor, and its GND jumper
- Two jumper wires: `D11` to the LED, and the loopback from the same column to `A1`
- Multimeter (see [`hardware/multimeter.md`](../../../hardware/multimeter.md))
- For the optional filter: a 10k ohm resistor and one capacitor, 1 to 100 uF

The LED moves from `A2` to `D11` for this sample. `A2` is an analog-input pin and cannot do PWM. The 01 button on `D4` can stay wired. If the 03 pot is on the board, keep its legs out of the LED's columns.

### Wiring

Unplug the USB cable before you move a wire. `D11` is on the DIGITAL header, the long edge of the Uno opposite the POWER and ANALOG IN headers.

![Wiring diagram](images/04_pwm_wiring.svg)
*Figure 3: Wiring. The LED's long leg is in the green column. `D11` and the loopback wire both end in that column, and so does the meter's red probe. Your layout can differ: only the connections in the table matter.*

| # | From | To |
|---|---|---|
| 1 | Uno `GND` | Breadboard blue rail (-) |
| 2 | Uno `D11` | LED long leg (anode, +) column |
| 3 | LED short leg (cathode, -) column | 1k resistor, then the blue rail (-) |
| 4 | LED long leg column | Uno `A1` (the loopback) |

- Row 3 is the 00_blink circuit; only the jumper that was on `A2` has moved.
- `A1` and `D11` are on the same node: `A1` only listens.
- No wire may link the `D11` column to `5V` or to `GND`. A pin driven by `analogWrite` that is shorted to the opposite level can be damaged.
- Check before powering: meter on continuity between the `D11` column and the blue rail, and between the `D11` column and the red rail. Neither beeps: the resistor and the LED are in the way.

## Building

The sketch uses the `vnelab` library, so compile with `--library`. From the repo root:

```bash
arduino-cli compile --fqbn arduino:avr:uno --warnings all --library samples/01_arduino/libraries/vnelab samples/01_arduino/04_pwm
```

Expected: no warnings, and `Sketch uses 4996 bytes (15%) of program storage space` with 208 bytes of global variables.

## Uploading

```bash
arduino-cli board list
arduino-cli upload -p <port> --fqbn arduino:avr:uno samples/01_arduino/04_pwm
```

`<port>` is the Port column for the Uno (`/dev/cu.usbmodem...` on a Mac, `/dev/ttyACM0` on the Spark). It changes with the USB socket, so look it up before each upload. Install and port notes are in [setup.md](../setup.md).

## Running

The Uno runs the sketch as soon as the upload finishes. The LED brightens and dims once per 34 s. To record a run (close the serial monitor first: it shares the port), 36 s covers a full staircase:

```bash
uv sync --extra hardware
uv run vnelab-log <port> --seconds 36 --out samples/01_arduino/04_pwm/data/run.csv
```

To read the meter at leisure, set `kHoldValue` in the sketch to a value from 0 to 255 and upload: the board holds that value until it is reset. `-1` runs the staircase again.

Then replay the run, with no board attached, and check your meter readings against the model. `--supply` is the pin's high level: read the `D11` column with `kHoldValue` at 255 (it is about 0.03 V below the `5V` socket). `--meter VALUE=VOLTS` is a reading at that held value:

```bash
uv sync
uv run python samples/01_arduino/04_pwm/main.py
uv run python samples/01_arduino/04_pwm/main.py --supply 4.64 --meter 60=1.09 --meter 120=2.14 --meter 180=3.26 --meter 255=4.64
uv run --extra plot python samples/01_arduino/04_pwm/main.py --save samples/01_arduino/04_pwm/images/04_pwm_run.png
```

If you change `kPrescaler` in the sketch, pass the same number as `--prescaler`. `main.py` exits 0 for a good run. It exits 1 if a channel is missing, there are fewer than 5 distinct levels, no frequency was measured, a duty error is above 0.02, the frequency is more than 2 percent off the model, or a meter reading is more than 0.1 V from the model. It exits 2 for a missing file, a bad `--prescaler` or `--supply`, or a missing matplotlib for `--save`.

## Expected Output

On the Uno: the LED brightens over about 17 s and dims over the next 17 s, one level a second, and the loopback reports the same staircase. A few lines in the middle of the run:

```
pwm:120,duty:0.470,freq_hz:493.1,high_us:954,low_us:1074
pwm:135,duty:0.530,freq_hz:493.1,high_us:1074,low_us:954
pwm:255,duty:1.000,freq_hz:0.0,high_us:0,low_us:0
```

From `main.py`, on the committed run (36 s, 145 lines, none bad) and the meter readings below:

```
run.csv: 145 lines over 36.0 s, 4.0 lines/s
 level  lines   duty  expect   error
     0      6  0.000   0.000  +0.000
    15     12  0.059   0.059  -0.000
    30     11  0.119   0.118  +0.001
    45      8  0.178   0.176  +0.002
    60      8  0.235   0.235  -0.000
    75      8  0.293   0.294  -0.001
    90      8  0.352   0.353  -0.001
   105      8  0.411   0.412  -0.001
   120      8  0.471   0.471  +0.001
   135      8  0.530   0.529  +0.001
   150      8  0.589   0.588  +0.001
   165      8  0.648   0.647  +0.001
   180      8  0.707   0.706  +0.001
   195      8  0.763   0.765  -0.002
   210      8  0.823   0.824  -0.001
   225      8  0.882   0.882  -0.000
   240      8  0.941   0.941  -0.001
   255      4  1.000   1.000  +0.000
worst duty error -0.002 at pwm 195
frequency: median 492.9 Hz over 135 lines, model 490.2 Hz at prescaler 64, error +0.6 percent
meter check, supply 4.64 V:
  pwm  60: predicted  1.09 V, meter  1.09 V, error -0.00 V  ok
  pwm 120: predicted  2.18 V, meter  2.14 V, error -0.04 V  ok
  pwm 180: predicted  3.28 V, meter  3.26 V, error -0.02 V  ok
  pwm 255: predicted  4.64 V, meter  4.64 V, error +0.00 V  ok
```

What it says:

- **Duty.** The Uno's measurement of its own pin is within 0.002 of `value / 255` at every level, which is about 4 us on the 2.04 ms period. The two lines at the start and the end of the run at level 0 are the held-low level.
- **Frequency.** The median is 492.9 Hz against the 490.2 Hz model, 0.6 percent high. The model assumes an exact 16 MHz clock. The size of the gap is what a Uno's clock tolerance would give, but this run did not measure the clock.
- **Meter.** Read with the meter on the `D11` column and the board holding each value, the average voltage is the duty times the pin's high level to within 0.04 V (a 1 to 2 percent error): 1.09, 2.14 and 3.26 V at 60, 120 and 180. At 255 the column reads 4.64 V while the `5V` socket reads 4.67 V: the pin drops about 0.03 V when it drives the LED.
- **A wrong supply gives a wrong error.** The first model used 4.5 V, read through a wire to the breadboard, and put the readings at 60, 120 and 180 0.02 to 0.09 V above the model. The 4.64 V figure comes from the `D11` column held at 255, the real high level.
- **Measuring across a change.** An earlier version of the sketch wrote the new level and measured at once. The first line of each level then mixed the old high time with the new low time, for example `pwm:60,duty:0.189,high_us:360,low_us:1548`. A new compare value takes effect at the next timer cycle, so the sketch now writes the next level at the end of the previous line.

The line the board prints has five channels:

| Label | Meaning | Unit |
|---|---|---|
| `pwm` | the `analogWrite` value | 0 to 255 |
| `duty` | the fraction of a period the pin was high, measured | 0 to 1 |
| `freq_hz` | the PWM frequency, measured | Hz |
| `high_us` | one high pulse | microseconds |
| `low_us` | one low gap | microseconds |

At `pwm` 0 and 255 the pin is held low or high and has no edges: `freq_hz`, `high_us` and `low_us` read 0, and `duty` is the level read back. Anywhere else, a 0 would mean `pulseIn()` saw no pulse.

The model at prescaler 64, with the measured high level of 4.64 V, next to the meter and the loopback on the bench:

| `analogWrite` | Duty | High pulse (model) | High pulse (loopback) | Average (model) | Average (meter) |
|---|---|---|---|---|---|
| 60 | 0.235 | 480 us | 474 to 481 us | 1.09 V | 1.09 V |
| 120 | 0.471 | 960 us | 954 to 961 us | 2.18 V | 2.14 V |
| 180 | 0.706 | 1440 us | 1434 to 1435 us | 3.28 V | 3.26 V |
| 255 | 1.000 | held high | no edges | 4.64 V | 4.64 V |

## Try It (quick checklist)

Write each prediction down before you measure it, then compare.

1. **Average volts.** Meter on DC volts, red probe on the `D11` column, black on `GND`. Set `kHoldValue` to 255 and read the high level. Then set it to 60, 120 and 180, predict each reading as duty times that high level, and read the meter. Where do the readings differ from the model, and by how much? Check with `main.py --supply <high level> --meter 60=<reading> ...`.
2. **The ends.** At `analogWrite` 0 and 255 the meter should read 0 V and the supply. Why can the Uno not print a frequency there?
3. **Brightness is not linear.** Watch the LED while the level steps up. Half duty looks well over half as bright. Perceived brightness is roughly a power law of the light's intensity, the same reason graphics applies a gamma curve. PWM duty is linear in light energy.
4. **Frequency.** Set `kPrescaler` to 1024, upload: 30.6 Hz. The LED visibly flickers and the meter wobbles, because the meter's reading is itself a slow sample. Then try 8 (3.9 kHz) and 1 (31.4 kHz). Predict `freq_hz` first. `pulseIn()` counts in software, so at a 32 us period its resolution is coarse: see what `main.py` says about the error. Put 64 back.
5. **Meter check in Python.** Run `main.py --supply <your 5V reading> --meter 128=<your reading>` and look at the error it prints.
6. **RC filter (optional).** Build 10k from the `D11` column to a new column, and the capacitor from that column to `GND` (an electrolytic has a stripe on the minus side: minus to `GND`). Meter on the new column. Predict the settling time (about 5 x R x C, so 0.5 s for 10 uF) and the ripple from [`rc_ripple_v`](../../../src/vertexnova/lab/pwm.py): the model gives about 25 mV at 490 Hz and 399 mV at 30.6 Hz for 10k and 10 uF at half duty. Then read the node at 30.6 Hz: is it steadier than the bare pin was?
7. **Edit the sketch.** Change `kStep` or the number of levels and check that `main.py` still accepts the run.

## Key Concepts

- **PWM**: a pin that is fully on or fully off, switched fast enough that the load sees only the average. A motor, an LED and a meter all low-pass filter it, each in its own way.
- **Duty cycle**: the fraction of each period the pin is high. Average voltage is duty x supply.
- **Frequency**: how many periods per second. Too low and the load follows the pulses (a flicker, a meter that wobbles, a motor that stutters). Too high wastes switching losses and may exceed what the load can follow.
- **Phase-correct PWM**: the Uno's default on Timer2 counts 0 to 255 and back, so one period is 510 counts. Fast PWM (Timer0, `D5` and `D6`) counts 0 to 255 only, which is why those pins run at 976.6 Hz.
- **Settling**: a new compare value is latched at the next timer cycle. Measuring right after `analogWrite()` can span the old and new duty, so write the next value ahead of when you measure it.
- **Held levels**: `analogWrite(0)` and `analogWrite(255)` set the pin low or high with the timer disconnected. No edges, no frequency.
- **Measuring with `pulseIn()`**: it waits for a pulse to end, waits for the next to start, then counts its length in a software loop. Its resolution is a few microseconds, and the `millis()` interrupt can land inside a pulse and add a few more. That is about 1 percent of a 2 ms pulse and a large fraction of a 2 us one.
- **RC filter**: a resistor and a capacitor to ground. The capacitor charges while the pin is high and drains while it is low. A larger R x C gives a smoother voltage and a slower response. It is how PWM becomes a real analog voltage.
- **Output pin current**: a pin is good for about 20 mA. A motor needs a driver, not a pin: that is task 08.

## Code Structure

- [`04_pwm.ino`](04_pwm.ino): the sketch. It writes a staircase of levels from a `millis()` schedule, reads `D11` back on `A1` with `pulseIn()`, and prints through `TelemetryLine`. `kPrescaler` picks the Timer2 clock, and `kHoldValue` holds one value for meter readings.
- [`main.py`](main.py): replays `data/run.csv` and checks meter readings. Run it with `--csv` for another file.
- [`pwm.py`](../../../src/vertexnova/lab/pwm.py): `duty_from_value`, `average_volts`, `pwm_frequency_hz`, and the RC helpers, tested in [`test_pwm.py`](../../../tests/test_pwm.py).
- [`serial_log.py`](../../../src/vertexnova/lab/serial_log.py) and [`plot.py`](../../../src/vertexnova/lab/plot.py): the logger and plotter from 02 and 03.
- [`images/`](images/): the schematic and the wiring diagram.

Format the sketch with `python3 scripts/formatter.py --file samples/01_arduino/04_pwm/04_pwm.ino`. CI compiles and format-checks every sketch under `samples/`, passing `--library samples/01_arduino/libraries/vnelab`.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| The LED never lights | The jumper is still on `A2`, not `D11`, or the LED is the wrong way round (long leg to the `D11` column). |
| The LED is on at full brightness and does not ramp | `D11` is wired to `5V` by mistake, or the sketch is not this one. |
| `freq_hz` and the widths are always 0, `duty` is 0, but the LED lights | The loopback wire is missing or in the wrong socket. It must be in `A1`, not `A0`. The sketch reads only `A1`. |
| `duty` jumps around | `A1` is floating or on the wrong node. |
| `freq_hz` far from 490 Hz | `kPrescaler` was changed. Pass the same `--prescaler` to `main.py`. |
| Meter reads wildly or flickers at 30 Hz | Expected: the meter samples a few times a second. Raise the frequency or add the RC filter. |
| Compile error `vnelab.h: No such file` | Add `--library samples/01_arduino/libraries/vnelab`. |
| Upload or port errors | Same as 00_blink: close the serial monitor, run `board list` again. |

## Where This Goes

- **Motors.** The enable pin of the H-bridge in [`08_dc_motor_hbridge`](../08_dc_motor_hbridge/README.md) is `D5`, a PWM pin like this. Duty becomes average motor voltage, so speed. A frequency in the audible range makes a motor whine, which is a reason to pick the fast timers.
- **Servos.** [`07_servo`](../07_servo/README.md) uses pulses too, but the width, not the average, carries the information: 1 to 2 ms inside a 20 ms frame.
- **Timing.** The fixed-rate loop in [`05_fixed_rate_loop`](../05_fixed_rate_loop/README.md) times a loop the way this sample times a pulse: by watching the clock.
- **Observation.** Measuring your own output with a spare input is a habit worth keeping. A signal you never read back is a signal you assume.

Next: [`05_fixed_rate_loop`](../05_fixed_rate_loop/README.md).
