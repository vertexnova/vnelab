# 13 Serial protocol

One task. The host (Mac, Spark, or Pi) sends one angle and the Uno replies with the measured angle only.

## Parts for this task

The task 12 joint, plus the USB cable you already use for upload. Upload and the serial monitor share `/dev/ttyACM0`. Close the monitor before you upload again.

## Behavior to write

Folder `13_serial_protocol`. Baud `115200`.

- A line `shoulder 90.00` sets the target.
- The reply is one number, such as `87.40`, ended by a newline, and nothing else. Words stay on the LCD. The host reads with `readline`, so a reply without the newline times out.
- Cut the target to 0 through 180 before the motor moves.
- The closed loop from task 12 and the estop from task 06 stay.

Then write `host.py` in this folder so this command works from the repo root:

```bash
uv run --extra hardware python samples/01_arduino/13_serial_protocol/host.py /dev/ttyACM0 shoulder 90
```

The bytes on the wire are the same line as `format_joint_command` in `src/vertexnova/lab/robots/serial_joint.py`.

## Done when

The number printed on the host matches the angle on the LCD, and a second command with a new angle becomes the new target.

Stop here.
