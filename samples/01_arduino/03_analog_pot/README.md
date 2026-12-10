# 03 - Analog Pot

An Arduino Uno reads a potentiometer on `A0` and prints one line 50 times a second: the raw ADC count, an average of 8 reads, the voltage, a knob angle, and that angle held still by a 2-degree hysteresis. It shows how a voltage becomes a number, how much of that number is noise, and how a number becomes an angle.

## What This Sample Shows

1. **A voltage divider you turn by hand**: with the outer legs on `5V` and `GND`, the wiper sits at the knob's fraction of 5 V.
2. **An ADC and its steps**: `analogRead()` returns 0 to 1023, so one count is 4.9 mV, about 0.26 degree on a 270-degree knob. Nothing finer exists.
3. **Noise and averaging**: the mean of 8 reads is quieter than one read, by about the square root of 8 (2.8) for independent noise.
4. **Calibration and hysteresis**: `deg` maps two measured end counts to 0 and the full angle; `shown` holds still until the angle moves 2 degrees.
5. **Physical AI step**: a robot joint reports its angle through a sensor like this. Counts to degrees through two measured points is the calibration the SO-101 needs in [`04_follower/04_calibrate`](../../04_follower/04_calibrate/README.md).

## Circuit and Output

![Schematic](images/03_analog_pot_schematic.svg)
*Figure 1: The circuit. The pot is one resistor between 5V and GND with a wiper that slides along it. The wiper goes to A0, where the ADC compares it with the supply.*

![One logged run](images/03_analog_pot_run.png)
*Figure 2: One 30 s run, a B50K pot, from [`data/run.csv`](data/run.csv). The knob goes end stop to end stop and back. The flat tops at 1023 and 0 are the ADC pinned at its limits; the flat stretch from about 16 s to 23 s is the knob held still.*

## Hardware and Wiring

- One linear potentiometer (`B` marking, or `103` for 10k), 1k to 100k, 10k preferred; three jumpers and two short wires; multimeter
- The 00 lamp and the 01 button can stay wired. Take the 02 probe wire out of `A1`.

Identify the pot first, USB unplugged, pot out of the circuit, meter on ohms ([`hardware/multimeter.md`](../../../hardware/multimeter.md)):

1. Try all three pairs of legs while turning the knob. The pair that does not change is the two outer legs; that reading is the pot's value. The leg left over is the wiper.
2. Park the knob mid-travel. A linear pot reads about half its value from the wiper to either outer leg; an audio (`A`) pot reads far from half. Take a linear one.
3. Write the value and taper in [`hardware/bom.md`](../../../hardware/bom.md).

![Wiring diagram](images/03_analog_pot_wiring.svg)
*Figure 3: Wiring. The pot's legs sit in three neighbouring columns. The outer legs go to the rails and the middle leg goes to A0. Only the connections in the table matter.*

| # | From | To |
|---|---|---|
| 1 | Uno `GND` | Breadboard blue rail (-) |
| 2 | Uno `5V` | Breadboard red rail (+) |
| 3 | Pot left leg column | Blue rail (-) |
| 4 | Pot right leg column | Red rail (+) |
| 5 | Uno `A0` | Pot middle leg (wiper) column |

- The wiper is the middle leg. Put `5V` or `GND` on it and turning the knob to one end joins `5V` to `GND` through zero ohm.
- Wired correctly, the track carries 5 V / 10k = 0.5 mA. Nothing gets warm.
- Before you power it, continuity between the `5V` and `GND` rails: no beep with the knob at either end.
- `A0` is an input. Never set it to `OUTPUT` with the pot wired. Do not use the meter's `10A` jack here.

## Building, Uploading, Running

From the repo root. Turn the knob slowly end to end, hold it still a few seconds in the middle, then wiggle it:

```bash
arduino-cli compile --fqbn arduino:avr:uno --warnings all --library samples/01_arduino/libraries/vnelab samples/01_arduino/03_analog_pot
arduino-cli board list
arduino-cli upload -p <port> --fqbn arduino:avr:uno samples/01_arduino/03_analog_pot
uv run --extra hardware vnelab-log <port> --seconds 30 --out samples/01_arduino/03_analog_pot/data/run.csv
uv run --extra plot vnelab-plot samples/01_arduino/03_analog_pot/data/run.csv --save run.png
```

## Expected Output

Compile: `Sketch uses 4466 bytes (13%)`, `Global variables use 213 bytes (10%)`, no warnings. With the knob parked, a line looks like `raw:819,avg:819.7,volts:4.01,deg:216.4,shown:216.3`. `vnelab-plot` on the committed run (recorded before the sketch moved onto the vnelab library; the line is the same):

```
run.csv: 1501 lines over 30.0 s, 50.0 lines/s
  raw      min      0.00  max   1023.00  mean    765.48
  avg      min      0.00  max   1023.00  mean    765.47
  volts    min      0.00  max      5.00  mean      3.74
  deg      min      0.00  max    270.00  mean    202.04
  shown    min      1.40  max    270.00  mean    201.68
```

This pot reaches 0 and 1023 at its stops, so the default calibration fits. `shown` never reads below 1.40: a move under the 2-degree band never shows.

## Try It

1. **The ends.** Turn to each end and note `avg`. Put the two numbers in `kCountsAtZeroDeg` and `kCountsAtFullDeg`, upload, and check `deg` now spans 0 to the full angle. Measure the real travel with a protractor for `kFullDeg`.
2. **Noise.** Park the knob. Predict the ratio of the spreads of `raw` and `avg`, then read both from a short log (`vnelab-plot` min and max).
3. **Ratiometric.** Measure `5V` to `GND` (say 4.80 V) and the wiper. Predict: the counts do not move with the supply, but `volts` is off by 5.00 / 4.80. Check it.

## Key Concepts

### Arduino

- **`analogRead()`**: 10 bits, 0 to 1023, about 0.1 ms a read. Eight reads cost under 1 ms of the 20 ms period.
- **Two-point calibration**: deg = (counts - c0) / (c1 - c0) x full. Swap c0 and c1 and a pot wired backwards reads forwards.
- **Hysteresis**: the output follows the input only after it has moved far enough. A little accuracy for a still number; the reason a thermostat does not chatter.
- **`TelemetryLine`**: the line format of 02 as a library class, used by every sketch from here on.

### Circuit 101

- **Voltage divider**: two resistors in series split a voltage in proportion: Vout = Vin x R2 / (R1 + R2). The wiper picks the split point.
- **Quantization**: one count is 5 V / 1023 = 4.9 mV. A smaller change is invisible.
- **Ratiometric**: the ADC reads a fraction of the supply, so the supply cancels in the counts. Only `volts` needs a known supply.
- **Source resistance**: the ADC wants a source under about 10 kohm. A pot's is up to a quarter of its value, so keep it at or below 10k to 20k.

## Code Structure

- [`03_analog_pot.ino`](03_analog_pot.ino): the sketch. `kCountsAtZeroDeg`, `kCountsAtFullDeg`, `kFullDeg` and `kHysteresisDeg` are the knobs to change.
- [`TelemetryLine`](../libraries/vnelab/src/arduino/telemetry.h) from [`vnelab`](../libraries/vnelab/README.md), tested in [`telemetry_test.cpp`](../../../tests/cpp/arduino/telemetry_test.cpp).
- [`data/run.csv`](data/run.csv): the recorded run. [`images/`](images/): the schematic, the plot, and the wiring diagram.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| `raw` stuck at 0 or 1023 | The wiper is not on `A0`, or a rail is on the wiper. Meter on the wiper column: it must move. |
| `raw` jumps with the knob still | `A0` floats or a leg has no contact. Re-seat the pot. |
| The angle moves in uneven steps | An audio-taper pot (`A` marking). Use a linear one. |

## Where This Goes

The SG90 in [`07_servo`](../07_servo/README.md) has a pot like this on its output shaft; its own controller reads it as the joint angle.

Next: [`04_pwm`](../04_pwm/README.md).
