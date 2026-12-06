"""01_arduino/04_pwm: replay a logged PWM run and check meter readings, no hardware.

Reads data/run.csv (recorded from the Uno with `vnelab-log`): for every `analogWrite` level it compares the duty
the Uno measured on its own pin with value / 255, and the measured frequency with the Timer2 model. Meter
readings given as `--meter VALUE=VOLTS` are checked against duty x the supply voltage. `--plot` draws the run and
`--save` writes the picture. It checks a recording and a few numbers you typed. It does not talk to a board.
"""

from __future__ import annotations

import argparse
import math
import statistics
import sys
from pathlib import Path

from vertexnova.lab.plot import plot_channels
from vertexnova.lab.pwm import PWM_MAX_VALUE, average_volts, duty_from_value, pwm_frequency_hz
from vertexnova.lab.telemetry import channel_stats, load_csv, rate_hz

DEFAULT_CSV = Path(__file__).resolve().parent / "data" / "run.csv"
EXPECTED_LABELS = ("pwm", "duty", "freq_hz", "high_us", "low_us")
DEFAULT_PRESCALER = 64  # The Arduino default for Timer2 and the sketch's kPrescaler.
MIN_LEVELS = 5  # Fewer distinct analogWrite values say nothing about linearity.
DUTY_TOLERANCE = 0.02  # Measured duty may differ from value / 255 by this much. The bench run is within 0.002.
FREQ_TOLERANCE = 0.02  # Measured frequency may differ from the model by this fraction. The bench run is +0.6 percent.
METER_TOLERANCE_V = 0.10  # A meter reading may differ from duty x supply by this many volts.
FLOAT_SLACK_V = 1e-9  # So a reading exactly METER_TOLERANCE_V off is accepted despite float round-off.


def _plot(times_s: list[float], rows: list[dict[str, float]], save: Path | None, show: bool) -> int:
    try:
        plot_channels(times_s, rows, "04_pwm: one logged run", save, show)
    except ImportError:
        print("matplotlib is missing. Run: uv sync --extra plot", file=sys.stderr)
        return 2
    if save is not None:
        print(f"wrote {save}")
    return 0


def _check_meter(readings: list[tuple[float, float]], supply_v: float) -> bool:
    """Print the model's average volts for each (value, measured volts) pair. True when all are close."""

    ok = True
    print(f"meter check, supply {supply_v:g} V:")
    for value, measured_v in readings:
        predicted_v = average_volts(duty_from_value(value), supply_v)
        error_v = measured_v - predicted_v
        close = abs(error_v) <= METER_TOLERANCE_V + FLOAT_SLACK_V
        ok = ok and close
        print(
            f"  pwm {value:3.0f}: predicted {predicted_v:5.2f} V, meter {measured_v:5.2f} V, "
            f"error {error_v:+.2f} V  {'ok' if close else 'FAIL'}"
        )
    return ok


def run(
    csv_path: Path | None = None,
    plot: bool = False,
    save: Path | None = None,
    prescaler: int = DEFAULT_PRESCALER,
    supply_v: float = 5.0,
    meter: list[tuple[float, float]] | None = None,
) -> int:
    try:
        model_hz = pwm_frequency_hz(prescaler)
    except ValueError as exc:
        print(f"bad --prescaler: {exc}", file=sys.stderr)
        return 2
    if not (math.isfinite(supply_v) and supply_v > 0):
        print(f"bad --supply: must be a finite number of volts > 0, got {supply_v}", file=sys.stderr)
        return 2
    path = csv_path or DEFAULT_CSV
    try:
        text = path.read_text(encoding="ascii")
    except FileNotFoundError:
        print(f"{path} not found. Record a run first with vnelab-log (see the README).", file=sys.stderr)
        return 2
    except UnicodeDecodeError as exc:
        print(f"{path.name} is not a good run: not ASCII text ({exc.reason})", file=sys.stderr)
        return 1
    try:
        times_s, rows = load_csv(text)
        stats = channel_stats(rows)
        rate = rate_hz(times_s)
    except ValueError as exc:
        print(f"{path.name} is not a good run: {exc}", file=sys.stderr)
        return 1
    print(f"{path.name}: {len(rows)} lines over {times_s[-1] - times_s[0]:.1f} s, {rate:.1f} lines/s")
    missing = [label for label in EXPECTED_LABELS if label not in stats]
    if missing:
        print(f"missing channels: {', '.join(missing)}")
        return 1
    if any(not 0 <= row["pwm"] <= PWM_MAX_VALUE for row in rows):
        print(f"{path.name} is not a good run: pwm outside 0 to {PWM_MAX_VALUE}", file=sys.stderr)
        return 1

    levels: dict[float, list[float]] = {}
    for row in rows:
        levels.setdefault(row["pwm"], []).append(row["duty"])
    if len(levels) < MIN_LEVELS:
        print(f"only {len(levels)} distinct pwm levels: record a run that ramps through at least {MIN_LEVELS}")
        return 1

    print(" level  lines   duty  expect   error")
    worst_error, worst_value = 0.0, 0.0
    for value in sorted(levels):
        measured = statistics.fmean(levels[value])
        expected = duty_from_value(value)
        error = measured - expected
        print(f"  {value:4.0f}  {len(levels[value]):5d}  {measured:5.3f}  {expected:6.3f}  {error:+6.3f}")
        if abs(error) > abs(worst_error):
            worst_error, worst_value = error, value
    print(f"worst duty error {worst_error:+.3f} at pwm {worst_value:.0f}")

    # Only levels with edges carry a frequency: at 0 and 255 the pin is held, so the sketch prints 0.
    freqs = [row["freq_hz"] for row in rows if 0 < row["pwm"] < PWM_MAX_VALUE and row["freq_hz"] > 0]
    if not freqs:
        print("no frequency was measured: check the loopback wire from the PWM pin to A1")
        return 1
    median_hz = statistics.median(freqs)
    freq_error = (median_hz - model_hz) / model_hz
    print(
        f"frequency: median {median_hz:.1f} Hz over {len(freqs)} lines, "
        f"model {model_hz:.1f} Hz at prescaler {prescaler}, error {freq_error * 100:+.1f} percent"
    )

    ok = True
    if abs(worst_error) > DUTY_TOLERANCE:
        print(f"duty error above {DUTY_TOLERANCE:g}")
        ok = False
    if abs(freq_error) > FREQ_TOLERANCE:
        print(f"frequency error above {FREQ_TOLERANCE * 100:g} percent")
        ok = False
    if meter:
        ok = _check_meter(meter, supply_v) and ok
    if plot or save is not None:
        code = _plot(times_s, rows, save, plot)
        if code:
            return code
    return 0 if ok else 1


def _meter_reading(text: str) -> tuple[float, float]:
    """Parse `VALUE=VOLTS`, such as `128=2.41`."""

    value_text, separator, volts_text = text.partition("=")
    try:
        if not separator:
            raise ValueError
        value, volts = float(value_text), float(volts_text)
        duty_from_value(value)
        average_volts(0.0, volts)
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text!r} is not VALUE=VOLTS with VALUE 0 to 255 and VOLTS >= 0") from None
    return value, volts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--csv", type=Path, help="a logged CSV (default data/run.csv)")
    parser.add_argument("--prescaler", type=int, default=DEFAULT_PRESCALER, help="the sketch's kPrescaler (default 64)")
    parser.add_argument(
        "--supply",
        type=float,
        default=5.0,
        help="the pin's high level in volts: read the D11 column held at 255 (default 5)",
    )
    parser.add_argument("--meter", type=_meter_reading, action="append", help="a reading, VALUE=VOLTS; repeat it")
    parser.add_argument("--plot", action="store_true", help="open a plot window")
    parser.add_argument("--save", type=Path, help="write the plot to this PNG")
    args = parser.parse_args()
    raise SystemExit(run(args.csv, args.plot, args.save, args.prescaler, args.supply, args.meter))
