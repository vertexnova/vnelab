# 09 - Ultrasonic Range

An Arduino Uno pings an HC-SR04 16 times a second, times each echo, runs a median filter over the last 5 readings, and lights a red LED when something is near and a green one when the way is clear, with a band between them so the LEDs never flicker at an edge.

## What This Sample Shows

1. **Time of flight**: the sensor reports time, not distance. Echo stays high for the round trip, so distance = time x speed of sound / 2. At 20 C, 1 cm is about 58 us of echo.
2. **No echo is a reading too**: a soft, tilted or distant target sends nothing back before the 30 ms timeout, and the sketch reads 0. The filter leaves the 0 out instead of averaging it into "touching".
3. **Median, not mean**: one stray echo moves a mean of 5 by a fifth of its error; it sorts to one end of a median and never reaches the output. The price is latency: the median trails a steady move by 2 pings, 125 ms.
4. **A decision needs a band, and unknown means stop**: red below 20 cm, green above 30 cm, and between them the LEDs keep what they showed. With no reading the LED is red.
5. **Physical AI step**: every observation a policy sees has passed through a filter that sets how noisy and how old it is. The red LED is the obstacle stop of `10_smart_car`, and "no reading means stop" carries over to every robot.

## Circuit and Output

![Schematic](images/09_ultrasonic_schematic.svg)
*Figure 1: The circuit and one ping. The Uno raises `Trig` (`D12`) for 10 us, the module sends 8 cycles at 40 kHz, and `Echo` (`D13`) stays high until the reflection returns. `A0` and `A1` light the green and red LEDs through 1k each.*

## Hardware and Wiring

- HC-SR04 module (4 pins: `VCC`, `Trig`, `Echo`, `GND`); four female-to-male jumpers; a red and a green LED with two 1k resistors; a flat, hard target at least 15 x 15 cm; a tape measure; the room's temperature
- Board A, cleared: the 08 estop, buttons and lamp come off. Unplug the 08 divider wire from `A1`. The motor pack stays disconnected; the bridge wires can stay, since the sketch drives every motor pin low.

Before you wire:

| Check | Why |
|---|---|
| The label says HC-SR04, four pins `VCC Trig Echo GND` | A 3-pin module shares trigger and echo on one pin and needs a different sketch. |
| LED current: (5 V - forward voltage) / 1k | About 3 mA for red, 2 to 3 mA for green: well inside a pin's limit. |
| A clear line at the table edge | A table top, cable or wall near the axis returns an early echo. |

Unplug the Uno before you move a wire.

![Wiring diagram](images/09_ultrasonic_wiring.svg)
*Figure 2: Wiring. Board A holds only the two LEDs, each with its 1k to the `-` rail. The HC-SR04 hangs on four wires at the table edge, aimed level at the target. Only the connections matter.*

| # | From | To |
|---|---|---|
| 1 | HC-SR04 `VCC` | Uno `5V` |
| 2 | HC-SR04 `GND` | Uno `GND` (the pin beside `D13`) |
| 3 | HC-SR04 `Trig` | Uno `D12` |
| 4 | HC-SR04 `Echo` | Uno `D13` |
| 5 | Uno `GND` | Board A bottom `-` rail |
| 6 | Uno `A0` | Green LED long leg; short leg through 1k to the `-` rail |
| 7 | Uno `A1` | Red LED long leg; short leg through 1k to the `-` rail |

Check before power, USB unplugged: HC-SR04 `VCC` to `GND` no beep; `A1` not connected to the 08 divider; `Trig` on `D12` and `Echo` on `D13` (read the printing again). Then plug in USB: one LED is lit, and the Uno's `L` LED flickers faintly with each echo on `D13`.

## Building, Uploading, Running

From the repo root. During a log, hold the target still at a few taped marks for 2 s each.

```bash
arduino-cli compile --fqbn arduino:avr:uno --warnings all --library samples/01_arduino/libraries/vnelab samples/01_arduino/09_ultrasonic
arduino-cli board list
arduino-cli upload -p <port> --fqbn arduino:avr:uno samples/01_arduino/09_ultrasonic
uv run --extra hardware vnelab-log <port> --seconds 60 --out samples/01_arduino/09_ultrasonic/data/run.csv
uv run --extra plot vnelab-plot samples/01_arduino/09_ultrasonic/data/run.csv --channels us,md,mm,rd --save run.png
```

## Expected Output

Compile: `Sketch uses 4070 bytes (12%)`, `Global variables use 243 bytes (11%)`, no warnings. Red is lit below 20 cm and with no echo, green beyond 30 cm, and between them the LED does not change. A target at 50 cm reads close to:

```
t_ms:12340,us:2917,md:2915,mm:499,rd:0,gn:1
```

`us` jumps by a few microseconds from line to line, and now and then by much more; `md` barely moves; `mm` is `md * 343 / 2000` with the fraction dropped. No run is committed for this sample yet: record one with tape-measured holds, then commit `data/run.csv` and the plot.

## Try It

1. **Tape.** Hold the target at 10, 25, 40 and 60 cm. Predict `mm` at each, then read it. Is the error a constant offset (the module) or a constant percentage (the speed of sound)?
2. **Temperature.** Sound runs about 0.6 m/s faster per degree C. Predict the percentage error of the board's fixed 343 m/s in your room.
3. **The band.** Move the target slowly from 15 to 35 cm and back. Predict where red turns green, and where it turns back.

## Key Concepts

### Arduino

- **`pulseIn()`**: waits for the echo and times it in microseconds, up to the timeout; 0 means nothing came back. It blocks for up to the timeout, harmless here. Once a motor shares the loop, the timeout has to fit inside one control tick, so a missing echo never makes a tick late.
- **Integer arithmetic**: `mm = us * 343 / 2000` in a `long`, no floats: exact, small and fast on an 8-bit chip.
- **16 Hz**: the HC-SR04 needs about 60 ms between pings, or a late echo of the last one reads as a close target.

### Circuit 101

- **Speed of sound**: about 343 m/s in dry air at 20 C, plus about 0.6 m/s per degree C.
- **The beam**: a cone of about 15 degrees each side, a blind zone of about 2 cm, and a tilted flat surface reflects the sound away like a mirror.
- **5 V logic**: `Echo` is a 5 V output, so it can go straight into a Uno pin.

## Code Structure

- [`09_ultrasonic.ino`](09_ultrasonic.ino): the sketch. The LED band stays here.
- From [`vnelab`](../libraries/vnelab/README.md): [`RangeSensor`](../libraries/vnelab/src/arduino/range_sensor.h) (the ping, through [`MedianWindow`](../libraries/vnelab/src/core/median_window.h)), [`echoUsToMm`](../libraries/vnelab/src/core/time_of_flight.h), `RateLoop`. Tested in [`range_sensor_test.cpp`](../../../tests/cpp/arduino/range_sensor_test.cpp), [`median_window_test.cpp`](../../../tests/cpp/core/median_window_test.cpp) and [`time_of_flight_test.cpp`](../../../tests/cpp/core/time_of_flight_test.cpp).
- [`images/`](images/): the schematic and the wiring diagram.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| `us` always 0 and red stays lit | `Trig` and `Echo` swapped, `VCC` not connected, or nothing hard in the beam. |
| Neither LED lights, but `rd` or `gn` is 1 | The LED is in backwards, or its resistor misses the `-` rail. |
| Readings jump to a short distance now and then | Something else is in the cone: the table top, a cable, your arm. Move to the table edge and aim level. |

## Where This Goes

[`10_smart_car`](../10_smart_car/README.md) uses the same band as its obstacle stop ([step 3](../10_smart_car/step3_obstacle_stop.md)): inside the band the car stops driving forward, but it can still turn and back away. There the echo timeout drops to about 12 ms (about 2 m of range), so one ping fits inside a 20 ms control tick.

Next: [`10_smart_car`](../10_smart_car/README.md).
