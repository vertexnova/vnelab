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

The host drops the first line after it opens a port (it may start mid-line) and counts any line that breaks a rule as bad, without guessing at it.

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
