# 05 - Fixed-Rate Loop

An Arduino Uno runs the same fake control step at 50 Hz under four schedulers, 5 s each, and measures its own timing with `micros()`: the gap between ticks, how far each tick is from its place on an ideal 50 Hz grid, and how long the work took. It shows why `delay()` cannot make a fixed-rate loop, and what jitter and drift look like in numbers.

## What This Sample Shows

1. **`delay()` sets a gap, not a rate**: `delay(20)` after 4 ms of work is a 24 ms period. The work is added to every period, and the loop blocks for all of it.
2. **`last = now` loses time**: restarting the wait from the moment a tick ran moves every later tick with a late one. The lateness is never repaid.
3. **`next += period` keeps the grid**: advance the due time by the period. A late tick is followed by a short gap, and the average rate is exact. This is `vne::lab::RateLoop`.
4. **Jitter and drift are different faults**: jitter is the wobble of one gap; drift is error that keeps growing. `err_us` shows drift as a slope and jitter as noise on it.
5. **Physical AI step**: controllers and policies assume a fixed time step. A PID divides by `dt`, so jitter is noise in `dt`; a policy trained on 50 Hz episodes expects 50 Hz.

## Circuit and Output

The circuit is the 00_blink lamp on `A2` ([schematic](../00_blink/images/00_blink_schematic.svg), [wiring](../00_blink/images/00_blink_wiring.svg)). The lamp is the heartbeat: it toggles every 25 ticks, so it blinks at 1 Hz when the loop keeps its rate and slower when it does not.

![The four schedulers on a time axis](images/05_fixed_rate_loop_timeline.svg)
*Figure 1: Three of the four schedulers on a time axis (millis and micros `next += period` differ only in how finely they count). One tick runs 30 ms, longer than the 20 ms period. `delay()` never gets back on the grid, `last = now` stays 10 ms behind it, and `next += period` follows the late tick with a 10 ms one and is back on the grid.*

![One logged run](images/05_fixed_rate_loop_run.png)
*Figure 2: One 22 s run, from [`data/run.csv`](data/run.csv): the four modes in turn, `delay()` at both ends. The `delay()` error grows to 1.2 s in under 5 s; `last = now` climbs more slowly; the other two stay at zero. `work_us` shows the long tick every 20th tick.*

## Hardware and Wiring

- The 00_blink circuit: move the LED jumper back from `D11` to `A2`, and take out the 04 loopback wire to `A1`
- A stopwatch, for the heartbeat

| # | From | To |
|---|---|---|
| 1 | Uno `GND` | Breadboard blue rail (-) |
| 2 | Uno `A2` | LED long leg (anode, +) column |
| 3 | LED short leg (cathode, -) column | 1k resistor, then the blue rail (-) |

## Building, Uploading, Running

From the repo root. Log at least 20 s so every mode runs once. Set `kHoldMode` to 0 to 3 to stay in one mode.

```bash
arduino-cli compile --fqbn arduino:avr:uno --warnings all --library samples/01_arduino/libraries/vnelab samples/01_arduino/05_fixed_rate_loop
arduino-cli board list
arduino-cli upload -p <port> --fqbn arduino:avr:uno samples/01_arduino/05_fixed_rate_loop
uv run --extra hardware vnelab-log <port> --seconds 22 --out samples/01_arduino/05_fixed_rate_loop/data/run.csv
uv run --extra plot vnelab-plot samples/01_arduino/05_fixed_rate_loop/data/run.csv --save run.png
```

## Expected Output

Compile: `Sketch uses 3452 bytes (10%)`, `Global variables use 222 bytes (10%)`, no warnings. The lamp blinks slowly for 5 s, once a second for 15 s, then slowly again. The committed run (recorded before the sketch moved onto the vnelab library; the line is the same), split by mode, first 2 lines of each skipped; jitter is the 90th percentile of |dt_us - 20000|:

| Mode | Scheduler | Lines | Mean gap (us) | Rate (Hz) | Jitter (us) | Worst error (us) |
|---|---|---|---|---|---|---|
| 0 | `delay()` | 170 | 26476 | 37.8 | 5196 | 1197070 |
| 1 | `millis()`, `last = now` | 242 | 20497 | 48.8 | 548 | 120708 |
| 2 | `millis()`, `next += period` | 249 | 19999 | 50.0 | 548 | 9704 |
| 3 | `micros()`, `next += period` | 249 | 20000 | 50.0 | 12 | 10008 |

`delay()` gives 37.8 Hz: 20 ms of delay plus the work plus the printing. `last = now` loses about 10 ms at every long tick and never repays it. `millis()` counts in 1.024 ms steps, so its gaps wobble by about 0.5 ms; `micros()` counts in 4 us steps. The host's own timestamps of the same micros stretch show 11.7 ms of jitter: USB and the operating system, not the board.

## Try It

1. **Heartbeat.** Time 10 blinks per mode with the stopwatch. Predict each from the mean gap: one blink is 50 ticks, so 1.3 s in mode 0 and 1.00 s in mode 3.
2. **No long tick.** Set `kStallUs` to 0. Predict which modes now look alike, then log and compare `err_us`.
3. **Faster.** Set `kRateHz` to 200 (5 ms). Predict which mode fails first: the 4 ms of work plus about 3.6 ms of printing no longer fits.

## Key Concepts

### Arduino

- **`millis()` and `micros()`**: both count from power-up. `millis()` ticks in 1.024 ms steps from the Timer0 overflow; `micros()` in 4 us steps. Both wrap, `millis()` after about 50 days and `micros()` after about 70 minutes; unsigned subtraction stays correct across the wrap.
- **`RateLoop`**: `tryTick(micros())` returns true once per period on a fixed grid. Sketches 06 to 09 run on it.
- **Logging costs time**: a 42-byte line takes about 3.6 ms at 115200 baud, so a loop that prints every tick cannot run much above 270 Hz.

### Circuit 101

- **A crystal clock**: the Uno's 16 MHz is a ceramic resonator, good to a fraction of a percent; time from it drifts against a wall clock.
- **A visible heartbeat**: a lamp driven from the loop proves the loop runs, at what rate, and stops changing when the loop hangs.

## Code Structure

- [`05_fixed_rate_loop.ino`](05_fixed_rate_loop.ino): the sketch. The four schedulers stay side by side in `tickDue()`, so they can be compared; `enum class Mode` numbers are the `mode` channel.
- [`RateLoop`](../libraries/vnelab/src/core/rate_loop.h): mode 3 as a library class, tested in [`rate_loop_test.cpp`](../../../tests/cpp/core/rate_loop_test.cpp) (late ticks keep the grid, clock wrap).
- [`data/run.csv`](data/run.csv): the recorded run. [`images/`](images/): the timeline and the plot.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| The lamp never lights | The jumper is still on `D11` from 04, or the LED is the wrong way round. |
| The lamp is stuck on or off | The loop hung, or the board runs another sketch. Press reset. |
| Fewer modes in the log than expected | The run was too short: log at least 20 s. |

## Where This Goes

Every sketch from 06 on runs its loop on `RateLoop` at 50 Hz, so the estop, the buttons and the telemetry all share one fixed step.

Next: [`06_estop_lcd`](../06_estop_lcd/README.md).
