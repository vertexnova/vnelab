# 04 - PWM

An Arduino Uno drives a PWM pin, `D11`, up and down a staircase of 17 levels, and measures its own pin back through a loopback wire to `A1`: duty cycle, frequency, and pulse widths, 4 lines a second. A multimeter on the same pin reads the average voltage. It shows how a digital pin makes an analog-looking output.

## What This Sample Shows

1. **Duty cycle**: `analogWrite(pin, v)` holds the pin high for `v / 255` of each period. The pin is only ever 0 V or the supply.
2. **Average voltage**: a slow load (an LED, a meter, a motor) sees duty x supply, not the swings.
3. **Frequency**: `D11` runs from Timer2 at 16 MHz / (prescaler x 510): 490.2 Hz at the default prescaler 64, 30.6 Hz to 31.4 kHz with `kPrescaler`.
4. **Measuring your own output**: a wire from `D11` back to `A1` lets `pulseIn()` time the high and low parts of the pin's own signal.
5. **Physical AI step**: PWM is how an action becomes power at a motor. The enable in [`08_dc_motor_hbridge`](../08_dc_motor_hbridge/README.md) is a PWM pin like this, and a policy's speed command ends as a duty cycle.

## Circuit and Output

![Schematic](images/04_pwm_schematic.svg)
*Figure 1: The circuit. Timer2 makes a square wave on D11. The LED, the 1k resistor, and the meter share that pin and see its average. A wire from the same node to A1 lets the Uno time its own pulses.*

![One logged run](images/04_pwm_run.png)
*Figure 2: One 36 s run, from [`data/run.csv`](data/run.csv): the staircase up and back down, with the duty, frequency and pulse widths the Uno measured on its own pin. At 0 and 255 the pin is held, so the frequency and widths read 0.*

## Hardware and Wiring

- The 00_blink LED and 1k resistor, with the LED jumper moved from `A2` to `D11` (`A2` cannot do PWM); one loopback jumper; multimeter
- The 01 button can stay wired. If the 03 pot is on the board, keep its legs out of the LED's columns.
- Optional filter: 10k ohm and one capacitor, 1 to 100 uF

![Wiring diagram](images/04_pwm_wiring.svg)
*Figure 3: Wiring. `D11`, the LED's long leg, the loopback wire and the meter's red probe share one column. Only the connections in the table matter.*

| # | From | To |
|---|---|---|
| 1 | Uno `GND` | Breadboard blue rail (-) |
| 2 | Uno `D11` | LED long leg (anode, +) column |
| 3 | LED short leg (cathode, -) column | 1k resistor, then the blue rail (-) |
| 4 | LED long leg column | Uno `A1` (the loopback) |

- `A1` and `D11` are on the same node: `A1` only listens.
- No wire may link the `D11` column to `5V` or to `GND`. A pin driven by `analogWrite` and shorted to the opposite level can be damaged.
- Check before powering: continuity from the `D11` column to each rail. Neither beeps: the resistor and the LED are in the way.

## Building, Uploading, Running

From the repo root. For meter readings, set `kHoldValue` to one value (0 to 255) and upload: the board holds it until reset.

```bash
arduino-cli compile --fqbn arduino:avr:uno --warnings all --library samples/01_arduino/libraries/vnelab samples/01_arduino/04_pwm
arduino-cli board list
arduino-cli upload -p <port> --fqbn arduino:avr:uno samples/01_arduino/04_pwm
uv run --extra hardware vnelab-log <port> --seconds 36 --out samples/01_arduino/04_pwm/data/run.csv
uv run --extra plot vnelab-plot samples/01_arduino/04_pwm/data/run.csv --save run.png
```

## Expected Output

Compile: `Sketch uses 5158 bytes (15%)`, `Global variables use 212 bytes (10%)`, no warnings. The LED brightens over about 17 s and dims over the next 17. Lines such as `pwm:120,duty:0.470,freq_hz:493.1,high_us:954,low_us:1074`. `vnelab-plot` on the committed run (recorded before the sketch moved onto the vnelab library; the line is the same):

```
run.csv: 145 lines over 36.0 s, 4.0 lines/s
  pwm      min      0.00  max    255.00  mean    120.62
  duty     min      0.00  max      1.00  mean      0.47
  freq_hz  min      0.00  max    493.10  mean    458.99
  high_us  min      0.00  max   1909.00  mean    903.61
  low_us   min      0.00  max   1914.00  mean    985.02
```

The model at prescaler 64 against the bench, with the pin's measured high level of 4.64 V. The measured frequency was 492.9 Hz, 0.6 percent above the 490.2 Hz model, about what a Uno's clock tolerance gives:

| `analogWrite` | Duty | High pulse, model | High pulse, loopback | Average, model | Average, meter |
|---|---|---|---|---|---|
| 60 | 0.235 | 480 us | 474 to 481 us | 1.09 V | 1.09 V |
| 120 | 0.471 | 960 us | 954 to 961 us | 2.18 V | 2.14 V |
| 180 | 0.706 | 1440 us | 1434 to 1435 us | 3.28 V | 3.26 V |
| 255 | 1.000 | held high | no edges | 4.64 V | 4.64 V |

## Try It

1. **Average volts.** Hold 255 and read the pin's high level. Then hold 60, 120 and 180, predict each meter reading as duty x that level, and measure.
2. **Frequency.** Set `kPrescaler` to 1024 (30.6 Hz): the LED flickers and the meter wobbles. Then 8 (3.9 kHz). Predict `freq_hz` first; `pulseIn()` counts in software, so a short period measures coarsely.
3. **RC filter.** 10k from the `D11` column to a new column, the capacitor from there to `GND` (stripe to `GND`). Predict the settling, about 5 x R x C (0.5 s for 10 uF), then compare the meter on the new column with the bare pin at 30.6 Hz.

## Key Concepts

### Arduino

- **Timers**: `D5` and `D6` share Timer0 with `millis()`, so changing their clock changes every delay. `D9` and `D10` belong to the Servo library's Timer1. `D3` and `D11` are on Timer2, which nothing else here needs.
- **Phase-correct PWM**: Timer2 counts 0 to 255 and back, 510 counts a period. Timer0's fast PWM counts up only, so `D5` and `D6` run at 976.6 Hz.
- **Held levels**: `analogWrite(0)` and `analogWrite(255)` set the pin low or high with the timer off: no edges, no frequency.
- **Settling**: a new compare value takes effect at the next timer cycle. The sketch writes the next level at the end of a line, so a measurement never spans two duties.

### Circuit 101

- **Average of a square wave**: Vavg = duty x Vhigh. 120 / 255 x 4.64 V = 2.18 V.
- **Low-pass load**: an LED to the eye, a meter, a motor's inductance all respond to the average when the frequency is high enough.
- **RC filter**: the capacitor charges while the pin is high and drains while low. A larger R x C is smoother and slower.
- **Pin current**: about 20 mA a pin. A motor needs a driver, not a pin: task 08.

## Code Structure

- [`04_pwm.ino`](04_pwm.ino): the sketch. `kPrescaler` picks the Timer2 clock, `kHoldValue` holds one value. `D11` is `pins::kMotorBIn2`, free until the bridge arrives in 08.
- [`TelemetryLine`](../libraries/vnelab/src/arduino/telemetry.h) and [`pin_map.h`](../libraries/vnelab/src/arduino/pin_map.h) from [`vnelab`](../libraries/vnelab/README.md), tested in [`tests/cpp/arduino/`](../../../tests/cpp/arduino/).
- [`data/run.csv`](data/run.csv): the recorded run. [`images/`](images/): the schematic, the plot, and the wiring diagram.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| The LED never lights | The jumper is still on `A2`, or the LED is the wrong way round. |
| `freq_hz` and the widths always 0, but the LED lights | The loopback is missing or in `A0`. It must be in `A1`. |
| Meter reads wildly or flickers | Expected at 30 Hz: the meter samples a few times a second. Raise the frequency or add the RC filter. |

## Where This Goes

[`07_servo`](../07_servo/README.md) uses pulses too, but there the width, not the average, carries the command: 1 to 2 ms inside a 20 ms frame.

Next: [`05_fixed_rate_loop`](../05_fixed_rate_loop/README.md).
