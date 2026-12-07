# 05 - Fixed-Rate Loop

An Arduino Uno runs the same fake control step at 50 Hz under four different schedulers, 5 s each, and measures its own timing with `micros()`: the gap between ticks, how far each tick is from its place on an ideal 50 Hz grid, and how long the work took. It shows why `delay()` cannot make a fixed-rate loop, what `millis()` scheduling gets right and wrong, and what jitter and drift look like in numbers.

## What This Sample Shows

1. **`delay()` sets a gap, not a rate**: `delay(20)` after 4 ms of work is a 24 ms period, 41.7 Hz. The work is added to every period, and the loop blocks for all of it.
2. **`last = now` loses time**: polling `millis()` fixes the blocking, but if each tick restarts the wait from the moment it ran, every late tick moves all later ticks with it. The lateness is never repaid.
3. **`next += period` keeps the grid**: advance the due time by the period, not to the current time. A late tick is followed by a short gap, and the average rate is exact.
4. **Jitter and drift are different faults**: jitter is the wobble of one gap around the period. Drift is error that keeps growing. `err_us` shows drift as a slope and jitter as noise on it.
5. **The clock sets the jitter**: `millis()` counts in 1.024 ms steps, so a 20 ms period wobbles by about 1 ms. `micros()` counts in 4 us steps and wobbles by about 12 us.
6. **Time stamps made on the host are not the board's time**: the same stretch that the board measured at 12 us of jitter shows 11.7 ms of jitter in the host's timestamps, from USB and the operating system.
7. **Logging costs loop time**: a line of about 42 bytes takes about 3.6 ms to send at 115200 baud, so a loop that prints every tick cannot run much above 270 Hz.
8. **A heartbeat you can see**: the lamp on `A2` toggles every 25 ticks. It blinks at 1 Hz when the loop keeps its rate and slower when it does not.
9. **A model in Python**: [`timing.py`](../../../src/vertexnova/lab/timing.py) gives the interval statistics and the drift trend. `main.py` replays a logged run and checks that each scheduler did what its rule says.
10. **Link to physical AI**: a controller and a policy both assume a fixed time step. A PID in [`12_closed_loop_joint`](../12_closed_loop_joint/README.md) multiplies and divides by `dt`, so jitter is noise in `dt` and drift changes its effective gains. A recorded episode is a list of observations and actions at one rate, and a policy trained on it expects that rate.

## Circuit and Output

![Schematic](../00_blink/images/00_blink_schematic.svg)
*Figure 1: The circuit, unchanged from 00_blink: `A2` through the LED and the 1k resistor to `GND`.*

![The circuit running](../00_blink/images/00_blink_led.jpeg)
*Figure 2: The assembled circuit, photographed for 00_blink. The breadboard LED is lit. A still photo catches one instant: it cannot show the blink rate, which the table and plots below measure.*

![The four schedulers on a time axis](images/05_fixed_rate_loop_timeline.svg)
*Figure 3: Three of the four schedulers on a time axis. `next += period` is drawn once: `millis()` and `micros()` differ only in how finely they count. One tick runs 30 ms, longer than the 20 ms period. `delay()` never gets back on the grid, `last = now` stays 10 ms behind it, and `next += period` follows the late tick with one 10 ms later and is back on the grid.*

![One logged run](images/05_fixed_rate_loop_run.png)
*Figure 4: One 22 s run on the bench, from [`data/run.csv`](data/run.csv): the four modes in turn, with the `delay()` mode at both ends. `dt_us` is the gap between ticks, `err_us` is the distance from the ideal grid, `work_us` shows the long tick every 20th tick. The `delay()` error grows to 1.2 s in under 5 s. `last = now` climbs more slowly, and the other two stay at zero. The first stretch starts about half a second into its mode: the logger opens the port after the Uno resets.*

The circuit is the one from [00_blink](../00_blink/README.md#wiring). Its wiring figure is [`00_blink_wiring.svg`](../00_blink/images/00_blink_wiring.svg).

## Hardware

- Arduino Uno and a USB data cable
- The 00_blink circuit: breadboard, one LED, 1k ohm resistor, and its GND jumper
- A watch or phone with a stopwatch, for the heartbeat

No new parts. Task 04 moved the LED jumper from `A2` to `D11`: move it back to `A2` and take out the loopback wire to `A1`.

### Wiring

Unplug the USB cable before you move a wire.

| # | From | To |
|---|---|---|
| 1 | Uno `GND` | Breadboard blue rail (-) |
| 2 | Uno `A2` | LED long leg (anode, +) column |
| 3 | LED short leg (cathode, -) column | 1k resistor, then the blue rail (-) |

- Nothing is wired to `D11` or `A1` for this sample. A wire left from 04 does no harm to the sketch, but remove it to keep the circuit the one in the figures.
- Check before powering, as in 00: meter on continuity across the red and blue rails must not beep.

## Building

The sketch uses the `VneLab` library, so compile with `--library`. From the repo root:

```bash
arduino-cli compile --fqbn arduino:avr:uno --warnings all --library firmware/libraries/VneLab samples/01_arduino/05_fixed_rate_loop
```

Expected: no warnings, and `Sketch uses 3410 bytes (10%) of program storage space` with 219 bytes of global variables.

## Uploading

```bash
arduino-cli board list
arduino-cli upload -p <port> --fqbn arduino:avr:uno samples/01_arduino/05_fixed_rate_loop
```

`<port>` is the Port column for the Uno (`/dev/cu.usbmodem...` on a Mac, `/dev/ttyACM0` on the Spark). It changes with the USB socket, so look it up before each upload. Install and port notes are in [setup.md](../setup.md).

## Running

The Uno runs the sketch as soon as the upload finishes. The lamp blinks slowly for 5 s (`delay()`), then at close to 1 Hz for the other three modes, then slowly again: the cycle is 20 s. To record a run (close the serial monitor first: it shares the port), 22 s covers all four modes:

```bash
uv sync --extra hardware
uv run vnelab-log <port> --seconds 22 --out samples/01_arduino/05_fixed_rate_loop/data/run.csv
```

To stay in one scheduler, set `kHoldMode` in the sketch to 0 to 3 and upload. `-1` cycles again.

Then replay the run with no board attached. `--rate-hz` is the sketch's `kRateHz`:

```bash
uv sync
uv run python samples/01_arduino/05_fixed_rate_loop/main.py
uv run --extra plot python samples/01_arduino/05_fixed_rate_loop/main.py --save samples/01_arduino/05_fixed_rate_loop/images/05_fixed_rate_loop_run.png
```

`main.py` exits 0 for a good run. It exits 1 if a channel is missing, a mode is not 0 to 3, fewer than 2 schedulers ran long enough to compare, or the run contradicts the model: `delay()` does not run slower than its period plus its work, `last = now` does not drift later than the `next += period` modes, a `next += period` mode drifts more than 20 us per tick or averages more than 1 percent off its period, `micros()` is not steadier than `millis()`, or the host's rate for a stretch is more than 2 percent from the board's. It exits 2 for a missing file or a bad `--rate-hz`.

## Expected Output

On the Uno: the lamp blinks slowly for 5 s, then once a second for 15 s, then slowly again. Each blink at 50 Hz is 50 ticks, so the blink period is 50 times the mean gap: about 1.3 s in the `delay()` mode, 1.02 s in `last = now`, and 1.00 s in the other two. A few lines from the run, each mode in its own block (`work_us` of the long tick is on its own line, and the late start shows on the next one):

```
mode:0,dt_us:25140,err_us:152052,work_us:4004
mode:1,dt_us:19452,err_us:892,work_us:29004
mode:1,dt_us:30040,err_us:10932,work_us:4004
mode:1,dt_us:19116,err_us:10048,work_us:4004
mode:2,dt_us:19460,err_us:-980,work_us:29004
mode:2,dt_us:30048,err_us:9068,work_us:4004
mode:2,dt_us:9888,err_us:-1044,work_us:4004
mode:3,dt_us:20004,err_us:16,work_us:29004
mode:3,dt_us:29992,err_us:10008,work_us:4000
mode:3,dt_us:10000,err_us:8,work_us:4004
```

From `main.py`, on the committed run (1012 lines over 22.0 s, none bad):

```
run.csv: 1012 lines over 22.0 s, 45.9 lines/s on the host
asked for 50 Hz, a period of 20000 us. Times in microseconds.
 mode  scheduler                lines  mean_dt   rate  jitter    max_dt   drift  worst_err  host_Hz
    0  delay()                  170    26476   37.8    5196     50236   +6393    1197070    37.93
    1  millis, last = now       242    20497   48.8     548     30188    +496     120708    48.71
    2  millis, next += period   249    19999   50.0     548     30100      +0       9704    49.96
    3  micros, next += period   249    20000   50.0      12     29992      +0      10008    50.00
    0  delay()                   92    26217   38.1    5144     50204   +6379     576864    38.11
jitter: 90th percentile of |dt_us - period|. drift: us the error grows per tick.
host view of the micros, next += period stretch: jitter 11700 us from host timestamps, 12 us as the board measured it
```

What it says:

- **`delay()`.** 37.8 Hz, not 50. The mean gap is 26.5 ms: 20 ms of delay, 5.2 ms of work on average (4 ms plus the long tick spread over 20), and about 1.1 ms that is left over, which can only be the printing and the lamp. The 1.1 ms is not timed on its own. The error grows by about 5.1 ms per ordinary tick and 6.4 ms per tick with the long ticks averaged in: it reached 1.2 s in under 5 s. The minimum gap is 25.1 ms: no tick is ever on time.
- **`millis()`, `last = now`.** 48.8 Hz. The error is flat between long ticks and steps up by about 10 ms at each one, 500 us per tick on average (496 measured), and it is never repaid: 121 ms at the end of the stretch.
- **`millis()`, `next += period`.** 50.0 Hz and zero drift. The gaps come in steps of 1.024 ms: 19452 and 20480 us are 19 and 20 `millis()` steps, so the 90th percentile is 548 us. The long tick (30048 us) is followed by a short one (9888 us).
- **`micros()`, `next += period`.** 50.0 Hz, zero drift, and 12 us of jitter: nearly every gap is 20000 us give or take a few `micros()` steps of 4 us. The same catch-up, 29992 us then 10000 us.
- **The host.** Averaged over a stretch, the host counts the same lines at the board's rate to within 0.5 percent (the largest gap is 0.4 percent, in the first `delay()` stretch). Its timestamps of single lines are not usable at this scale: 11.7 ms of jitter against 12 us. This run does not separate a clock error in the Uno from effects on the host.

The line the board prints has four channels:

| Label | Meaning | Unit |
|---|---|---|
| `mode` | which scheduler: 0 `delay()`, 1 `millis()` with `last = now`, 2 `millis()` with `next += period`, 3 `micros()` with `next += period` | 0 to 3 |
| `dt_us` | from the start of the previous tick to the start of this one | microseconds |
| `err_us` | how late this tick started against the ideal 50 Hz grid, counted from the start of the mode | microseconds |
| `work_us` | how long the fake work took, long tick included, printing not | microseconds |

The first lines of each mode (the first 2 are skipped by `main.py`) straddle the switch: the grid restarts, so their `dt_us` is whatever the last tick of the old mode left.

## Try It (quick checklist)

Write each prediction down before you measure it, then compare.

1. **The heartbeat.** Time 10 blinks of the lamp with a stopwatch in each mode (hold one with `kHoldMode`). Predict from the mean gaps in the table: 50 ticks per blink. Which mode is slowest, and by how much?
2. **Drift per stall.** In `last = now`, each 30 ms tick loses 10 ms and happens every 20th tick. Predict the drift per tick, then read it in the `drift` column. Change `kStallEveryTicks` to 10 and predict again.
3. **Catch-up.** In `next += period`, find the long tick and the short one after it in `dt_us`. The two add to 40 ms: why? What would a servo or a motor driver see on those two ticks?
4. **The 1.024 ms steps.** In mode 2, divide `dt_us` by 1024. Which whole numbers appear? The timer behind `millis()` overflows every 1024 us: the Uno cannot count a millisecond more finely than that.
5. **Logging is part of the loop.** Set `kRateHz` to 500, `kWorkUs` and `kStallUs` to 0, and `kHoldMode` to 3, then upload and record. Predict the rate. On the bench the loop ran at 270 Hz, a gap of 3.7 ms: a line of about 43 bytes takes about that long to send, longer than the 2 ms period, and `err_us` grew past 2.9 s in 6 s. The scheduler does not notice: it keeps trying to catch up. What would a loop that must keep its rate do instead (print every tenth tick, print less)?
6. **Add a resync.** In `tickDue()` for mode 3, when the tick is more than one period late, set `next_us` to now plus a period instead of adding. Predict the `dt_us` after the long tick, and the `err_us` that stays behind. Which is better for a motor, a burst of catch-up ticks or a permanent offset?
7. **Host and board.** Compare the host's gap between two lines in `run.csv` (the `host_s` column) with `dt_us` for the same lines. Which would you trust for a controller's `dt`?

## Key Concepts

- **Period and rate**: the period is the time between ticks, the rate is its inverse. 50 Hz is 20 ms. A loop is fixed-rate when every tick starts on time, not when the sleeps are the right length.
- **Jitter**: the spread of the gap around the period. `main.py` reports the 90th percentile of |gap - period|, which ignores the occasional long tick but not a steady wobble.
- **Drift**: error from the ideal grid that keeps growing. A loop can have no jitter and a lot of drift (`delay()` here is a steady 25 ms), or the opposite.
- **Blocking**: `delay()` stops the chip. During it nothing else runs, so an estop poll, a sensor read or a serial command waits. A loop that polls the clock and returns at once can do other things.
- **`last = now` and `next += period`**: both poll the clock. The first starts the next wait from now, so lateness accumulates. The second keeps the due time on a grid that does not move, so lateness is repaid by a shorter gap.
- **Catch-up**: after a late tick the next ones run early until the grid is regained. That is right for a rate and wrong for a spacing: a burst can read a sensor twice in 10 ms. Resyncing instead skips the missed ticks.
- **Clock resolution**: `millis()` advances in 1.024 ms steps, `micros()` in 4 us steps. A schedule cannot be steadier than its clock.
- **Wrap-safe time**: `millis()` wraps after 49.7 days and `micros()` after 71.6 minutes. `now - then` in unsigned arithmetic stays correct across the wrap. Comparing `now >= then` does not.
- **Overrun**: when the work is longer than the period, no scheduler can keep the rate. The loop needs a shorter step or a slower rate, and should say so instead of silently falling behind.
- **Measure on the board**: a time stamp made on the host includes USB and operating system delays. For microseconds, the board's own clock is the instrument.
- **Clock accuracy**: `micros()` comes from the Uno's resonator, so a rate measured against it is exact on its own clock. Against a stopwatch it is as good as the resonator, which on a stock Uno R3 is ceramic, not a crystal.

## Code Structure

- [`05_fixed_rate_loop.ino`](05_fixed_rate_loop.ino): the sketch. `Schedule` and `tickDue()` hold the four schedulers, `doWork()` is the fake step, and `loop()` takes the time stamp, does the work, prints through `TelemetryLine`, and toggles the lamp. The scheduling is kept apart so it can graduate into the `VneLab` library as `RateLoop` (see [`firmware/README.md`](../../../firmware/README.md)).
- [`main.py`](main.py): replays `data/run.csv` and checks it against the model. Run it with `--csv` for another file.
- [`timing.py`](../../../src/vertexnova/lab/timing.py): `interval_stats`, `drift_us_per_tick`, `percentile` and the rate and period conversions, tested in [`test_timing.py`](../../../tests/test_timing.py).
- [`serial_log.py`](../../../src/vertexnova/lab/serial_log.py) and [`plot.py`](../../../src/vertexnova/lab/plot.py): the logger and plotter from 02 and 03.
- [`images/`](images/): the timeline and the logged run. The circuit figures are in [`00_blink/images/`](../00_blink/images/).

Format the sketch with `python3 scripts/formatter.py --file samples/01_arduino/05_fixed_rate_loop/05_fixed_rate_loop.ino`. CI compiles and format-checks every sketch under `samples/` and `firmware/`, passing `--library firmware/libraries/VneLab`.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| The lamp never lights | The jumper is still on `D11` from 04, or the LED is the wrong way round (long leg to the `A2` column). |
| The lamp is on or off and never changes | The loop is stuck: the sketch is not this one, or it crashed. Press reset. |
| No lines in `vnelab-log`, or `pyserial is missing` | Close the serial monitor. Run `uv sync --extra hardware`. `uv run --extra plot` removes that extra again: run `uv sync --extra hardware` before logging. |
| `bad` lines in `vnelab-log` | The baud rate is not 115200, or the cable is poor. |
| `main.py` says fewer than 2 schedulers ran long enough | Record at least 12 s. A stretch under 12 lines after the first 2 is skipped. |
| `main.py` says the mean gap is not the period | `kRateHz` was changed: pass the same number as `--rate-hz`. |
| `main.py` says the host and board rates differ | Lines were lost on the way (check `bad`), or the host was busy during the run. Record again. |
| Compile error `VneLab.h: No such file` | Add `--library firmware/libraries/VneLab`. |
| Upload or port errors | Same as 00_blink: close the serial monitor, run `board list` again. |

## Where This Goes

- **The status lamp.** The heartbeat here is the lamp contract in [`firmware/README.md`](../../../firmware/README.md): 1 Hz means the loop is alive and on rate. Every sketch from here on keeps it.
- **A stop that cannot wait.** [`06_estop_lcd`](../06_estop_lcd/README.md) uses an interrupt. A polled check is only as quick as the longest tick, 30 ms in the long-tick case here. This is why.
- **Servos.** [`07_servo`](../07_servo/README.md) needs a pulse every 20 ms, which is this 50 Hz loop.
- **A controller.** [`12_closed_loop_joint`](../12_closed_loop_joint/README.md) runs a PID on this loop. Its `dt` is the period, and the plots there are only as good as the loop's.
- **Linux.** The Raspberry Pi in [`03_raspberry_pi/01_gpio_jitter`](../../03_raspberry_pi/01_gpio_jitter/README.md) has an operating system between the code and the pin, and its jitter is measured against the Uno's.

Next: [`06_estop_lcd`](../06_estop_lcd/README.md).
