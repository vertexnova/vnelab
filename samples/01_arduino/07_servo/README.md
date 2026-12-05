# 07 Servo

Drive one SG90 from a potentiometer on the Arduino. Then put two servos on the kit supply, tie the grounds, and watch the voltage while they move.

The lab command for that joint is one ASCII line, `joint 90.00`. `SerialJoint` sends it when a port is open. This example runs the same command against the simulator in `configs/servo.yaml`.

Done when the meter has shown the supply dip, and this example prints a position within half a degree of 90.

## Run

```bash
uv run python samples/01_arduino/07_servo/main.py
```
