"""01_arduino/08_dc_motor_hbridge: replay a logged motor session and check every line against the rules, no hardware.

Reads data/run.csv (recorded from the Uno with `vnelab-log`). Each line holds what the sketch commanded on one 20 ms
tick. It must agree with the stop rule (`LatchTracker`), put the pins and the enable duty where the phase promises
(`vertexnova.lab.motor`), ramp the speed, never go from forward to reverse without a brake between, time each phase,
and start only on a D4 press: a reset alone never moves the motor. It also checks that the session tried each case,
and reports how far the pack's voltage sagged in each phase. `--save` writes the plot. It checks a recording. It
does not talk to a board, and it cannot know how fast the shaft turned: there is no encoder yet.
"""

from __future__ import annotations

import argparse
import math
import statistics
import sys
from pathlib import Path

from vertexnova.lab.motor import BRAKE_PWM, PWM_MAX, RAMP_STEP_PWM, RUN_PWM, bridge_mode, ramp_pwm
from vertexnova.lab.plot import plot_channels
from vertexnova.lab.safety import LatchTracker
from vertexnova.lab.servo import supply_volts
from vertexnova.lab.telemetry import load_csv

DEFAULT_CSV = Path(__file__).resolve().parent / "data" / "run.csv"
EXPECTED_LABELS = ("t", "st", "es", "rs", "ed", "ph", "d1", "d2", "en", "bt", "lo", "av")
DEFAULT_HOLD_MS = 1000.0  # The sketch's kResetHoldMs.
DEFAULT_PHASE_MS = 1500.0  # kPhaseMs.
DEFAULT_REF_V = 5.0
PHASE_SLACK_TICKS = 2  # The board changes phase on the first tick at or after the time: a little over is normal.
IDLE_WAIT_TICKS = 25  # 0.5 s of idle after a re-arm shows that a reset alone moves nothing.
MAX_SHOWN = 5

FORWARD, BRAKE_AFTER_FORWARD, REVERSE, BRAKE_AFTER_REVERSE, IDLE, STOPPED = range(6)
RUN_PHASES = (FORWARD, BRAKE_AFTER_FORWARD, REVERSE, BRAKE_AFTER_REVERSE)
PHASE_NAMES = ("forward", "brake (after forward)", "reverse", "brake (after reverse)", "idle", "stopped")
# What each phase promises: the level of IN1 and IN2, and what the bridge then does.
PINS = {
    FORWARD: (1, 0, "forward"),
    BRAKE_AFTER_FORWARD: (1, 1, "brake"),
    REVERSE: (0, 1, "reverse"),
    BRAKE_AFTER_REVERSE: (1, 1, "brake"),
    IDLE: (0, 0, "coast"),
    STOPPED: (0, 0, "coast"),
}
# The phases a line may follow. A run goes round in order, a stop can come from anywhere, and a re-arm only reaches
# idle: forward and reverse never follow each other, and nothing starts without a D4 press.
NEXT = {
    FORWARD: {FORWARD, BRAKE_AFTER_FORWARD, STOPPED},
    BRAKE_AFTER_FORWARD: {BRAKE_AFTER_FORWARD, REVERSE, STOPPED},
    REVERSE: {REVERSE, BRAKE_AFTER_REVERSE, STOPPED},
    BRAKE_AFTER_REVERSE: {BRAKE_AFTER_REVERSE, FORWARD, STOPPED},
    IDLE: {IDLE, FORWARD, STOPPED},
    STOPPED: {STOPPED, IDLE},
}


def _validate(rows: list[dict[str, float]]) -> str | None:
    """Why the rows cannot be a run of the sketch, or None."""

    previous: dict[str, float] | None = None
    for number, row in enumerate(rows, start=2):
        for label in ("st", "es", "rs", "d1", "d2", "bt"):
            if row[label] not in (0, 1):
                return f"line {number}: {label} must be 0 or 1, got {row[label]:g}"
        for label, top in (("ph", STOPPED), ("en", PWM_MAX), ("lo", 1023), ("av", 1023)):
            if not 0 <= row[label] <= top or row[label] != int(row[label]):
                return f"line {number}: {label} must be a whole number from 0 to {top}, got {row[label]:g}"
        if row["ed"] < 0 or row["ed"] != int(row["ed"]):
            return f"line {number}: ed must be a whole number >= 0, got {row['ed']:g}"
        if row["lo"] > row["av"]:
            return f"line {number}: the lowest pack sample {row['lo']:g} is above the mean {row['av']:g}"
        if previous is not None:
            if row["t"] <= previous["t"]:
                return f"line {number}: t did not advance ({row['t']:g} after {previous['t']:g})"
            if row["ed"] < previous["ed"]:
                return f"line {number}: ed went down from {previous['ed']:g} to {row['ed']:g}"
        previous = row
    return None


def _plot(times_s: list[float], rows: list[dict[str, float]], ref_v: float, save: Path | None, show: bool) -> int:
    shown = [
        {
            "phase": row["ph"],
            "duty": row["en"],
            "estop": row["es"],
            "pack_low_v": supply_volts(row["lo"], ref_v),
        }
        for row in rows
    ]
    try:
        plot_channels(times_s, shown, "08_dc_motor_hbridge: one logged session", save, show)
    except ImportError:
        print("matplotlib is missing. Run: uv sync --extra plot", file=sys.stderr)
        return 2
    if save is not None:
        print(f"wrote {save}")
    return 0


def _supply_report(rows: list[dict[str, float]], ref_v: float) -> None:
    """The pack at idle, and in each phase. `lo` and `av` on a line were sampled in the 20 ms before it, so a window
    belongs to a phase only if the line before it and the line itself are in that phase."""

    def whole_windows(phase: int) -> list[dict[str, float]]:
        return [row for before, row in zip(rows, rows[1:], strict=False) if before["ph"] == row["ph"] == phase]

    idle = whole_windows(IDLE)
    if not idle:
        print("supply: the session has no idle time to compare")
        return
    idle_v = supply_volts(statistics.fmean(row["av"] for row in idle), ref_v)
    print(f"supply: {idle_v:.2f} V at idle (mean), with the Uno's 5 V taken as {ref_v:g} V")
    for phase in RUN_PHASES:
        windows = whole_windows(phase)
        if not windows:
            continue
        mean_v = supply_volts(statistics.fmean(row["av"] for row in windows), ref_v)
        low_v = supply_volts(min(row["lo"] for row in windows), ref_v)
        print(
            f"  {PHASE_NAMES[phase]:<22} {mean_v:.2f} V mean, {low_v:.2f} V lowest, "
            f"a dip of {(idle_v - low_v) * 1000:.0f} mV against idle"
        )
    print(f"  (one ADC count is {supply_volts(1, ref_v) * 1000:.0f} mV)")


def run(
    csv_path: Path | None = None,
    plot: bool = False,
    save: Path | None = None,
    ref_v: float = DEFAULT_REF_V,
    hold_ms: float = DEFAULT_HOLD_MS,
    phase_ms: float = DEFAULT_PHASE_MS,
    ramp_step: int = RAMP_STEP_PWM,
    run_pwm: int = RUN_PWM,
) -> int:
    try:
        tracker = LatchTracker(hold_ms)
        supply_volts(0, ref_v)
        ramp_pwm(0, run_pwm, ramp_step)
        if not (math.isfinite(phase_ms) and phase_ms > 0):
            raise ValueError(f"phase_ms must be a finite number > 0, got {phase_ms}")
    except ValueError as exc:
        print(f"bad option: {exc}", file=sys.stderr)
        return 2
    path = csv_path or DEFAULT_CSV
    try:
        text = path.read_text(encoding="ascii")
    except FileNotFoundError:
        print(f"{path} not found. Record a session first with vnelab-log (see the README).", file=sys.stderr)
        return 2
    except UnicodeDecodeError as exc:
        print(f"{path.name} is not a good run: not ASCII text ({exc.reason})", file=sys.stderr)
        return 1
    try:
        times_s, rows = load_csv(text)
    except ValueError as exc:
        print(f"{path.name} is not a good run: {exc}", file=sys.stderr)
        return 1
    missing = [label for label in EXPECTED_LABELS if label not in rows[0]]
    if missing:
        print(f"missing channels: {', '.join(missing)}")
        return 1
    problem = _validate(rows)
    if problem is None and len(rows) < 2:
        problem = f"it needs at least 2 lines, it has {len(rows)}"
    if problem:
        print(f"{path.name} is not a good run: {problem}", file=sys.stderr)
        return 1

    gaps = [later["t"] - earlier["t"] for earlier, later in zip(rows, rows[1:], strict=False)]
    median_gap = statistics.median(gaps)
    print(
        f"{path.name}: {len(rows)} lines over {(rows[-1]['t'] - rows[0]['t']) / 1000:.1f} s of board time, "
        f"tick {median_gap:.0f} ms (largest gap {max(gaps):.0f} ms)"
    )

    errors: dict[str, list[str]] = {
        "stop rule": [],
        "pin rules": [],
        "speed ramp": [],
        "phase order": [],
        "phase time": [],
    }
    previous_edges = rows[0]["ed"]
    phase_start = 0  # The first line of the phase now running. The first phase of the file may be a partial one.
    for i, row in enumerate(rows):
        where = f"line {i + 2}, t={row['t']:.0f} ms"
        phase = int(row["ph"])
        trips = int(row["ed"] - previous_edges)
        previous_edges = row["ed"]
        agrees, rule = tracker.check(row["t"], row["es"] == 1, row["rs"] == 1, trips, row["st"] == 1)
        if not agrees:
            errors["stop rule"].append(f"{where}: board state {row['st']:.0f}, rule says {int(rule)}")
        if (row["st"] == 1) != (phase == STOPPED):
            errors["stop rule"].append(f"{where}: state {row['st']:.0f} but phase {phase} ({PHASE_NAMES[phase]})")

        in1, in2, mode = PINS[phase]
        seen = bridge_mode(row["d1"] == 1, row["d2"] == 1, int(row["en"]))
        if (row["d1"], row["d2"]) != (in1, in2) or seen != mode:
            errors["pin rules"].append(
                f"{where}: {PHASE_NAMES[phase]} needs IN1 {in1}, IN2 {in2} and the bridge in {mode}; "
                f"got IN1 {row['d1']:.0f}, IN2 {row['d2']:.0f}, duty {row['en']:.0f} ({seen})"
            )
        if phase in (BRAKE_AFTER_FORWARD, BRAKE_AFTER_REVERSE) and row["en"] != BRAKE_PWM:
            errors["pin rules"].append(f"{where}: a brake needs the enable at {BRAKE_PWM}, got {row['en']:.0f}")
        if i == 0:
            continue

        before = rows[i - 1]
        previous_phase = int(before["ph"])
        if phase in (FORWARD, REVERSE):
            base = 0 if previous_phase != phase else int(before["en"])  # A fresh run phase ramps up from zero.
            expected = ramp_pwm(base, run_pwm, ramp_step)
            if row["en"] != expected:
                errors["speed ramp"].append(f"{where}: duty {row['en']:.0f}, the ramp gives {expected}")
        if phase not in NEXT[previous_phase]:
            errors["phase order"].append(
                f"{where}: {PHASE_NAMES[previous_phase]} then {PHASE_NAMES[phase]} is not a step the sketch can take"
            )
        elif previous_phase == IDLE and phase == FORWARD and not (before["bt"] == 0 and row["bt"] == 1):
            errors["phase order"].append(f"{where}: the run started without a D4 press")
        if phase != previous_phase:
            if previous_phase in RUN_PHASES and phase == (previous_phase + 1) % 4 and phase_start > 0:
                lasted = row["t"] - rows[phase_start]["t"]
                if not phase_ms <= lasted <= phase_ms + PHASE_SLACK_TICKS * median_gap:
                    errors["phase time"].append(
                        f"{where}: {PHASE_NAMES[previous_phase]} lasted {lasted:.0f} ms, "
                        f"not {phase_ms:.0f} to {phase_ms + PHASE_SLACK_TICKS * median_gap:.0f} ms"
                    )
            phase_start = i

    print("transitions:")
    starts = starts_after_stop = stops_running = idle_waits = 0
    seen_phases: set[int] = set()
    stopped_once = False
    for i, row in enumerate(rows):
        seen_phases.add(int(row["ph"]))
        if i == 0:
            continue
        before = rows[i - 1]
        previous_phase, phase = int(before["ph"]), int(row["ph"])
        if previous_phase == IDLE and phase == FORWARD:
            starts += 1
            starts_after_stop += stopped_once
            print(f"  t={row['t']:8.0f} ms  START  D4 pressed, forward from zero")
        if phase == STOPPED and previous_phase != STOPPED:
            stopped_once = True
            running = previous_phase in (FORWARD, REVERSE)
            stops_running += running
            duty = f" at duty {before['en']:.0f}" if running else ""
            print(
                f"  t={row['t']:8.0f} ms  STOP   from {PHASE_NAMES[previous_phase]}{duty}, "
                "every pin low, the shaft is free"
            )
        if previous_phase == STOPPED and phase == IDLE:
            j = i
            while j + 1 < len(rows) and int(rows[j + 1]["ph"]) == IDLE:
                j += 1
            waited = j - i + 1
            idle_waits += waited >= IDLE_WAIT_TICKS
            print(f"  t={row['t']:8.0f} ms  ARMED  idle, the motor stays released ({waited * median_gap:.0f} ms)")

    ok = True
    for name, found in errors.items():
        if found:
            ok = False
            print(f"{len(found)} lines break the {name}:")
            for line in found[:MAX_SHOWN]:
                print(f"  {line}")
        else:
            print(f"the log keeps the {name} on all {len(rows)} lines")

    for count, what in (
        (starts, "a start from the D4 button"),
        (len(seen_phases & set(RUN_PHASES)) == len(RUN_PHASES), "forward, brake, reverse and brake"),
        (stops_running, "a stop while the motor was running"),
        (idle_waits, f"a re-arm that left the motor idle for {IDLE_WAIT_TICKS} ticks"),
        (starts_after_stop, "a start after a stop"),
    ):
        if not count:
            print(f"the session never showed {what}")
            ok = False

    _supply_report(rows, ref_v)

    if plot or save is not None:
        code = _plot(times_s, rows, ref_v, save, plot)
        if code:
            return code
    return 0 if ok else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--csv", type=Path, help="a logged CSV (default data/run.csv)")
    parser.add_argument("--ref-v", type=float, default=DEFAULT_REF_V, help="the Uno's 5V as the meter reads it")
    parser.add_argument(
        "--hold-ms", type=float, default=DEFAULT_HOLD_MS, help="the sketch's kResetHoldMs (default 1000)"
    )
    parser.add_argument("--phase-ms", type=float, default=DEFAULT_PHASE_MS, help="the sketch's kPhaseMs (default 1500)")
    parser.add_argument("--ramp-step", type=int, default=RAMP_STEP_PWM, help="the sketch's kRampStepPwm (default 8)")
    parser.add_argument("--run-pwm", type=int, default=RUN_PWM, help="the sketch's kRunPwm (default 160)")
    parser.add_argument("--plot", action="store_true", help="open a plot window")
    parser.add_argument("--save", type=Path, help="write the plot to this PNG")
    args = parser.parse_args()
    raise SystemExit(
        run(args.csv, args.plot, args.save, args.ref_v, args.hold_ms, args.phase_ms, args.ramp_step, args.run_pwm)
    )
