"""Task 1: an LED circuit with a resistor, and diagnostics for the bench supply."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _boot import install

ROOT = install()

from vertexnova.lab.circuit import led_circuit
from vertexnova.lab.diagnostics import diagnose, failed
from vertexnova.lab.hardware import load_hardware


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
