# 09 Teach and replay

One task. Move the arm to a few poses, store them, and play them back slowly. This is how the Project Hub arms pick up a block before anyone solves a point in the plane.

Read these two projects first:

- [Arduino Robotic Arm](https://projecthub.arduino.cc/milespeterson101/arduino-robotic-arm-8b8601). One button saves a pose. Another plays the saved list. Five poses are enough to grab a light object. The first move must be slow.
- [Recordable Cardboard Robot Arm](https://projecthub.arduino.cc/ryan6534/recordable-cardboard-robot-arm-4b6783). The computer stores the list and sends one pose at a time. The Uno only moves the joints.
- [Robot Arm Automation](https://projecthub.arduino.cc/danielgass/robot-arm-automation-c4e0cb). The stored poses survive power-off. A command past a mechanical stop makes the motor heat. Keep every saved angle inside the travel from task 06.

## Parts for this task

The two-joint arm and the gripper from task 08. No new parts. The Pi sends the lines. The Uno stores the poses.

## Behavior to write

Folder `09_teach_replay`. Baud `115200`.

- `shoulder 40` and `elbow 50` still move one joint and reply with the measured angle.
- `record` stores the current shoulder angle, elbow angle, and gripper angle. The LCD shows `SAVED 1` through `SAVED 5`. A sixth record is ignored.
- `play` walks the saved poses in order. Each joint uses the speed cap from task 04. The next pose starts only when every joint is inside 2 degrees. Estop stops the playback and releases the motors.
- Write the five poses to EEPROM, including a count. After a reset or a power cycle, `play` still runs the same list.
- `clear` sets the count to zero.

```bash
PYTHONPATH=src python3 examples/pi/serial_host.py /dev/ttyACM0 shoulder 40
PYTHONPATH=src python3 examples/pi/serial_host.py /dev/ttyACM0 elbow 70
```

`record`, `play`, and `clear` are single words. Send them with the same serial port, for example `printf 'record\n' > /dev/ttyACM0`. Close any monitor first.

## Done when

You can teach an approach, a lower pose, and a lift, unplug the USB cable, plug it back in, and `play` repeats those three poses without a slam. Estop stops the motion.

Stop here. Task 10 calculates a point instead of replaying one you taught.
