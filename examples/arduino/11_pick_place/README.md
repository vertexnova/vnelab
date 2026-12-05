# 11 Pick and place

One task. The arm runs one pick, and a phase changes only when the measurement says that phase is done.

## Parts for this task

The homed arm, the gripper, the ultrasonic, and the Pi camera.

## Behavior to write

Folder `11_pick_place`. Boot holds. The lamp stays off until the serial line `enable` arrives and estop is not pressed. Then:

1. Home
2. Ready pose `(60, 140)` mm
3. Approach `(50, 125)`
4. Descend `(50, 105)`, but only after `see 1`
5. Grasp, and only if the ultrasonic stays at or under 12 cm
6. Lift `(50, 125)` with the gripper held closed
7. Place `(80, 115)`
8. Release
9. Retreat `(60, 140)`

A motion phase advances when the fingertip is inside 8 mm. A phase that does not finish latches the lamp and the LCD shows one of `NO SEE`, `NO GRASP`, `NO HOME`, `TIMEOUT`, `UNREACH`, or `STOP`. Reset returns to `WAIT ENABLE`.

These points fit 100 mm links with both angles inside 8 to 130 degrees. If you change the link lengths, check the angles again before you run it.

Write `examples/pi/see_object.py`. It sends `see 1` when a red object fills the center of the frame, otherwise `see 0`. One process owns the port:

```bash
python3 examples/pi/see_object.py --port /dev/ttyACM0 --enable
```

This sketch ignores `shoulder` and `elbow` lines.

## Done when

The LCD reads `DONE` for a real pick, or a missing object fails with `NO SEE` or `NO GRASP` instead of closing on empty air.

The poses you stored in task 09 are the backup if a calculated point is wrong. This is the last bench task before the SO-101.
