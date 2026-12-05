# Firmware

C++ that runs on a microcontroller and is used by more than one sample. Lessons stay in `samples/`. Code that a later robot depends on moves here.

The first library comes from `samples/01_arduino/13_serial_protocol`: the line protocol (`shoulder 90.00`, one number back) that the host side speaks in [`serial_joint.py`](../src/vertexnova/lab/robots/serial_joint.py). The smart car and later boards reuse it.

## Layout, when the first library lands

```
firmware/
  libraries/<name>/src/<name>.h, <name>.cpp   Arduino library format
  <board_app>/<board_app>.ino                 a sketch a robot runs
```

## Rules

- Style: [`.clang-format`](../.clang-format), the VertexNova C++ style (4 spaces, 120 columns). Format with `uvx --from clang-format==17.0.6 clang-format -i <file>`.
- Every sketch compiles in CI for `arduino:avr:uno`.
- A sketch that drives an actuator has an estop path and a command timeout.
