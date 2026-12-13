# 10 - Smart Car, Step 1: Bring-up

Back to [10 - Smart Car](README.md): do its safety checks first. Wheels off, car on its box.

The car spins each side alone, forward and then in reverse, then both sides forward and in reverse, then brakes, and repeats. The wheels stay off until every direction is right. The cycle is the `car_pin_map` library example, the car's wheel check, so it can be uploaded again whenever a motor or cable changes:

```bash
arduino-cli compile --fqbn arduino:avr:uno --warnings all --library samples/01_arduino/libraries/vnelab samples/01_arduino/libraries/vnelab/examples/car_pin_map
arduino-cli upload -p <port> --fqbn arduino:avr:uno samples/01_arduino/libraries/vnelab/examples/car_pin_map
```

## What This Step Shows

1. **The shield fixes the pin map**: the car's pins come from the shield's ports, so they get their own map, `car_pins`. The bench map `pins` stays for the breadboard; on the car its `motorPinsBegin()` would drive D10, which is a line-sensor output there.
2. **Two channels, four motors**: each L298N channel drives the two motors on one side in parallel. The voltage is the same for both, so their currents add.
3. **Forward and the sides are set in code**: which channel drives which side, and which IN pin is forward, depend on how the motor leads were plugged in. On our car channel B drives the left wheels and channel A the right, the other way round from ELEGOO's docs, and forward is IN3 high on the left and IN2 high on the right. The sketch builds them as `HBridgeMotor g_left(kEnb, kIn3, kIn4)` and `g_right(kEna, kIn2, kIn1)`, so a different car is fixed in two lines of code, not a rewire.
4. **RESET is the start, the switch is the stop**: there is no free interrupt pin for an estop and no room on the car for a button. Switching on or pressing RESET is the deliberate start. The motors stay released for 3 s, with the lamp on the stop pattern, so there is time to step back.
5. **Physical AI step**: every robot is brought up this way: write down its map and power path, move each actuator alone in a safe pose, and measure the numbers. The SO-101 gets the same in `04_follower/03_diagnostics`.

## Expected Output

After RESET the D13 lamp blinks at 5 Hz for 3 s and nothing moves. Then the cycle repeats every 13 s, with the lamp at 1 Hz: left forward 2 s (`ph` 1), left reverse, right forward, right reverse, both forward, both reverse (`ph` 6), each 2 s, then both brake 1 s (`ph` 7). Forward means the top of the wheel moves toward the front of the car. Each duty ramps 8 counts a tick to 150, and a reversal ramps down through 0 first. Each telemetry line carries `t_ms`, the phase `ph` and the signed duties `l` and `r`; watch them in the Serial Monitor at 115200. A predicted line (the real lines and the compile size line go here after the first run):

```
t_ms:3400,ph:1,l:150,r:0
```

## Try It

1. **Which way is forward.** Before the first run, predict from Figure 1 which way each side turns in `ph` 1 and 3. Watch. If a side turns backward, swap its two IN pins where the sketch builds that `HBridgeMotor`, and nowhere else.
2. **Four plugs, two channels.** Predict that the module joins its four motor plugs two per channel, so the two motors of a side always turn together. Check it with the battery off: unplug both motors of one side, set the meter to continuity, and touch the same pin of the two empty plugs. A beep (near 0 ohms) means the board joins them; one plug from each side should stay silent. Then plug back all but one motor, switch on and press RESET: in each phase, which wheel stays still? Write the map in [`hardware/bom.md`](../../../hardware/bom.md).
3. **Where the volts go.** Measure the pack at rest (`ph` 0), the pack during `ph` 5, and one motor port during `ph` 5. The meter averages the PWM, so predict that the port reads about 150/255 x (pack - bridge drop). Then set `kTestPwm` to 255 for one run: the difference between pack and port is now the bridge drop. Write the three numbers in `hardware/bom.md`.

## Key Concepts

### Arduino

- **A pin map per robot**: `vne::lab::car_pins` sits beside `vne::lab::pins` with the same contract (`motorPinsBegin()` first in `setup()`, `motorPinsLow()` drops the enables first) and different numbers. `HBridgeMotor`, `RangeSensor` and `StatusLamp` take their pins as arguments, so they run on both.
- **Why these pins**: both enables are on Timer0 (D5, D6, 976.6 Hz, shared with `millis()`). The Servo library takes Timer1, so D9 and D10 lose PWM, and the shield uses them only as a direction pin and a sensor input. ELEGOO's IR library takes Timer2 (D3, D11), which carry only a servo signal and a direction pin; ours does not, because the receiver on D12 is read with a pin-change interrupt (`IrReceiver`, group PCINT0), so Timer2 stays free. Every PWM output sits on a timer that nothing else needs.
- **D0 and D1 are the USB serial**: whatever drives D0 talks over the USB chip.
- **Arm delay**: phase 0 holds every motor released for 3 s, and `StatusLamp` shows the stop pattern until motion is allowed.

### Circuit 101

- **Two Li-ion cells in series**: 4.2 V full, 3.7 V nominal, about 3.0 V empty per cell, so 8.4, 7.4 and 6.0 V for the pack. Running it flat shortens its life.
- **Vin and the regulator**: the Uno makes its 5 V from Vin with a linear regulator, which wants about 7 V in. A tired pack under motor load dips below that, and the Uno resets.
- **Bridge drop**: the L298N has two bipolar transistors in the current path. The datasheet's total is 1.8 V typical at 1 A (3.2 V max); with the wheels off the current is low, so expect less.
- **Parallel motors**: same voltage, currents add. A long stall of both motors on one side can pass the L298N's 2 A per channel.

## Code Structure

- [`examples/car_pin_map/car_pin_map.ino`](../libraries/vnelab/examples/car_pin_map/car_pin_map.ino): the wheel check. The phase cycle (`enum class Phase`, whose numbers are `ph`, and `nextPhase()`), the arm delay, one signed duty per side through `rampToward()`, and `HBridgeMotor::drive()` from step 2. It replaces ELEGOO's Lesson 1 sketches: each side's rotation and forward-back are phases, and the speed sweep is the ramp.
- [`car_pin_map.h`](../libraries/vnelab/src/arduino/car_pin_map.h) and [`car_pin_map.cpp`](../libraries/vnelab/src/arduino/car_pin_map.cpp), modelled on [`pin_map.h`](../libraries/vnelab/src/arduino/pin_map.h) and included from `vnelab.h`. They hold `namespace vne::lab::car_pins` with `kEna`, `kEnb`, `kIn1` to `kIn4`, `kPanServo`, `kTrigger`, `kEcho`, `kLineLeft`, `kLineMiddle`, `kLineRight`, `kIrReceiver`, `kLamp`, `kMotorPins[]` (enables first), `motorPinsBegin()` and `motorPinsLow()`.
- [`car_pin_map_test.cpp`](../../../tests/cpp/arduino/car_pin_map_test.cpp), modelled on [`pin_map_test.cpp`](../../../tests/cpp/arduino/pin_map_test.cpp) with `fake::mode()` and `fake::level()`. It checks that after `motorPinsBegin()` every motor pin is an output and low, that the enables come first, that every function has its own pin, that no line-sensor pin, `kEcho`, `kIrReceiver`, D0 or D1 becomes an output, and that the bench map's `kMotorBIn1` is the car's `kLineRight`.
- Reused unchanged: `HBridgeMotor` (two), `rampToward`, `RateLoop` at 50 Hz, `StatusLamp` on D13, `TelemetryLine`.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| One side turns backward | Mirrored mount. Swap that side's IN pins in the sketch. |
| Up drives backward and down forward | Both sides are wired the other way. Swap the IN pins of both `HBridgeMotor` lines. |
| Up and down are right, but left and right turn the wrong way | The channels drive the other sides. Swap the pins of the `g_left` and `g_right` lines as a whole. |

Next: [Step 2 - Drive](step2_drive.md).
