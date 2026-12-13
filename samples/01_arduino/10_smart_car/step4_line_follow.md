# 10 - Smart Car, Step 4: Line Follow

Back to [10 - Smart Car](README.md) for safety, the build commands and the keys. Previous: [Step 3 - Obstacle Stop](step3_obstacle_stop.md).

Key 1: after 3 s the car follows a dark line on a light floor, and goes back to idle if it has been off the line for 1 s. It is the car's first hand-written policy: three sensors in, a twist out.

**Line follow mode** reads the three sensors of the ELEGOO line module, which pull their output LOW over a dark line, and turns them into a position from -1 (line far to the left) to +1 with five values: left alone -1, left and middle -0.5, middle 0, middle and right +0.5, right alone +1. A `Pid` on that position gives the turn rate, with the sign flipped so that a line on the left turns the car left, and the speed falls from 0.3 to 0.15 at the edge of the line. With no sensor on the line the car keeps turning toward the side it was last seen on, and after 1 s it stops and goes back to idle, so a car that has left the track does not wander off.

Set the module up first with the [`line_sensors`](../libraries/vnelab/examples/line_sensors/line_sensors.ino) example: turn each trimmer until `l`, `m` and `r` read 1 over black tape (19 mm electrical tape on a light floor works) and 0 over the floor, with the module 1 to 2 cm above it.

## What This Step Shows

1. **Three bits make five positions**: left alone, left and middle, middle, middle and right, right alone. A bang-bang follower (turn hard whichever sensor sees the line) weaves, because the signal jumps from one to the next; a proportional follower turns by how far off it is.
2. **P, I and D**: `kp` turns by the position, `kd` by how fast it is changing (a step of 0.5 in 20 ms is 25 a second, so `kd` is small), and `ki` is 0 because a steady offset is a curve, not a drift. The integral is clamped and the first derivative is skipped, so the controller cannot wind up or kick.
3. **Speed against gain**: the faster the car, the less distance a tick covers and the further off the line it is by the time it reacts, so a gain that follows at 0.3 weaves at 0.6. The speed falls from 0.3 to 0.15 at the edge of the line to give the turn time.
4. **Lost is a state**: with no sensor on the line the follower keeps turning toward the side it last saw, then stops and says so. A policy that has left its training distribution should stop, not wander.
5. **Physical AI step**: this is the first policy that closes a loop on a sensor. Behaviour cloning later replaces its body with a network that sees a camera image and gives the same twist; the guard below and the action it produces stay the same.

## Expected Output

Not yet run on the car. With the sensors set up by the `line_sensors` example, and the car centred on the tape, key 1 gives after the 3 s arming time, with `ln:2` (middle sensor only) and the speed at the 0.3 cruise:

```
t_ms:40580,md:1,arm:0,st:0,v:0.30,w:0.00,mm:480,ln:2,ir:22,l:119,r:119
t_ms:40600,md:1,arm:0,st:0,v:0.23,w:-0.40,mm:480,ln:3,ir:22,l:127,r:111
t_ms:41200,md:1,arm:0,st:0,v:0.23,w:-0.15,mm:480,ln:3,ir:22,l:133,r:75
```

The cruise duty is 60 + 0.3 x 195 = 118.5, rounded to 119. The second line is the line drifting to the right (`ln:3`, middle and right): the position is 0.5, so the speed falls to 0.225 and the turn is to the right (negative). On the tick of the step the derivative adds 0.01 x 0.5 / 0.02 = 0.25 to the 0.15 from `kp`, so `w` is -0.40 for one tick and then -0.15; the duties ramp 8 a tick toward 133 and 75. Off the line, `st` goes to 1 and after 1 s `md` goes to 0. These numbers come from the host code (`DiffDrive` and `LineFollower` run on a laptop), not from the car.

## Try It

1. **Set up the sensors.** Run `line_sensors`, put the car over tape and floor, and turn each trimmer until `l`, `m` and `r` read 1 over the tape and 0 over the floor. Write down the height of the module above the floor.
2. **Tune by hand.** On a loop of tape with two curves, start at the sketch's `kp` 0.3 and `kd` 0.01 and raise `kp` until the car follows the curves, then until it weaves, and keep a value a little below the weave. Then add `kd` in steps of 0.005 and see if the weave lessens.
3. **Speed against gain.** At the `kp` you kept, raise `cruise_v` from 0.3 in steps of 0.1 until it leaves a curve. Which gain brings it back, and how much does the speed gain?
4. **Lost.** Lift the car off the line and put it down 20 cm to the side. What happens in the first second, and after it? Where does `st` show it?

## Key Concepts

### Arduino

- **A controller as a class**: `Pid` holds its integral and last error, and takes `dt` as an argument, so the same class works at any tick rate and is tested with exact numbers on the host.
- **Digital reads in one place**: `LineSensors` reads the three pins and hides the module's polarity, so the follower never sees a voltage level.
- **Sign conventions**: `w` is positive to the left, a line on the left is a negative position, so the turn is minus the Pid's output. One test pins the sign so a later change cannot flip it.

### Circuit 101

- **Reflectance sensing**: an infrared LED shines on the floor and a phototransistor sees how much comes back; black tape returns little. A comparator on the module turns that into a bit against the trimmer's threshold, and lights its red LED when the bit is on.
- **Distance and ambient light**: the reading depends on the height above the floor and on the light in the room, so set the trimmers where the car will run.

## Code Structure

- [`line_follower.h`](../libraries/vnelab/src/core/line_follower.h) and [`pid.h`](../libraries/vnelab/src/core/pid.h), tested in [`line_follower_test.cpp`](../../../tests/cpp/core/line_follower_test.cpp) and [`pid_test.cpp`](../../../tests/cpp/core/pid_test.cpp).
- [`line_sensors.h`](../libraries/vnelab/src/arduino/line_sensors.h), tested against the fake core in [`line_sensors_test.cpp`](../../../tests/cpp/arduino/line_sensors_test.cpp).
- [`line_sensors.ino`](../libraries/vnelab/examples/line_sensors/line_sensors.ino): prints the three bits, to set the trimmers.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| Line mode stops after a second, or never turns | The sensors never see the line. Check `ln` in the telemetry over the tape: it should show 2 for the middle sensor alone and 7 over a wide mark. Adjust the trimmers, and the height of the module over the floor. |
| Line mode weaves, or leaves a curve | `kp` too high weaves and too low leaves the curve; `kd` too high shakes (the position moves in steps of 0.5). Tune `kp` first, at a low `kLineConfig` cruise speed. |

Back to the [overview](README.md). Next track: [`02_raspberry_pi/00_os_ssh_uv`](../../02_raspberry_pi/00_os_ssh_uv/README.md).
