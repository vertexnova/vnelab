"""01_arduino/00_blink: bench check with no hardware.

Runs the LED rules on fixed example values (5 V, 220 ohm) and checks configs/bench.yaml, including the
supply voltage you measured. It verifies the rules and the config, not the circuit you built.
"""

from __future__ import annotations

from pathlib import Path

from vertexnova.lab.circuit import led_circuit
from vertexnova.lab.diagnostics import diagnose, failed
from vertexnova.lab.hardware import load_hardware

ROOT = Path(__file__).resolve().parents[3]


def run() -> int:
    checks = diagnose(load_hardware(ROOT / "configs" / "bench.yaml"))
    lit = led_circuit(5.0, 220, short=False)
    bare = led_circuit(5.0, None, short=False)
    shorted = led_circuit(5.0, 220, short=True)
    for check in checks:
        print(f"{'ok' if check.ok else 'FAIL':4} {check.name}: {check.detail}")
    print(f"led lit={lit.lit} fault={lit.fault}")
    print(f"no resistor fault={bare.fault}")
    print(f"short fault={shorted.fault}")
    if failed(checks) or not lit.lit or bare.fault != "resistor" or shorted.fault != "short":
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
