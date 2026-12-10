# 03 - Analog Pot

An Arduino Uno reads a potentiometer on `A0` and prints one line 50 times a second: the raw ADC count, an average of 8 reads, the voltage, a knob angle in degrees, and the angle held still by a 2-degree hysteresis. It shows how a voltage becomes a number, how much of that number is noise, and how a number becomes an angle.

## What This Sample Shows

1. **A voltage divider you turn by hand**: with the outer legs on `5V` and `GND`, the wiper sits at the knob's fraction of 5 V.
2. **An ADC and its steps**: `analogRead()` returns 0 to 1023, so one count is 5 V / 1023 = 4.9 mV, and one count is about 0.26 degree on a 270-degree knob. Nothing finer exists.
3. **Noise and averaging**: the last bit or two of a reading flicker. The mean of 8 reads is quieter than a single read: for independent noise, by about the square root of 8, so near 2.8 times.
4. **Calibration**: `deg` comes from two measured points, the counts at each end of the travel, not from a datasheet. A pot that never reaches 0 or 1023 still maps its real ends to 0 and the full angle.
5. **Hysteresis**: `shown` holds its value until the angle moves 2 degrees, so a still knob prints one number. The price is a staircase of 2-degree steps on a slow turn.
6. **Ratiometric reading**: the ADC compares the wiper with the supply. With the knob still, a change in the supply moves the wiper voltage in proportion, so the counts stay put. `volts` is computed as `avg * 5 / 1023` with a fixed 5 V, so it does not follow the supply and becomes inaccurate when the supply is not 5 V.
7. **A first firmware library**: the line comes from `TelemetryLine` in [`firmware/libraries/VneLab`](../../../firmware/libraries/VneLab/src/telemetry.h), the module that graduated out of 02 now that two sketches print telemetry.
8. **A replay in Python**: [`main.py`](main.py) reads a logged run and reports the end counts, the stillest second, and what averaging and hysteresis bought. It checks a recording, not your pot.
9. **Link to physical AI**: a robot joint reports its angle through a sensor like this one. Turning counts into degrees with two measured points is the calibration the SO-101 needs in [`04_follower/04_calibrate`](../../04_follower/04_calibrate/README.md).

## Circuit and Output

![Schematic](images/03_analog_pot_schematic.svg)
*Figure 1: The circuit. The pot is one resistor between 5V and GND with a wiper that slides along it. The wiper goes to A0, where the ADC compares it with the supply.*

![One logged run](images/03_analog_pot_run.png)
*Figure 2: One 30 s run on the bench, a B50K pot, from [`data/run.csv`](data/run.csv). The knob goes from one end stop to the other and back. The flat tops at 1023 and 0 counts are the ADC pinned at its limits, and the long flat stretch from about 16 s to 23 s is the knob held still.*

## Meet the Potentiometer

A potentiometer is a resistive track between its two outer legs, with a wiper (the middle leg) that slides along it as the knob turns. The track is one fixed resistance, whatever the knob says: a 10k pot reads 10k between the outer legs at every angle. With the outer legs on 5 V and GND, the wiper reads the knob position as a fraction of 5 V.

### Reading the markings

| Marking | Meaning |
|---|---|
| `B10K` or `103` | 10 kohm, linear. This is the right kind. `103` is 10 x 10^3 ohm. |
| `B1K` or `102` | 1 kohm, linear |
| `B100K` or `104` | 100 kohm, linear |
| `A10K` or `A103` | 10 kohm, audio (logarithmic). The angle does not map to a straight line. Not for this sample. |
| no marking | measure it, below |

The legs carry no labels. The ohm sign on the part is the value, not a pin name. In the wiring diagram, `GND`, `wiper` and `5V` are names for the connections, not print on the pot. The middle leg is the wiper, and the two outer legs are interchangeable: swapping them only reverses the direction.

Use a linear pot between 1k and 100k, as close to 10k as you have. The ADC wants a source under about 10 kohm, and a pot's source resistance is up to a quarter of its value: 2.5k for a 10k pot, 25k for a 100k one, which adds a little error.

### Identify a pot with the meter

Do this on the bench, with the USB cable unplugged and the pot out of the circuit. The meter basics are in [`hardware/multimeter.md`](../../../hardware/multimeter.md).

1. Black lead in `COM`, red lead in `V ohm mA`, dial on the 20k ohm range. If the display shows `1` or `OL`, turn up to 200k. A 50k pot needs the 200k range.
2. Hold the pot with its legs toward you. Put the probes on two legs, turn the knob through its whole travel, and watch the reading. Try all three pairs.
3. The pair whose reading does not change is the two outer legs. That reading is the pot's value (within 20 percent is normal for a pot). The leg left over is the wiper, normally the middle one.
4. Wiper to one outer leg goes from about 0 to the full value as you turn. Wiper to the other outer leg goes the opposite way. At any angle the two readings add up to the outer-leg value.
5. Set the knob to the middle of its travel. A linear pot reads about half the value from the wiper to either outer leg. An audio pot reads far from half, often under 20 percent on one side. If yours is audio, take another pot.

Write the value and taper of the pot you use in [`hardware/bom.md`](../../../hardware/bom.md).

### The two-knob part

A part with two knobs in one body is two potentiometers on one frame: six legs, and each group of three behaves as above. This sample uses one knob. The second is for a later two-axis input.

### In the circuit

Power the circuit, set the meter to DC volts (20 V range), black lead on the `GND` rail and red lead on the wiper column. You read 0 to about 5 V as you turn. That number is what `volts` prints.

### Safety

- The wiper is the middle leg. Put `5V` or `GND` on it and turning the knob to one end joins `5V` to `GND` through zero ohm.
- Wired correctly, the current through the track is 5 V / 10k = 0.5 mA. Nothing gets warm.
- Before you power it, meter on continuity between the `5V` rail and the `GND` rail: no beep with the knob at either end.
- `A0` is an input. Never set it to `OUTPUT` with the pot wired.
- Do not use the `10A` jack of the meter in this sample.

## Hardware

- Arduino Uno and a USB data cable
- Breadboard and three jumper wires (`5V`, `GND`, `A0`) and two short wires for the outer legs
- One linear potentiometer with three legs, 1k to 100k, 10k preferred
- Multimeter (see [`hardware/multimeter.md`](../../../hardware/multimeter.md))

The 00 lamp on `A2` and the 01 button on `D4` can stay wired. The sketch drives the lamp pin `LOW` and pulls `D4` up, so neither affects the reading. Take the 02 probe wire out of `A1`.

### Wiring

Unplug the USB cable before you move a wire. `A0` is on the ANALOG IN header, next to the POWER header.

![Wiring diagram](images/03_analog_pot_wiring.svg)
*Figure 3: Wiring. The pot's three legs sit in three neighbouring columns. The outer legs go to the rails and the middle leg goes to A0. Your layout can differ: only the connections in the table matter.*

| # | From | To |
|---|---|---|
| 1 | Uno `GND` | Breadboard blue rail (-) |
| 2 | Uno `5V` | Breadboard red rail (+) |
| 3 | Pot left leg column | Blue rail (-) |
| 4 | Pot right leg column | Red rail (+) |
| 5 | Uno `A0` | Pot middle leg (wiper) column |

- Swap rows 3 and 4 and the angle runs from full to zero as you turn clockwise. The sketch's calibration can follow it: see Try It.
- A pot with wide-spaced legs or solder lugs does not fit a breadboard. Use jumper wires with clips on the legs, or solder short wires on.
- No wire may link the red rail to the blue rail. Continuity across the rails must not beep at either end of the knob.

## Building

The sketch uses the `VneLab` library from this repo, so compile with `--library`. From the repo root:

```bash
arduino-cli compile --fqbn arduino:avr:uno --warnings all --library firmware/libraries/VneLab samples/01_arduino/03_analog_pot
```

Expected: no warnings, and `Sketch uses 4304 bytes (13%) of program storage space` with 209 bytes of global variables.

## Uploading

```bash
arduino-cli board list
arduino-cli upload -p <port> --fqbn arduino:avr:uno samples/01_arduino/03_analog_pot
```

`<port>` is the Port column for the Uno (`/dev/cu.usbmodem...` on a Mac, `/dev/ttyACM0` on the Spark). It changes with the USB socket, so look it up before each upload. Install and port notes are in [setup.md](../setup.md).

## Running

The Uno runs the sketch as soon as the upload finishes. Watch it in the Arduino Serial Plotter at 115200 baud, or record a run. Close the plotter or monitor first: they share the port. Turn the knob slowly end to end, hold it still for a few seconds in the middle, then wiggle it a little:

```bash
uv sync --extra hardware
uv run vnelab-log <port> --seconds 30 --out samples/01_arduino/03_analog_pot/data/run.csv
```

Then replay it, with no board attached:

```bash
uv sync
uv run python samples/01_arduino/03_analog_pot/main.py
uv run --extra plot python samples/01_arduino/03_analog_pot/main.py --save samples/01_arduino/03_analog_pot/images/03_analog_pot_run.png
```

`main.py` exits 0 for a good run. It exits 1 if a channel is missing, the run spans less than a second, `avg` leaves the range 0 to 1023, or the knob covered less than 80 percent of that range. It exits 2 if the file is missing or matplotlib is missing for `--save`.

## Expected Output

On the Uno: the sketch prints about 50 lines a second as soon as the upload finishes. With the knob parked, one line looks like this:

```
raw:819,avg:819.7,volts:4.01,deg:216.4,shown:216.3
```

Turning the knob moves all five numbers together. At one end stop `raw` reads 1023 (5.00 V, 270 degrees), at the other 0. `raw` ticks by a count or so while the knob is still, `avg` moves less, and `shown` holds one value.

From `main.py`, on the committed run (a B50K pot, 30 s, recorded as logged):

```
run.csv: 1501 lines over 30.0 s, 50.0 lines/s
  raw      min     0.00  max  1023.00  mean   765.48
  avg      min     0.00  max  1023.00  mean   765.47
  volts    min     0.00  max     5.00  mean     3.74
  deg      min     0.00  max   270.00  mean   202.04
  shown    min     1.40  max   270.00  mean   201.68
ends seen: 0.0 and 1023.0 counts (ideal 0 and 1023)
suggested calibration: counts at the two ends 0.0 and 1023.0, over 270 degrees
  0.264 degrees per count (one step of the ADC)
stillest 1 s window (not pinned at an end) starts at 20.1 s (50 lines)
  noise (std, counts): raw 0.48, avg 0.16
  changes in that window: deg 18, shown 0 of 49 steps
  changes over the whole run: deg 1047, shown 322
```

What it says:

- **Ends.** This pot reaches 0 and 1023 counts at its two stops, so the default calibration already fits. A pot that stops short would show other numbers here. The 270 degrees is the sketch's assumed travel: nobody has measured it with a protractor yet.
- **Noise.** In the stillest second, one raw read has a spread of 0.48 counts and the mean of 8 has 0.16: a factor of 3.0, close to the square root of 8 (2.8) that independent noise would give. The window skips stretches pinned at 0 or 1023, because a clipped signal has no noise.
- **Hysteresis.** In that window `deg` changed 18 times in 49 steps and `shown` never did. Over the whole run `shown` changed 322 times against 1047 for `deg`, and its minimum is 1.40 degrees, not 0: a move under the 2-degree band never shows. That is the price of a still number.
- **Rate.** The host saw 50.0 lines a second. The first two lines are 4 ms apart, one stale line left from the reset, kept as recorded.

The line the board prints has five channels:

| Label | Meaning | Unit |
|---|---|---|
| `raw` | one ADC sample | counts, 0 to 1023 |
| `avg` | mean of 8 samples | counts |
| `volts` | `avg` x 5 / 1023, assuming a 5 V reference | V |
| `deg` | `avg` through the two-point calibration | degrees |
| `shown` | `deg`, held until it moves by 2 degrees | degrees |

## Try It (quick checklist)

Write each prediction down before you measure it, then compare.

1. **Volts against the meter.** Park the knob. Measure the wiper column against `GND` on DC volts and compare with `volts`. They should agree within a few percent. The reading of the `5V` pin on the meter tells you how far the sketch's 5 V is off.
2. **The ends.** Turn the knob to each end and note `avg`. The committed run reaches 0 and 1023, but a pot often stops short. Put the two numbers in `kCountsAtZeroDeg` and `kCountsAtFullDeg`, upload, and check that `deg` now reaches 0 and the full angle. `main.py` prints the end counts of a recording as a starting point.
3. **The travel.** `kFullDeg` is 270, a typical figure. Print a protractor, turn the knob end to end against it, and put your real number in the sketch.
4. **Backwards.** Swap the two outer legs (power off first). `deg` now falls as you turn clockwise. Swap `kCountsAtZeroDeg` and `kCountsAtFullDeg` and it rises again.
5. **Noise.** Leave the knob alone and compare `raw` with `avg` in the plotter. Predict the ratio of their spreads, then read it from `main.py`.
6. **Hysteresis.** Set `kHysteresisDeg` to 0 and upload: `shown` now flickers with `deg`. Then try 0.5, 2 and 10. Predict which value makes a slow turn look like a staircase.
7. **Ratiometric.** Measure the `5V` pin against `GND` with the meter: say it reads 4.80 V. Park the knob and measure the wiper too. The wiper reading is the knob's fraction of 4.80 V, and `volts` is the same fraction of 5 V. Predict the ratio of the two, then check it. The counts do not care about the supply, only `volts` does.
8. **Replay.** Record a second run with a different motion, such as slow turns only, and run `main.py --csv` on it. Compare the noise of the stillest second with the first run.

## Key Concepts

- **Voltage divider**: two resistors in series split a voltage in proportion to their sizes. The wiper picks the split point.
- **ADC**: the Uno's converter has 10 bits, so 1024 levels between 0 V and the reference. The 1023 in `5 / 1023` is the top code.
- **Quantization**: the steps of the ADC. The smallest change you can see is one count. A smaller change in the knob is invisible.
- **Noise and averaging**: random error shrinks as the square root of the number of reads. Eight reads cost under a millisecond here and buy a factor of about 2.8. It does not remove a steady error.
- **Calibration**: a linear map from counts to degrees through two measured points. The same shape serves any angle sensor.
- **Hysteresis**: the output follows the input only after the input has moved far enough. It trades a little accuracy for stability. It is also why a thermostat does not chatter.
- **Ratiometric**: the reading is a fraction of the supply, so the supply cancels out, and only the volts figure needs a known supply.
- **Source resistance**: the ADC input needs a source that can charge a small capacitor in microseconds. A pot gives its value divided by four at worst, so keep it at or below about 10k to 20k.

## Code Structure

- [`03_analog_pot.ino`](03_analog_pot.ino): the sketch. It reads `A0` eight times every 20 ms from a `millis()` schedule and prints through `TelemetryLine`. The constants `kCountsAtZeroDeg`, `kCountsAtFullDeg`, `kFullDeg`, `kHysteresisDeg` are the knobs to change.
- [`main.py`](main.py): replays `data/run.csv`. Run it with `--csv` for another file.
- [`analog.py`](../../../src/vertexnova/lab/analog.py): `counts_to_volts`, `PotCalibration`, `Hysteresis`, and the noise helpers: the same rules as the sketch, tested in [`test_analog.py`](../../../tests/test_analog.py).
- [`serial_log.py`](../../../src/vertexnova/lab/serial_log.py) and [`plot.py`](../../../src/vertexnova/lab/plot.py): the logger and the plotter from 02, now in the package because 03 uses them too. The `vnelab-log` command runs the logger.
- [`firmware/libraries/VneLab`](../../../firmware/libraries/VneLab/library.properties): the Arduino library with `TelemetryLine`, and a small example.
- [`images/`](images/): the schematic and the wiring diagram.

Format the sketch with `python3 scripts/formatter.py --file samples/01_arduino/03_analog_pot/03_analog_pot.ino`. CI compiles and format-checks every sketch under `samples/` and `firmware/`, passing `--library firmware/libraries/VneLab`.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| `raw` stuck at 0 | The wiper is not on `A0`, or the pot's `GND` leg is the wiper. Meter on the wiper column: it must move. |
| `raw` stuck at 1023 | The `5V` leg is on the wiper, or `A0` touches `5V`. |
| `raw` jumps around with the knob still | `A0` is not wired and floats, or a leg has no contact. Re-seat the pot. |
| `deg` runs backwards | The outer legs are the other way round. Swap them or swap the two calibration counts. |
| `deg` never reaches 0 or the full angle | The ends are not at 0 and 1023. Measure them and set the calibration. |
| The angle moves in uneven steps | The pot is audio taper (`A` marking). Use a linear one. |
| Compile error `VneLab.h: No such file` | Add `--library firmware/libraries/VneLab`. |
| Upload or port errors | Same as 00_blink: close the serial monitor, run `board list` again. |

## Where This Goes

- **Firmware.** `TelemetryLine` is the first module of the [`VneLab` library](../../../firmware/README.md). Every later sketch that prints numbers uses it.
- **Inside a servo.** The SG90 in [`07_servo`](../07_servo/README.md) and [`10_two_joint_arm`](../10_two_joint_arm/README.md) has a pot like this one on its output shaft. Its own controller reads it as the joint angle and closes the loop.
- **Calibration.** The two-point map here is the idea behind [`04_follower/04_calibrate`](../../04_follower/04_calibrate/README.md): find the counts at known angles, then convert.
- **Observation.** A noisy, quantized, ratiometric reading is typical of every sensor a robot has. Filtering, hysteresis and calibration come back for the ultrasonic sensor in 09 and the IMU on the Pi.

Next: [`04_pwm`](../04_pwm/README.md).
