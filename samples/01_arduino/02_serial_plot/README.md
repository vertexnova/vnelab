# 02 - Serial Plot

An Arduino Uno prints four numbers 50 times a second as `label:value,label:value` lines. On the host, `vnelab-log` stamps and saves them to a CSV and `vnelab-plot` checks and draws it. It is the first observation stream in vnelab: numbers leaving the body, with a timestamp, in a form a program can read.

## What This Sample Shows

1. **Serial print**: text over USB at 115200 baud. A character is 10 bits on the wire, so a 42-character line takes about 3.7 ms and the link tops out near 270 lines a second.
2. **A line format**: `sine:0.59,button:0,a1_v:2.51,vcc_v:4.88`. A colon after each label, a comma between parts, no space after the colon. The Arduino Serial Plotter reads it, and it is one `split` away from numbers.
3. **A fixed print rate without `delay()`**: a `millis()` schedule prints every 20 ms; the loop keeps running between prints.
4. **An ADC on a known voltage**: `a1_v` reads pin `A1`, moved between GND, 3V3 and 5V. `vcc_v` is the chip measuring its own supply.
5. **Physical AI step**: every robot dataset starts as logged telemetry, timestamped numbers from the body to the host. This CSV is the smallest version, and the parser that rejects a bad line is the first data-quality check.

## Circuit and Output

![Schematic](images/02_serial_plot_schematic.svg)
*Figure 1: The circuit. A probe wire on `A1` touches 5V, 3V3, GND, or nothing. The ADC reads the pin against the supply. The LED and button from 00 and 01 are unchanged and not drawn.*

![A logged run](images/02_serial_plot_run.png)
*Figure 2: One logged run, `data/run.csv`, 28.4 s. `sine` has a 2 s period. `button` is pressed once, near the start. `a1_v`: the open wire floats near 1.2 V, then reads 0.00 V on GND, 5.00 V on 5V and 3.38 V on 3V3; the slopes between are the wire moving. `vcc_v` is the chip's reading of its own supply.*

## Hardware and Wiring

- The 00 lamp and the 01 button, as wired; one jumper wire in `A1` with its other end loose; multimeter

![Wiring diagram](images/02_serial_plot_wiring.svg)
*Figure 3: Wiring. The 01_button circuit plus an orange probe wire in `A1` whose other end is loose.*

| # | From | To |
|---|---|---|
| 1 to 6 | | The 00_blink LED circuit and the 01_button wiring, unchanged |
| 7 | Uno `A1` | A jumper wire with its other end loose |

- Push the loose end into a socket on the POWER header for a solid level: `GND` (0 V), `3V3` (3.3 V), `5V` (5 V). A slip onto a neighbouring socket is harmless. Avoid `VIN`.
- Seat the wire. An end held in your fingers picks up your body's noise and reads a drifting voltage.
- Never connect `A1` to a pin the sketch drives as an output. `D4` is an input and `A2` is the lamp output.

## Building, Uploading, Running

From the repo root. Close any serial monitor before the logger opens the port:

```bash
arduino-cli compile --fqbn arduino:avr:uno --warnings all --library samples/01_arduino/libraries/vnelab samples/01_arduino/02_serial_plot
arduino-cli board list
arduino-cli upload -p <port> --fqbn arduino:avr:uno samples/01_arduino/02_serial_plot
arduino-cli monitor -p <port> -c baudrate=115200          # look at the raw lines, then close it
uv run --extra hardware vnelab-log <port> --seconds 30 --out samples/01_arduino/02_serial_plot/data/run.csv
uv run --extra plot vnelab-plot samples/01_arduino/02_serial_plot/data/run.csv --save run.png
```

Opening the port resets the Uno, so the logger waits two seconds, flushes, and drops the first line. Without `--save` or `--show`, `vnelab-plot` only checks and prints, and needs no matplotlib.

## Expected Output

Compile: `Sketch uses 5018 bytes (15%)`, `Global variables use 216 bytes (10%)`, no warnings. On the monitor, 50 lines a second such as `sine:0.98,button:0,a1_v:3.38,vcc_v:5.00`. `vnelab-plot` on the committed run (recorded before the sketch moved onto the vnelab library; the line is byte-for-byte the same):

```
run.csv: 1420 lines over 28.4 s, 50.0 lines/s
  sine     min     -1.00  max      1.00  mean      0.01
  button   min      0.00  max      1.00  mean      0.03
  a1_v     min      0.00  max      5.00  mean      2.74
  vcc_v    min      4.98  max      5.00  mean      5.00
```

The host stamps a line when it arrives, so the gaps carry USB and operating system jitter: 16 to 24 ms for a 20 ms schedule.

## Try It

1. **Rate limit.** Set `kPeriodMs` to `1`, upload, log 10 s. Predict the rate first: the link cannot carry 1000 lines a second, so `Serial.print` blocks and the loop slows to the wire rate.
2. **Wrong baud.** Run `vnelab-log` with `--baud 9600`. Predict what it prints: the parser rejects the garbage, so expect bad lines and few or no good ones.
3. **Levels.** Seat `A1` in `GND`, `5V`, `3V3`. Predict `a1_v`, then measure each socket with the meter. The committed run reads 3.38 V on 3V3: is the sketch's fixed 5 V reference wrong, or the 3V3 rail high? Measure both and decide.

## Key Concepts

### Arduino

- **Baud**: 115200 bits a second, 10 bits a character, so about 11520 characters a second, whatever you print.
- **Blocking print**: `Serial.print` copies into a 64-byte buffer and returns; when the buffer is full it waits. Print faster than the link and the print rate sets the loop rate.
- **A fixed schedule**: `last += kPeriodMs` keeps the average rate exact when one pass is late; `last = now` lets delays pile up.
- **Port reset**: opening the port toggles DTR, which resets the Uno. Lines from before the reset are stale, and the first line after it can be cut off.

### Circuit 101

- **Ratiometric ADC**: `analogRead` returns Vin / Vref x 1023, and the reference is the supply. A sagging supply shifts every reading, which is why `vcc_v` is in the line.
- **The internal reference**: the chip reads its 1.1 V bandgap against the supply: Vcc = 1.1 x 1023 / counts. The bandgap is only good to about 10 percent.
- **Floating input**: a pin with nothing on it has no defined level. Every input needs a driver or a pull.

## Code Structure

- [`02_serial_plot.ino`](02_serial_plot.ino): the sketch. `readSupplyV()` reads the bandgap once a second; `loop()` returns early until the next print time.
- [`TelemetryLine`](../libraries/vnelab/src/arduino/telemetry.h): writes the line on any `Print`, tested in [`telemetry_test.cpp`](../../../tests/cpp/arduino/telemetry_test.cpp).
- Host side: [`serial_log.py`](../../../src/vertexnova/lab/serial_log.py) (`vnelab-log`), [`plot.py`](../../../src/vertexnova/lab/plot.py) (`vnelab-plot`), [`telemetry.py`](../../../src/vertexnova/lab/telemetry.py) (parse, rate, stats, CSV) and [`diagnostics.py`](../../../src/vertexnova/lab/diagnostics.py) (`vnelab-diagnose`), tested in [`test_telemetry.py`](../../../tests/test_telemetry.py), [`test_plot.py`](../../../tests/test_plot.py) and [`test_diagnostics.py`](../../../tests/test_diagnostics.py). The line format any board can follow: [docs/telemetry.md](../../../docs/telemetry.md).
- [`data/run.csv`](data/run.csv): the recorded run. [`images/`](images/): the schematic, the plot, and the wiring diagram.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| `no good lines` | Wrong port or baud, another program holds the port, or the board runs another sketch. Close any monitor, run `board list`, upload again. |
| `pyserial is missing` or `matplotlib is missing` | Run `uv sync --extra hardware --extra plot`. |
| `a1_v` drifts or wanders | The wire is open, held in fingers, or not seated. Push it into a header socket. |

## Where This Goes

The recorder in `06_imitation` writes the same shape for a robot, and `02_raspberry_pi/05_rerun_telemetry` streams these lines live into Rerun.

Next: [`03_analog_pot`](../03_analog_pot/README.md).
