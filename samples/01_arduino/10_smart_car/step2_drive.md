# 10 - Smart Car, Step 2: Drive

Back to [10 - Smart Car](README.md) for safety, the build commands and the keys. Previous: [Step 1 - Bring-up](step1_bring_up.md).

The car takes two numbers, forward speed `v` and turn rate `w`, each from -1 to 1, and turns them into two signed wheel duties. A held arrow gives a twist at the manual speed level, and five scripted scenarios give tables of (v, w, time) rows. Each scenario waits 3 s with the motors released, runs once and ends with the car held still. The keys are in [Driving the car](README.md#driving-the-car); the tables are in [`scripts.h`](scripts.h):

| Key | Scenario | Rows after the wait | What it tests |
|---|---|---|---|
| 3 | square | forward 1 s at `v` 0.5, pause 0.5 s, spin left `kTurnMs` at `w` 0.5, pause, four times | open loop: does it close? |
| 4 | straight | forward 2 s at `v` 0.5, pause, reverse 2 s | both sides the same way; speed at 0.5 |
| 5 | spins | left 2 s at `w` 0.5, pause, right 2 s | the sides opposite; turn rate at 0.5 |
| 6 | arcs | `v` 0.8, `w` 0.5 for 4 s, pause, the mirror arc | scaling keeps the arc |
| 7 | steps | `v` 0.1, 0.2, 0.4, 0.7, 1.0, 1 s each | the deadband, duty to speed |

A scenario is limited by the obstacle guard like any autonomous mode: it needs a wall or object between 300 mm and 2 m ahead, and with no echo it creeps at `v` 0.25. For a measurement that must not depend on the room, drive by hand in free mode.

## What This Step Shows

1. **(v, w) is a twist**: `v` drives forward, `w` turns, positive to the left (counter-clockwise seen from above). The pose (x, y, heading) is a 2D transform, and each tick composes a small motion onto it, as a camera integrates its own velocity: x += v cos(th) dt, y += v sin(th) dt, th += w dt. The turn radius is v / w.
2. **Mixing keeps the arc**: left = v - w, right = v + w. When one wheel would pass full, both are scaled down by the same factor, so their ratio, and the arc, stay as commanded. Clipping only the fast wheel would make the arc wider than asked.
3. **Deadband**: below some duty a wheel does not turn, because the gearbox's static friction and the bridge drop take the voltage. `dutyFromCommand()` lifts every non-zero command above `min_duty`, so a small `v` still moves the car. The floor needs more than the box.
4. **Open loop drifts**: the car has no wheel encoders. Equal duties are not equal speeds: two motors never match, the pack sags, and four fixed wheels scrub sideways in every turn. A timed square never closes, and that gap is the case for feedback (step 4).
5. **Physical AI step**: (v, w) in [-1, 1] is the action space of every later policy on this car, teleop and behavior cloning included, like a Box action in Gymnasium. The firmware owns mixing, deadband and ramp, so a policy never sees a duty. The measured speed and turn rate convert the action to m/s and rad/s for a sim twin.

## Expected Output

The lamp blinks at 5 Hz whenever the wheels are commanded still (idle, the wait, the pauses, blocked) and at 1 Hz while they are told to move. With `kMinDuty` 60, 0.5 maps to 60 + 0.5 x 195 = 157.5, rounded to 158; the ramp gets there in 20 ticks, 0.4 s. At the manual level 0.4 an arrow gives 60 + 0.4 x 195 = 138. Predicted lines (the real ones and the compile size line go here after the first run of this version):

```
t_ms:9000,md:5,arm:0,st:0,v:0.40,w:0.00,mm:1210,ln:0,ir:70,l:138,r:138
t_ms:12000,md:3,arm:1,st:0,v:0.00,w:0.00,mm:1210,ln:0,ir:13,l:0,r:0
t_ms:15040,md:3,arm:0,st:0,v:0.50,w:0.00,mm:1210,ln:0,ir:13,l:158,r:158
```

The first is the up arrow held in guarded mode, the default, with nothing closer than 300 mm (`ir:70` is 0x46), the others the square after key 3 (`ir:13` is 0x0D): arming for 3 s, then row 0. These lines are the firmware's commands, not wheel speeds: the car has no encoders. Measured car numbers, filled in after Try It: floor `kMinDuty` ___, speed ___ m/s at `v` 0.5, turn rate ___ rad/s at `w` 0.5.

## Try It

1. **Deadband.** On the box, set `kMinDuty` to 0 and run scenario 5 (key 7): the steps are then duties 26, 51, 102, 179 and 255. Predict the step at which each side starts to turn, and write down its duty. Set `kMinDuty` a little above the larger of the two and run again: now every step turns, the first at the new `kMinDuty`. Repeat on the floor and keep the floor value.
2. **Scale, not clip.** With the floor `kMinDuty` from Try It 1, run scenario 4 (key 6) on the floor and measure the circle's diameter (lengthen the row if 4 s is less than a full circle). Then make `mixDiffDrive()` clip the fast wheel to 1 instead of dividing both, and run again. The radius goes as (right + left) / (right - left). If wheel speed follows the command, which holds when `kMinDuty` matches the real deadband, that is 1.23 / 0.77 = 1.6 scaled and 1.3 / 0.7 = 1.86 clipped: predict the clipped circle about 16 percent larger. If speed followed the duty instead (105 and 255 scaled, 119 and 255 clipped), the ratios are 360 / 150 = 2.4 and 374 / 136 = 2.75, about 15 percent. Wheel slip changes both radii, so compare the two runs, not the formula.
3. **Speeds and the square.** Run scenario 2 (key 4) on the floor and measure how far the forward row goes: over its 2 s, less a little for the ramp, that is the speed at `v` 0.5. Run scenario 3 (key 5) and mark the heading before and after the left spin: the angle over 2 s is the turn rate at `w` 0.5. Set `kTurnMs` to 90 degrees (pi / 2 rad) over that rate. Run the square (key 3) three times without touching the car, and measure how far it ends from where it started. Explain the gap.

## Key Concepts

### Arduino

- **Floats on an 8-bit chip**: the Uno has no floating-point unit, so avr-gcc does float math in software, a few to a few tens of microseconds per operation. A handful per 20 ms tick is nothing. `core/diff_drive` stays plain C++11 and is tested on the host.
- **Signed duty**: one `int` carries direction and size. `HBridgeMotor::drive()` maps it onto the bridge table and clamps at 255: `analogWrite()` keeps only the low 8 bits, so 300 would come out as 44.
- **Ramp the signed duty**: `DiffDrive` ramps each side with `rampToward()` and holds exactly 0 for one tick when the sign flips, where `drive()` releases the side, so the direction pins never flip under a duty.
- **A script is a table**: rows of (v, w, ms) in a `const` array, one per scenario. It is an open-loop policy indexed by time: the first policy this car runs.
- **Const tables live in RAM**: avr-gcc copies a `const` global array into RAM at startup, because flash needs other instructions to read. The five scripts take 34 rows x 10 bytes = 340 of the 2048 bytes. `PROGMEM` would keep them in flash, at the cost of copying each row out with `memcpy_P()`.
- **Keys without waiting**: `Serial.available()` and `Serial.read()` return at once, so reading keys fits in the 20 ms tick. A stop key releases both sides on that tick, with no ramp.

### Circuit 101

- **Duty to speed**: above the deadband, wheel speed roughly follows the average motor voltage, duty / 255 x (pack - bridge drop).
- **Battery sag**: the same duty is slower on a tired pack, one more reason open loop drifts.
- **Static friction**: starting a wheel takes more duty than keeping it turning. The deadband is the starting value.
- **Skid steering**: in a turn the four fixed wheels slide sideways, so a spin draws more current than a straight run, and the floor decides how far the car actually turns.

## Code Structure

- The sketch's tick pipeline is described in the [overview](README.md#code-structure). [`scripts.h`](scripts.h) holds the five scenario tables and `kTurnMs`.
- [`diff_drive.h`](../libraries/vnelab/src/core/diff_drive.h) and [`diff_drive.cpp`](../libraries/vnelab/src/core/diff_drive.cpp) in `core/`: two functions, `Twist`, `WheelDuty` and the `DiffDrive` class, no Arduino. A twist or command that is not a number counts as 0, so a bad command stops the wheel.
- [`script_player.h`](../libraries/vnelab/src/core/script_player.h) in `core/`: `Segment` and `ScriptPlayer`, which holds each row for its time on a fixed grid and ends still after the last row. The scenario tables stay in the sketch.

  ```cpp
  struct WheelCommand { float left; float right; };  // each -1 to 1, positive forward
  WheelCommand mixDiffDrive(float v, float w) noexcept;  // v, w clamped to -1..1, then scaled to fit
  int dutyFromCommand(float u, int min_duty, int max_duty) noexcept;  // 0 stays 0, else min to max, signed
  ```

- `HBridgeMotor::drive(int signed_pwm)` in [`hbridge_motor.h`](../libraries/vnelab/src/arduino/hbridge_motor.h) (written with the wheel check): forward above 0, reverse below, release at 0, clamped to 255.
- [`diff_drive_test.cpp`](../../../tests/cpp/core/diff_drive_test.cpp) covers:
  - straight (0.5, 0) gives (0.5, 0.5), a spin (0, 0.5) gives (-0.5, 0.5), and positive `w` turns left;
  - (0.8, 0.5) gives (0.231, 1.0) with the ratio kept, (2, 0) gives (1, 1), and no wheel passes 1 anywhere on a grid;
  - duties 0 -> 0, 1 -> 255, -1 -> -255 and 0.5 -> 158 (rounded), and 0.2 -> 51 with no deadband;
  - 0.01 -> 62, never below `min_duty`, and 1.5 -> 255;
  - a twist or command that is not a number gives a still wheel.
- The `drive()` cases in [`hbridge_motor_test.cpp`](../../../tests/cpp/arduino/hbridge_motor_test.cpp) check that a positive duty goes forward, a negative one reverses with the positive duty, `drive(0)` releases, and 300 or -300 gives 255.
- [`examples/diff_drive/diff_drive.ino`](../libraries/vnelab/examples/diff_drive/diff_drive.ino): no motors. After a reset it prints one line per twist: (v, w), the wheel commands and the duties.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| A wheel hums but does not turn at small `v` | `kMinDuty` is below the deadband. Raise it (Try It 1). |
| The car curves on a straight row | The two sides never match in open loop. Measure the curve; step 4 closes a loop around a sensor. |

Next: [Step 3 - Obstacle Stop](step3_obstacle_stop.md).
