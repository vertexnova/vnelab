# 05 Serial host

One task. The Spark sends one angle and the Uno replies with the measured angle only.

## Parts for this task

The task 04 joint, plus the USB cable you already use for upload. Upload and the serial monitor share `/dev/ttyACM0`. Close the monitor before you upload again.

## Behavior to write

Folder `05_serial_host`. Baud `115200`.

- A line `shoulder 90.00` sets the target.
- The reply is one number, such as `87.40`, and nothing else. Words stay on the LCD.
- Cut the target to 0 through 180 before the motor moves.
- The closed loop and the estop from task 04 stay.

Then write `examples/pi/serial_host.py` so this command works from the repo root:

```bash
PYTHONPATH=src python3 examples/pi/serial_host.py /dev/ttyACM0 shoulder 90
```

The bytes on the wire are the same line as `format_joint_command` in `src/vertexnova/lab/robots/serial_joint.py`.

## Done when

The number printed on the Spark matches the angle on the LCD, and a second command with a new angle becomes the new target.

Stop here.
