# 07 Two joints

One task. The elbow joins the shoulder. This is the arm.

## Parts for this task

- Second car-kit motor on the other H-bridge channel
- Second potentiometer on `A1`
- Second home switch on `D4`
- Elbow enable `D6`, direction `D10` and `D11`

## Behavior to write

Folder `07_two_joints`.

- Both joints home together, then each holds 40 degrees.
- `shoulder 60` and `elbow 50` each set one target and reply with that joint's measured angle only.
- Targets are cut to 8 through 120.
- LCD shows both angles, then `HOMING`, `HOMED`, `NO HOME`, or `STOP`.

```bash
PYTHONPATH=src python3 examples/pi/serial_host.py /dev/ttyACM0 shoulder 60
PYTHONPATH=src python3 examples/pi/serial_host.py /dev/ttyACM0 elbow 50
```

## Done when

Both joints home, and each command moves only the joint you named.

Stop here.
