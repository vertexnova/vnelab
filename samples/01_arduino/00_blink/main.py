"""01_arduino/00_blink: bench check with no hardware.

Takes the supply voltage you measured (configs/bench.yaml) and the resistor you used (--resistor), and
applies Ohm's law to them. It verifies your numbers against the rules, not the circuit itself: the
Uno blinking is the hardware proof. Two fixed demo cases show the other faults.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from vertexnova.lab.circuit import led_circuit
from vertexnova.lab.diagnostics import diagnose, failed
from vertexnova.lab.hardware import load_hardware

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_RESISTOR_OHMS = 1000.0


def run(resistor_ohms: float = DEFAULT_RESISTOR_OHMS) -> int:
    hardware = load_hardware(ROOT / "configs" / "bench.yaml")
    checks = diagnose(hardware)
    for check in checks:
        print(f"{'ok' if check.ok else 'FAIL':4} {check.name}: {check.detail}")

    measured = hardware.supply_measured_v
    supply_v = measured if measured is not None else (hardware.supply_nominal_v or 5.0)
    mine = led_circuit(supply_v, resistor_ohms, short=False)
    current = "n/a" if mine.current_ma is None else f"{mine.current_ma:.2f} mA"
    print(f"your circuit: {supply_v:g} V, {resistor_ohms:g} ohm -> {current}, lit={mine.lit} fault={mine.fault}")

    bare = led_circuit(supply_v, None, short=False)
    shorted = led_circuit(supply_v, resistor_ohms, short=True)
    print(f"demo, no resistor: fault={bare.fault}")
    print(f"demo, short: fault={shorted.fault}")

    if failed(checks) or not mine.lit or bare.fault != "resistor" or shorted.fault != "short":
        return 1
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--resistor", type=float, default=DEFAULT_RESISTOR_OHMS, help="resistor in ohms (default 1000)")
    raise SystemExit(run(parser.parse_args().resistor))
