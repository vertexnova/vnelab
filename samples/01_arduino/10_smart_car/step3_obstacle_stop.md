# 10 - Smart Car, Step 3: Obstacle Stop

Back to [10 - Smart Car](README.md) for safety, the build commands and the keys. Previous: [Step 2 - Drive](step2_drive.md).

The car stops for what is in front of it, in every mode but the one where you watch it yourself. A guard limits forward speed by the range ahead, a deadman ends a held arrow 0.3 s after the last repeat, and an avoid mode uses the pan servo to find a way round. Keys and modes are in [Driving the car](README.md#driving-the-car).

**Avoid mode** (key 2) is a state machine of its own, `AvoidBehavior`, inside the AVOID mode. It cruises at `v` 0.4. A range under 350 mm stops the car, then the pan servo looks right, then left, waiting 0.7 s each time because the sensor's median of the last five pings needs that long to refill, and the car turns toward the side with more room. If both sides are under 350 mm it backs up first. After a turn it stands still for 0.7 s with the servo ahead, so it never drives on a stale reading. A side with no echo counts as far. A sideways reading never moves the car forward: after the servo has looked to a side, the guard holds forward until 7 pings have been taken with it ahead (two while it swings back, then the whole median window), about 0.4 s. That covers an arrow that takes over mid-look; avoid itself waits longer, in its turn and settle. The trigger (350 mm) is above the guard's stop range (200 mm), so the car looks before the guard has to catch it; the guard stays on underneath as the last line.

## What This Step Shows

1. **Stopping distance is time x speed plus braking**: a range reading is old by the time the car acts on it. The median of five pings lags two pings (120 ms), a tick adds up to 20 ms, and the ramp takes 0.4 s to bring the duty from 158 to 0, during which the car still rolls. At a speed `s` m/s that is about `s` x 0.14 s + `s` x 0.2 s = 0.34 `s`, so 10 cm at 0.3 m/s; the guard's 200 mm must be more than that. These are predictions to measure, because the car's speed is not measured yet.
2. **Hysteresis**: forward blocks below 200 mm and clears only above 300 mm, so a reading that wobbles around one distance cannot make the car stutter.
3. **No echo is not clear**: the sensor reads nothing for a distant wall, for a surface that deflects the sound (a slanted one, a soft one) and for an object closer than 2 cm. The guard cannot tell these from open space, so with no echo forward is capped at a creep. A block survives a short loss of echo, and 0.5 s of no echo in a row releases it to the creep; without that release, a hand that blocked forward and then moved away, leaving an open room with no echo, would hold the car still for good. The next echo under 200 mm blocks again at once.
4. **The guard checks one direction**: it limits forward `v` only, so a blocked car can still turn and back away, and reverse is never checked: the car has no sensor behind it.
5. **A state machine inside a state machine**: the top level, `CarModeMachine`, chooses the mode; `AvoidBehavior` steps through settle, cruise, halt, look right, look left, decide, back up and turn. Every transition runs one function, `enterMode()`, that releases both sides first, so a mode never inherits the last one's motion, and a stop is never undone by a held arrow.
6. **Physical AI step**: the guard is the layer that no policy can override. A script, the avoid mode, the line follower and later a learned policy all pass through it, and only a human in free mode can skip it, on purpose. The same split, a policy above a safety filter that clips its action, is how a learned policy is run on a real robot.

## Expected Output

The first run is on the box, wheels off. There the guard has stopped the wheels at a hand and avoid mode has run its steps; the lines below are still predictions. For a hand held 150 mm in front of the sensor in guarded mode (the default) with the up arrow held (`ir:70`; the arrow's level is 0.4):

```
t_ms:21160,md:5,arm:0,st:0,v:0.40,w:0.00,mm:480,ln:0,ir:70,l:138,r:138
t_ms:21180,md:5,arm:0,st:1,v:0.00,w:0.00,mm:150,ln:0,ir:70,l:130,r:130
t_ms:21520,md:5,arm:0,st:1,v:0.00,w:0.00,mm:150,ln:0,ir:70,l:0,r:0
```

The twist drops to 0 on the tick the range falls under 200 mm, but the duty ramps down by 8 a tick, so the wheels take 17 more ticks (0.34 s) to stop; that is the braking part of the stopping distance. In avoid mode (key 2) with a wall ahead: 3 s of arming, 0.7 s settling, cruising at `v` 0.4 (duty 138), then below 350 mm `st` goes 1 (halt), 2 (look right, the servo turns when `kHasPanServo` is true), 3 (look left), 4, then 6 with `w` of 0.5 toward the larger side, then 7 and cruising again.

## Try It

1. **Stopping distance.** Wheels on, on the floor, 1 m from a wall with a box at its foot. In guarded mode (the default), drive the car at the wall by holding the up arrow at levels 0.4, 0.7 and 1.0 (`#`, `*`), and measure from the wall to the front of the car. Predict 0.34 `s` + the stop range, and compare. Then change `kGuardStopMm` so that the highest level stops 5 cm short of the wall.
2. **The band.** Hold a hand at 250 mm in front of the sensor while driving forward: it should not block (it was clear). Move it to 150 mm, then back to 250 mm: it stays blocked until 300 mm. Watch `st` and `mm`.
3. **No echo.** Aim the car at a slanted piece of cardboard, then at a cushion, and read `mm`. Which one gives 0? What does forward do then?
4. **Blind reverse.** In guarded mode reverse toward a wall. Does the car stop? Explain, and say what you would add to make it safe.
5. **Avoid.** Put two boxes ahead, one near on the left and one far on the right. Predict the turn direction from the look-right and look-left ranges in `mm`, then run key 2. Measure how many degrees the turn rotates the car and set `turn_ms` in `kAvoidConfig` so a turn is about 90 degrees.

## Key Concepts

### Arduino

- **A pin-change interrupt, not a timer**: the IR receiver on D12 is read by a pin-change interrupt, one `ISR(PCINT0_vect)` in the sketch that calls `IrReceiver::onPinChange()`. It reads the pin and time-stamps each falling edge with `micros()`; `NecDecoder`, plain C++ with integers only, turns the times into codes. No timer is used, so the Servo library (Timer1) and the PWM pins are left alone.
- **A mailbox between the interrupt and the loop**: the interrupt writes one code into `volatile` fields; the loop copies it out with interrupts off, as `Estop` does, so it never reads half a code. A repeat does not replace a press still waiting.
- **NEC timing**: a falling edge to the next is 13.5 ms for the lead, 1.125 ms for a 0 and 2.25 ms for a 1, and 11.25 ms for a repeat. The decoder accepts 8 percent either way and starts again from any edge that fits nothing, so a glitch costs one code.
- **Hold-to-drive**: a held key sends a repeat about every 108 ms. The `Deadman` holds the twist 300 ms from the last one, so two lost repeats are not a stop and a released key is.
- **Ping rate**: the HC-SR04 needs about 60 ms between pings, so the sketch pings every third tick. `pulseIn()` waits for the echo, up to 12 ms here, inside the 20 ms tick.
- **A switch on an enum is a state machine**: no class per state, no virtual calls and no RAM for them. The transitions are in one `handle()` and one `update()`, and the tests walk each row.

### Circuit 101

- **The IR receiver module**: a photodiode, an amplifier and a 38 kHz band-pass filter, so room light and sunlight do not trigger it. It idles HIGH and goes LOW while it sees the carrier, which is why the decoder times falling edges.
- **A beam, not a line**: the HC-SR04 sees a cone about 15 degrees either side. A thin chair leg between its edges, or a surface angled away, reflects nothing back.
- **The servo**: pulses of 900, 1500 and 2100 us put the pan servo about 60 degrees right, ahead and 60 degrees left. A servo that is pushed against its end stop draws its stall current and buzzes, so keep the pulses inside 700 to 2300 us.

## Code Structure

- [`10_smart_car.ino`](10_smart_car.ino): `readKeys()`, `enterMode()` and `loop()`, as in the [overview](README.md#code-structure).
- [`car_modes.h`](../libraries/vnelab/src/core/car_modes.h): `CarMode`, `CarCommand` and `CarModeMachine`, tested row by row in [`car_modes_test.cpp`](../../../tests/cpp/core/car_modes_test.cpp).
- [`obstacle_guard.h`](../libraries/vnelab/src/core/obstacle_guard.h) and [`deadman.h`](../libraries/vnelab/src/core/deadman.h).
- [`avoid_behavior.h`](../libraries/vnelab/src/core/avoid_behavior.h): `AvoidConfig`, `Look` and `AvoidBehavior`; its test includes a randomized run that checks a forward twist only ever comes from cruise.
- [`nec_decoder.h`](../libraries/vnelab/src/core/nec_decoder.h) and [`ir_receiver.h`](../libraries/vnelab/src/arduino/ir_receiver.h); the host fake in [`tests/cpp/fake/`](../../../tests/cpp/fake/) has the pin-change registers so the receiver can be tested.
- [`ir_receiver.ino`](../libraries/vnelab/examples/ir_receiver/ir_receiver.ino): prints every code a remote sends, to learn its buttons.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| The pan servo buzzes but does not turn, or always points the same way | It is jammed or its gears are stripped. A stalled servo heats and puts noise on the 5 V the IR receiver uses. Set `kHasPanServo` to false: the servo gets no pulses, the sensor stays where it is set by hand (straight ahead), and avoid mode, blocked, backs up and turns right. Fit a new SG90, then set it back to true and calibrate `kPanAheadUs`. |
| Avoid mode never turns, or looks the wrong way | Check `kPanAheadUs` by eye: the sensor must look along the car when the servo is ahead. If right and left are swapped, swap `kPanRightUs` and `kPanLeftUs`. |
| A scenario or guarded driving crawls at 0.25 | No echo: nothing within 2 m, or a soft or slanted surface. The guard treats no echo as unknown, not clear. Drive by hand in free mode, or aim at a wall. |

Next: [Step 4 - Line Follow](step4_line_follow.md).
