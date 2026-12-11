# Telemetry lines

Every vnelab board reports in one line format: the Uno, a Pi, or anything else that can print. A board that follows it works with `vnelab-log`, `vnelab-plot` and `vnelab-diagnose` as they are, with no per-board code on the host.

```
t_ms:12340,pot:512,volts:2.50
```

## The rules

- One line per sample, plain ASCII, ending in a newline.
- `label:value` parts, separated by commas. No spaces.
- A label is an identifier: letters, digits and `_`, not starting with a digit. `host_s` is reserved for the host's time column.
- A value is a finite decimal: `12`, `-0.5`, `2.50`, `1e-3`. Never `nan` or `inf`: clamp first.
- The same labels, in the same order, on every line. A line with other labels counts as bad.
- `t_ms` first: the board's own clock, milliseconds since boot, as an integer (`millis()` on an Arduino). The tools time a run by it. Without it they fall back to host time, which includes USB and operating system buffering: lines sent 20 ms apart can arrive under 1 ms apart.
- Fit the link. A byte takes 10 bits on a serial line, so bytes per line x lines per second x 10 must stay below the baud rate. At 115200 baud a 60-byte line at 50 Hz uses 30000 of 115200 bits per second.

What the host checks: it drops the first line after it opens a port (it may start mid-line), and counts a line as bad, without guessing at it, when it does not parse (a bad label, a value that is not a finite decimal, a missing `:`) or when its labels differ from the first line's. Label order and an integer `t_ms` are rules for the board that the host does not check. `vnelab-log` reports the bad lines as it logs; the CSV keeps only the good ones.

## Printing it

Arduino, with the vnelab library ([`telemetry.h`](../samples/01_arduino/libraries/vnelab/src/arduino/telemetry.h)):

```cpp
vne::lab::TelemetryLine line(Serial);
line.add(F("t_ms"), static_cast<long>(millis())).add(F("volts"), volts, 2);
line.end();
```

Python on a Pi or a laptop ([`telemetry.py`](../src/vertexnova/lab/telemetry.py)):

```python
import time

from vertexnova.lab.telemetry import format_line

print(format_line({"t_ms": round(time.monotonic() * 1000), "volts": volts}), flush=True)
```

MicroPython, or any language, with no library:

```python
import time

print("t_ms:%d,volts:%.2f" % (time.ticks_ms(), volts))
```

## On the host

```bash
uv run --extra hardware vnelab-log <port> --seconds 30 --out run.csv   # record; ends with the checks
ssh pi python3 imu.py | uv run vnelab-log - --out run.csv              # any program that prints the lines
uv run --extra plot vnelab-plot run.csv --save run.png                 # draw it, on the board clock
uv run vnelab-diagnose run.csv                                         # what looks wrong in a run
uv run --extra hardware vnelab-diagnose <port>                         # or in a board, for 3 s
```

`--reset-wait 0` is for a board that does not restart when its port opens (the Uno does: 2 s by default). The checks are ok, warn or FAIL: bad lines (with the likely cause), the board clock, board restarts (`t_ms` going back), the rate, stalls (an interval over twice the usual one), and channels that never changed.

In Python, every source gives the same `Run`:

```python
from vertexnova.lab.diagnostics import check_run
from vertexnova.lab.serial_log import read_board
from vertexnova.lab.telemetry import load_csv

run = read_board("/dev/cu.usbmodem1101", seconds=5)  # or load_csv(text)
run.labels, run.column("volts"), run.clock_s()
for check in check_run(run):
    print(check)
```
