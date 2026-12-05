# 01 Bench circuit

Wire an LED, a 220 ohm or 330 ohm resistor, and a button on the Arduino breadboard. Measure 5 V and continuity before you trust the sketch. Unplug the board before you move a wire.

This example checks the same rules in code: a bare LED is a resistor fault, a 5 V to ground link is a short, and `configs/bench.yaml` passes diagnostics.

Done when you can rebuild the LED circuit from a blank breadboard in ten minutes, and `python3 examples/01_bench_circuit/main.py` prints `led lit=True`.
