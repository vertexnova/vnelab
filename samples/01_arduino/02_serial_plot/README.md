# 02 - Serial Plot

An Arduino Uno prints four numbers 50 times a second as `label:value,label:value` lines. A Python script on the host logs them to a CSV and plots them. It is the first observation stream in vnelab: numbers leaving the body, with a timestamp, in a form a program can read.

## What This Sample Shows

1. **Serial print**: `Serial.print` sends text over USB at 115200 baud. Each character is 10 bits on the wire (start, 8 data, stop), so a 42-character line takes about 3.7 ms and the link tops out near 270 such lines a second.
2. **A line format**: `sine:0.59,button:0,a1_v:2.51,vcc_v:4.88`. A colon after each label, a comma between parts, no space after the colon. The Arduino Serial Plotter reads this format, and it is trivial to parse on the host.
3. **A fixed print rate without `delay()`**: a `millis()` schedule prints every 20 ms. The loop keeps running between prints.
4. **An ADC on a known voltage**: `a1_v` reads pin `A1`. Moved between GND, 3V3 and 5V it gives three levels you can check with a multimeter. `vcc_v` is the chip measuring its own supply.
5. **Logging**: [`log_serial.py`](log_serial.py) stamps each line with host time, counts lines it cannot parse, and writes a CSV. [`main.py`](main.py) replays a CSV, prints the rate and per-channel statistics, and plots it.
6. **Link to physical AI**: every robot dataset starts as logged telemetry, timestamped numbers from the body to the host. This CSV is the smallest version of that, and the parser that rejects a bad line is the first data-quality check.

## Circuit and Output

![Schematic](images/02_serial_plot_schematic.svg)
*Figure 1: The circuit. A probe wire on `A1` touches 5V, 3V3, GND, or nothing. The ADC reads the pin against the supply, and the sketch prints the result as `a1_v`. The LED and button from 00 and 01 are unchanged and not drawn.*

![A logged run](images/02_serial_plot_run.png)
*Figure 2: The output, one logged run, `data/run.csv`, 28.4 s. `sine` is the sketch's own signal, period 2 s. `button` is pressed once, near the start. `a1_v`: the open wire floats near 1.2 V and wanders as it is handled, then reads 0.00 V on a GND socket, 5.00 V on the 5V socket and 3.38 V on the 3V3 socket; the slopes between are the wire moving. `vcc_v` is the chip's reading of its own supply.*

## Hardware

- Arduino Uno and a USB data cable
- The 00 lamp circuit and the 01 button, as wired. The sketch only reads the button
- One jumper wire in `A1`, with the other end loose
- Multimeter (see [`hardware/multimeter.md`](../../../hardware/multimeter.md))

No new parts. What each signal needs:

| Signal | Source | Needs |
|---|---|---|
| `sine` | computed from `millis()` | nothing |
| `button` | the `D4` button from 01, raw (1 = pressed) | already wired |
| `a1_v` | pin `A1`, in volts | the one jumper wire |
| `vcc_v` | the chip measures its supply against its internal 1.1 V reference | nothing. Rough: the reference is only good to about 10 percent, so compare with your multimeter |

### Wiring

![Wiring diagram](images/02_serial_plot_wiring.svg)
*Figure 3: Wiring. The circuit is the one from 01_button, plus an orange probe wire in `A1` whose other end is loose.*

| # | From | To |
|---|---|---|
| 1 to 6 | | The 00_blink LED circuit and the 01_button wiring, unchanged |
| 7 | Uno `A1` | A jumper wire with its other end loose |

- Open, the loose end floats and `a1_v` wanders. Push it into a socket on the Uno POWER header for a solid level: `GND` for 0 V, `3V3` for 3.3 V, `5V` for 5 V. The wire only connects `A1` to whatever you touch, so a slip onto a neighbouring socket is harmless. Avoid `VIN`.
- Seat the wire. A wire end held between your fingers picks up your body's noise and reads a drifting voltage, not a level. A socket or a firmly seated breadboard hole holds a clean one.
- Never connect `A1` to a pin the sketch drives as an output. `D4` is an input and `A2` is the lamp output.

## Building

From the repo root:

```bash
arduino-cli compile --fqbn arduino:avr:uno --warnings all samples/01_arduino/02_serial_plot
```

Expected: no warnings, and `Sketch uses 4750 bytes (14%) of program storage space` with 212 bytes of global variables. Serial and float printing pull in far more library code than 01 needed.

## Uploading

```bash
arduino-cli board list
arduino-cli upload -p <port> --fqbn arduino:avr:uno samples/01_arduino/02_serial_plot
```

`<port>` is the Port column for the Uno (`/dev/cu.usbmodem...` on a Mac, `/dev/ttyACM0` on the Spark). It changes with the USB socket. Install and port notes are in [setup.md](../setup.md).

## Running

Look at the raw stream with the text monitor, then close it before anything else opens the port:

```bash
arduino-cli monitor -p <port> -c baudrate=115200
```

Log a run to a CSV. Opening the port resets the Uno, so the script waits two seconds, drops anything received before that, and drops the first line, which may be cut off:

```bash
uv sync --extra hardware --extra plot
uv run --extra hardware python samples/01_arduino/02_serial_plot/log_serial.py <port> --seconds 30 --out run.csv
```

Replay and plot. With no arguments `main.py` reads the committed run, `data/run.csv`, with no hardware:

```bash
uv run python samples/01_arduino/02_serial_plot/main.py
uv run --extra plot python samples/01_arduino/02_serial_plot/main.py --csv run.csv --plot
```

`--save out.png` writes the picture instead of opening a window.

Optionally, the Arduino IDE 2 draws the same stream live: Tools, Serial Plotter, baud 115200. The line format follows the documented Serial Plotter protocol, but this README was not checked against the IDE, which is not installed on the bench Mac. The IDE plotter shows a short window of recent points and saves nothing; the Python logger saves everything.

## Expected Output

On the Uno: the lamp stays off, and the TX LED may flicker as lines go out. The result is on the host.

On the serial monitor, 50 lines a second such as:

```
sine:0.98,button:0,a1_v:3.38,vcc_v:5.00
```

From `log_serial.py` (a 3 s run on the same board, with the wire in the `3V3` socket):

```
opened /dev/cu.usbmodem11401; waiting 2 s for the Uno to reset
logging at 115200 baud for 3 s (the first line is dropped)
lines: 151, bad: 0
rate: 50.0 lines/s as seen by the host
  sine     min   -1.00  max    1.00  mean    0.04
  button   min    0.00  max    0.00  mean    0.00
  a1_v     min    3.38  max    3.38  mean    3.38
  vcc_v    min    5.00  max    5.00  mean    5.00
wrote run.csv
```

From `main.py` on the committed run:

```
run.csv: 1420 lines over 28.4 s, 50.0 lines/s
  sine     min   -1.00  max    1.00  mean    0.01
  button   min    0.00  max    1.00  mean    0.03
  a1_v     min    0.00  max    5.00  mean    2.74
  vcc_v    min    4.98  max    5.00  mean    5.00
```

`data/run.csv` was recorded from the board. Its first two lines were left in the port's buffer by an earlier session, followed by the Uno's 1.6 s reset, and the first real line was stamped 1.6 s late. Those two lines were removed and the time column restarts at the first real line. The logger now waits for the reset and flushes the buffer, so a new run needs no trimming. The lines were timestamped on arrival at the host, so the times carry USB and operating system jitter: the gaps in this run are 16 to 24 ms for a 20 ms schedule.

The exit code of `main.py` is 0 when the CSV parses and holds the four channels.

## Try It (quick checklist)

Write each prediction down before you measure it, then compare.

1. **Line time.** Count the characters in one line and compute its time at 115200 baud. Compare with the 3.7 ms in this README, then with the 20 ms schedule: how much of the link is in use?
2. **Rate limit.** Set `kPeriodMs` to `1`, upload, and log 10 s. Predict the rate, then compare. The link cannot carry 1000 lines a second, so `Serial.print` blocks when the transmit buffer fills, and the loop slows to the wire rate. Put `20` back.
3. **Wrong baud.** Run the logger with `--baud 9600`. Predict what it prints. The parser rejects the garbage, so you should see bad lines and few or no good ones.
4. **Levels.** Seat the `A1` wire in `GND`, `5V`, and `3V3`. Predict `a1_v` for each, then measure each socket against `GND` with the multimeter. In the committed run the 3V3 socket reads 3.38 V on `a1_v`. Two things could explain a reading above 3.3 V: the sketch scales the ADC count by a fixed 5 V, so a supply below 5 V reads high, or the 3V3 rail is a little high. Measure the supply and the 3V3 socket with the multimeter and decide which.
5. **Supply.** Compare `vcc_v` with the multimeter reading across `5V` and `GND`. The chip's reference is only good to about 10 percent. Log twice and compare the two `vcc_v` values: do they agree? Four runs on the bench board read between 4.65 V and 5.00 V, so expect a spread.
6. **Floating.** Leave `A1` open, then touch the loose end with a finger. Predict whether `a1_v` gets noisier. A pin with nothing on it reads whatever it picks up.
7. **Button.** Press and hold during a log. `button` goes to 1 while held. The 50 Hz rate cannot show contact bounce, which lasts a few milliseconds. What rate would you need?

## Key Concepts

- **Baud and bits**: 115200 baud is 115200 bits a second, and a character takes 10 of them. So the link carries about 11520 characters a second, whatever you print.
- **Blocking print**: `Serial.print` copies bytes into a 64-byte buffer and returns. When the buffer is full it waits. A sketch that prints faster than the link falls behind, so the print rate sets the loop rate unless you schedule it.
- **A fixed schedule**: `last_print_ms += kPeriodMs` keeps the average rate exact even if one pass is late. Setting it to `now_ms` would let delays pile up.
- **The line format**: the same line is human readable, plottable, and one `split` away from numbers. Replies to host commands, from `02_raspberry_pi/04_pi_drives_car` on, are one number per line instead.
- **Ratiometric ADC**: `analogRead` returns `Vin / Vref * 1023`, and the reference is the supply. So `a1_v` is only right if the supply is 5 V, and a sagging supply shifts every reading. That is why `vcc_v` is in the line.
- **Floating input**: a pin with nothing connected has no defined level. `A1` open reads whatever it picks up. Every input needs a driver or a pull.
- **Host timestamps**: the host stamps a line when it receives it, after the USB link and the operating system. The stamp is close to the send time, not equal to it. Later tasks put a timestamp in the line itself.
- **Port reset**: opening the port toggles DTR, which resets the Uno. Data from before the reset is stale, and the first line after opening can be cut off. The logger also counts a line cut off by a read timeout as bad and skips its tail, because the tail of a cut-off line can look like a valid one.

## Code Structure

- [`02_serial_plot.ino`](02_serial_plot.ino): the sketch. Outputs first (`A2` lamp low), then the inputs, then `Serial.begin(115200)`. `loop()` returns early until the next print time. The supply is read once a second.
- [`log_serial.py`](log_serial.py): the logger. It opens the port, waits for the reset, and hands lines to [`collect`](../../../src/vertexnova/lab/telemetry.py).
- [`main.py`](main.py): reads a CSV with [`load_csv`](../../../src/vertexnova/lab/telemetry.py), prints [`channel_stats`](../../../src/vertexnova/lab/telemetry.py) and the rate, and plots.
- [`telemetry.py`](../../../src/vertexnova/lab/telemetry.py): `parse_line`, `collect`, `rate_hz`, `channel_stats`, `load_csv`, with no serial port, tested in [`test_telemetry.py`](../../../tests/test_telemetry.py). CI runs `main.py` through [`tests/test_lab.py`](../../../tests/test_lab.py).
- [`data/run.csv`](data/run.csv): the recorded run. [`images/`](images/): the schematic, the plot, and the wiring diagram.

Format the sketch with `python3 scripts/formatter.py --file samples/01_arduino/02_serial_plot/02_serial_plot.ino`.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| `no good lines` | Wrong port or baud rate, another program holds the port, or the board is not running this sketch. Run `board list`, close any monitor, and upload again. |
| Upload or logger says the port is busy | A serial monitor or an earlier logger still has it. Close it. |
| `pyserial is missing` or `matplotlib is missing` | Run `uv sync --extra hardware --extra plot`. |
| `a1_v` drifts or wanders | The wire is open, held in fingers, or not seated. Push it into a header socket. |
| `a1_v` stays at 5.00 or 0.00 with the wire open | The wire end is touching a rail or a pin. Move it away. |
| `vcc_v` is 0.00 | The ADC returned 0 counts. Re-upload and check the board. |
| The first rows of a run look wrong | Stale lines or a mid-reset line. The current logger flushes them. Older runs may need the first two rows removed. |
| Rate is below 50 lines/s | `kPeriodMs` was changed, or the host was busy. Compare with the 16 to 24 ms gaps above. |

## Where This Goes

- **Firmware.** The printing code becomes the `Telemetry` module in [`firmware/`](../../../firmware/README.md), which graduates in task 03 when the analog pot is plotted with it.
- **Data.** A logged CSV is the smallest dataset: timestamped rows with named columns. The recorder in `06_imitation` writes the same shape for a robot, and the check that rejects a bad line is the first data-quality gate.
- **Visualization.** matplotlib is the first viewer. `02_raspberry_pi/05_rerun_telemetry` streams the same kind of lines live into Rerun.
- **Observation.** The ADC and the supply measurement here are the base of every sensor in the sensor tasks: they all report a count that depends on a reference.

Next: [`03_analog_pot`](../03_analog_pot/README.md).
