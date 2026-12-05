# 06 Home and limits

One task. A switch click becomes zero for the shoulder. Motion stays inside a measured travel.

## Parts for this task

- One switch at the end of shoulder travel, `D3` to ground

## Behavior to write

Folder `06_home_limits`.

- On boot, creep toward the switch at a low PWM.
- When `D3` reads low, store the pot reading as zero and brake.
- Then hold 40 degrees from that zero.
- Cut later targets to 8 through 120.
- If 8 seconds pass with no click, show `NO HOME` and release the motor. Reset tries again.
- Estop still releases the driver.

Reverse creep must move into the switch, and the raw pot number must fall while it creeps. Swap the motor wires if it creeps the other way.

## Done when

The LCD reads `HOMED` and the joint stops off the switch, near 40.

Stop here.
