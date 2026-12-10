# Changelog

## Unreleased

- Restructure into `samples/<NN_track>/<NN_task>/`: eleven tracks from Arduino to VLAs, 85 tasks numbered from `00` with no gaps, and a `ROADMAP.md`.
- The twelve Python examples move into their tracks (`01_arduino`, `04_perception`, `05_follower`, `06_teleop`, `07_imitation`) and import the installed package; `examples/_boot.py` is gone.
- The DIY two-joint Arduino arm tasks are retired. Homing, IK reach, and the pick phases move to the SO-101 follower track.
- New top-level folders: `firmware/`, `hardware/` (BOM, operator note), `robots/`.
- `circuit.led_circuit` now computes the LED current with Ohm's law (overcurrent above 20 mA, dim below 0.5 mA), supports other LED colours through `forward_v`, and rejects bad numbers with `ValueError`. The 00_blink `main.py` checks your measured voltage and `--resistor`.
- `01_arduino/01_button`: a button on `D4` with `INPUT_PULLUP`, a debounced breadboard LED next to a raw-edge onboard LED, and `vertexnova.lab.debounce.Debouncer` with tests.
- `01_arduino/02_serial_plot`: a sketch that prints `label:value,label:value` telemetry at 50 Hz, `vertexnova.lab.telemetry` to parse and summarise it, and a host logger and plot. Telemetry lines use a colon (the Serial Plotter format) instead of `key=value`.
- `01_arduino/03_analog_pot`: a potentiometer on `A0` printing `raw`, `avg`, `volts`, `deg` and `shown`, with a guide to identifying a pot with the meter, and `hardware/multimeter.md`.
- Graduations: the `VneLab` Arduino library (`TelemetryLine`) in `firmware/libraries/VneLab`; the host logger as `vertexnova.lab.serial_log` with a `vnelab-log` command; `vertexnova.lab.plot.plot_channels`; `telemetry.format_csv`; and `vertexnova.lab.analog` (counts to volts, two-point calibration, hysteresis, noise).
- `01_arduino/04_pwm`: a Timer2 PWM staircase on `D11` that the Uno times through a loopback wire to `A1`, the average voltage on the meter, and `vertexnova.lab.pwm` (duty, Timer2 frequency, average volts, RC ripple).
- `01_arduino/05_fixed_rate_loop`: one fake 50 Hz control step under `delay()`, `millis()` with `last = now`, `millis()` with `next += period` and `micros()` with `next += period`, timed on the board and logged as `dt_us`, `err_us` and `work_us`, with a 1 Hz heartbeat on `A2` and `vertexnova.lab.timing` (interval statistics, jitter, drift).
- `01_arduino/06_estop_lcd`: an estop on interrupt 0 (`D2`, normally closed, so a broken wire reads as a stop) that latches `STOP` on a 16x2 I2C LCD and the status lamp, cleared only by the estop closed and reset (`A3`) held for 1 s; `vertexnova.lab.safety.StopLatch` models the rule and `main.py` replays a recorded session against it.
- Graduations to `VneLab` (0.2.0): `StatusLamp` (1 Hz heartbeat, 5 Hz stop), `Button` (pull-up, debounce, edges, hold time) and `RateLoop` (`next += period` from `micros()`, with gap, lateness and largest-gap stats), each with an example.
- `01_arduino/07_servo`: a pot commands an SG90 on `D9` through a slew-limited pulse, under the latched estop, with the servo's own supply sampled through a divider on `A1`; `vertexnova.lab.servo` models the command rule and `main.py` replays a recorded session against it. Replaces the simulator-only example.
- Graduation to `VneLab` (0.3.0): `Estop`, the latched interrupt stop, which now counts every activation so that a pulse too short to sample restarts the reset hold. `vertexnova.lab.safety.LatchTracker` replays a board's latch for 06 and 07.
- `01_arduino/08_dc_motor_hbridge`: one DC motor on an L298N (`D5` enable, `D7` and `D8` direction) runs forward, brake, reverse, brake under the latched estop, with a ramped duty, a release that frees the shaft, a start on the `D4` button after every reset, and the motor pack sampled through a divider on `A1`; `vertexnova.lab.motor` models the bridge table, the ramp, and the motor voltage and stall current, and `main.py` replays a recorded session against it.
- `01_arduino/09_ultrasonic`: an HC-SR04 (`D12` trigger, `D13` echo) pinged at 16 Hz, a timeout read as no echo, a median of the valid echoes among the last 5 pings (no reading while fewer than 3 are valid), and a red (`A1`) and green (`A0`) LED with a 20 to 30 cm hysteresis band that fails safe to red with no reading; `vertexnova.lab.filters` (median and mean over a window with missing readings) and `vertexnova.lab.ultrasonic` (speed of sound, echo to millimetres, the LED band, a fit of speed and offset) back `main.py`, which repeats the board's filter and LED rule on every line, finds the still holds and matches them to tape marks, and reports each mark, the fitted speed of sound and the filter's lag.
- `scripts/formatter.py`: one command that formats Python with ruff and sketches and C++ with clang-format 17, with a `--check` mode.
- Tooling: uv with a lock file, ruff, mypy, pre-commit, `.clang-format` for sketches, and GitHub Actions CI (lint, types, tests on Linux and macOS with Python 3.10 and 3.12, Arduino compile, sketch format).

## 0.1.0

- Initial VertexNova Lab: hardware descriptions, diagnostics, a simulated robot, tasks, recording, ACT command pins, and evaluation.
- Twelve numbered examples, one per lab task, from the bench circuit through a second pick task.
