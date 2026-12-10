# 09 - Ultrasonic Range

An Arduino Uno pings an HC-SR04 16 times a second, times each echo, runs a median filter over the last 5 readings, and lights a red LED when something is near and a green one when the way is clear. `main.py` replays the recording, repeats the board's filter and LED rule exactly, and compares the readings with a tape measure.

## What This Sample Shows

1. **Time of flight**: the sensor reports time, not distance. Echo stays high for the round trip, so the distance is half the time multiplied by the speed of sound. At 20 C, 1 cm of distance is about 58 us of echo.
2. **The model is part of the sensor**: the speed of sound grows by about 0.6 m/s per degree C. The board assumes 343 m/s. `main.py` fits the speed from your tape marks and compares it with the room's temperature.
3. **No echo is a reading too**: a soft, tilted or distant target sends nothing back before the 30 ms timeout, and the sketch reads 0. A filter that averaged that 0 would report a target touching the sensor. This filter leaves it out.
4. **Median, not mean**: one stray echo moves a mean of 5 by a fifth of its error. It sorts to one end of a median and never reaches the output.
5. **Noise costs latency**: on a steady move the median of 5 trails the newest reading by 2 pings, 125 ms at 16 Hz. A longer window is quieter and later.
6. **A decision needs a band**: red below 20 cm, green above 30 cm, and between them the LEDs stay as they were. With one threshold, a target sitting on it would flip the LEDs on every ping. At 25 cm the LED shows where the target came from.
7. **Unknown means stop**: with no reading the LED is red. The sensor cannot tell open space from a cushion or a loose wire, so the safe answer is the cautious one.
8. **The sensor has a shape**: the beam is a cone of about 15 degrees each side, there is a blind zone of about 2 cm, and a tilted flat surface reflects the sound away like a mirror.
9. **A model in Python**: [`filters.py`](../../../src/vertexnova/lab/filters.py) and [`ultrasonic.py`](../../../src/vertexnova/lab/ultrasonic.py) repeat the board's median, its millimetre arithmetic and its LED band. `main.py` requires a match on every line.
10. **Link to physical AI**: every observation a policy sees has passed through a filter like this one, which sets how noisy it is and how old. A policy trained without that delay meets it for the first time on the robot. The red LED is the obstacle stop of `02_smart_car`, and the rule that a missing reading means stop carries over to every robot.

## Circuit and Output

![Schematic](images/09_ultrasonic_schematic.svg)
*Figure 1: The circuit and one ping. The Uno raises `Trig` (`D12`) for 10 us, the module sends 8 cycles at 40 kHz, and `Echo` (`D13`) stays high until the reflection returns. `A0` and `A1` light the green and red LEDs through 1k each.*

## Hardware

- Arduino Uno and a USB data cable
- HC-SR04 ultrasonic module (4 pins: `VCC`, `Trig`, `Echo`, `GND`)
- Four female-to-male jumper wires
- A red LED, a green LED and two 1k resistors
- Board A, cleared: the estop, reset and start buttons and the `A2` lamp from 08 come off. Only the two LEDs go on it
- A flat, hard target at least 15 x 15 cm (a hardback book or a box)
- A tape measure, and the room's temperature (a thermostat or a weather app)

The pin map gives `A0` to the pot and `A1` to the analog probe. Neither is wired in 09, so they drive the LEDs here. Unplug the 08 divider wire from `A1` first. Take both LEDs off before 12, which puts the pot back on `A0`.

The 08 motor pack stays disconnected. The bridge wires can stay: the sketch drives every motor pin low.

### Before you wire

| Check | Why |
|---|---|
| The label says HC-SR04, with four pins `VCC Trig Echo GND` | A 3-pin module shares trigger and echo on one pin and needs a different sketch. An HC-SR04P also runs at 5 V. |
| LED current: (5 V - the LED's forward voltage) / 1k | About 3 mA for red (2 V) and 2 to 3 mA for green: bright enough, well inside a pin's limit. |
| The room's temperature | The speed of sound depends on it. `main.py` takes it as `--temp-c`. |
| A clear line at the table edge | Nothing within the cone: a table top, a cable or a wall close to the axis returns an early echo. |

### Wiring

Unplug the Uno before you move a wire.

![Wiring diagram](images/09_ultrasonic_wiring.svg)
*Figure 2: Wiring. Board A holds only the green and red LEDs, each with its 1k to the `-` rail, and the Uno's `GND` on that rail. The HC-SR04 hangs on four wires so it can sit at the table edge, aimed level at the target. Top right: the same module from above, with its beam and the tape. Your column numbers can differ: only the connections matter.*

#### The sensor

| # | From | To |
|---|---|---|
| 1 | HC-SR04 `VCC` | Uno `5V` |
| 2 | HC-SR04 `GND` | Uno `GND` (the pin beside `D13`) |
| 3 | HC-SR04 `Trig` | Uno `D12` |
| 4 | HC-SR04 `Echo` | Uno `D13` |

No female-to-male wires: push the module's pins into a spare breadboard row and jumper from the next holes of each column.

#### Board A: the LEDs

| Part | Holes | Wires from there |
|---|---|---|
| Uno `GND` | bottom `-` rail | |
| Green LED long leg, short leg | `f4`, `f5` | `j4` to `A0` |
| 1k resistor | `j5` to the bottom `-` rail | |
| Red LED long leg, short leg | `f8`, `f9` | `j8` to `A1` |
| 1k resistor | `j9` to the bottom `-` rail | |

The estop and reset buttons come back when a sample drives a motor again. Their wiring is in [06](../06_estop_lcd/README.md) and [08](../08_dc_motor_hbridge/README.md).

### Check before power

With the meter, USB unplugged:

| Check | Expect |
|---|---|
| HC-SR04 `VCC` to `GND`, continuity | no beep |
| `A1` to the 08 divider on board B | not connected |
| `Trig` and `Echo` | read the printing again: `Trig` on `D12`, `Echo` on `D13` |

Then plug in USB: one of the two LEDs is lit, and the Uno's `L` LED flickers faintly as `Echo` pulses on `D13`. Move a hand toward the sensor: green turns red below 20 cm, and red turns green only beyond 30 cm.

## Building

```bash
arduino-cli compile --fqbn arduino:avr:uno --warnings all --library firmware/libraries/VneLab samples/01_arduino/09_ultrasonic
```

## Uploading

```bash
arduino-cli board list
arduino-cli upload -p <port> --fqbn arduino:avr:uno samples/01_arduino/09_ultrasonic
```

`<port>` is the Port column for the Uno (`/dev/cu.usbmodem...` on a Mac, `/dev/ttyACM0` on the Spark). It changes with the USB socket, so look it up before each upload. Install and port notes are in [setup.md](../setup.md).

## Running

The Uno starts pinging as soon as the upload finishes. Close the serial monitor first: it shares the port. Lay the tape from the front of the module's cans along the beam. Start the logger before you touch the target:

```bash
uv sync --extra hardware
uv run vnelab-log <port> --seconds 60 --out samples/01_arduino/09_ultrasonic/data/run.csv
```

Opening the port resets the Uno. Wait for `logging at 115200 baud for 60 s`, then, within the 60 s:

1. Stand the target at 10 cm, let go, and leave it for 3 s. Red is lit.
2. Move it to 25, 40, 60 and 80 cm, 3 s at each. Make each move in under 2 s and do not pause on the way. Red stays lit at 25 cm, and green comes on past 30 cm.
3. Move it back to 25 cm for 3 s. Green stays lit: the same distance as step 2, the other LED.
4. Wave a hand through the beam for a few seconds without stopping, then aim the module at open space or a cushion until the logger stops. Red comes on.

`main.py` finds each stretch of at least 2 s where the reading held within 10 mm and matches them in order to the tape marks. Then replay with no board attached. Pass your room's temperature as `--temp-c`. If you held other distances, pass them in order as `--marks-cm`:

```bash
uv sync
uv run python samples/01_arduino/09_ultrasonic/main.py --temp-c 21
uv run --extra plot python samples/01_arduino/09_ultrasonic/main.py --temp-c 21 --save samples/01_arduino/09_ultrasonic/images/09_ultrasonic_run.png
```

`main.py` exits 0 for a good session. It exits 1 if a channel is missing, a value is out of range, both LEDs or neither are lit, time does not advance, or a line breaks the median rule, the millimetre rule or the LED band. It also exits 1 if the LEDs never turned both ways, the number of holds differs from the number of marks (it lists the holds it found), or a hold has echoes on fewer than 80 percent of its pings. It exits 2 for a missing file or a bad option. Accuracy against the tape is reported, not required: it depends on the room and the target. If you change `kWindow`, pass the same number as `--window`.

## Expected Output

On the Uno: the `L` LED flickers with each echo. Red is lit below 20 cm and with no echo, green beyond 30 cm, and between the two the LED does not change. In the serial monitor at 115200, a target at 50 cm reads close to:

```
t:12340,us:2917,md:2915,mm:499,rd:0,gn:1
```

`us` jumps by a few microseconds from line to line, and now and then by much more. `md` barely moves. `mm` is `md * 343 / 2000` with the fraction dropped.

## Try It (quick checklist)

1. **Predict the echo.** Work out the echo time for 50 cm at your room's temperature, then read `us` with the target there.
2. **The band.** Bring a hand in slowly from 50 cm and note where red comes on. Pull it back slowly and note where green returns. Explain why the two points differ by 10 cm.
3. **One threshold.** Set `kFarMm` equal to `kNearMm`, upload, and hold the book at 20 cm. Count the LED flips per second.
4. **Soft target.** Hold a cushion or a folded towel at 30 cm. Count the zeros in `us`, watch `md` drop to 0 once fewer than 3 of the last 5 pings echo, and watch red come on.
5. **Tilt.** Turn the book 30 degrees at 50 cm. A flat surface reflects the sound away like a mirror, and the echo comes from somewhere else or not at all.
6. **Blind zone.** Bring the target closer than 3 cm. The transducer is still ringing from its own burst and cannot hear the echo.
7. **Window.** Set `kWindow` to 3, then to 9. Re-upload, record and replay with `--window`. Compare the spread at each mark and the lag on each move.
8. **Mean instead of median.** Read the `mean spread` column in `main.py`'s hold table: the same window, averaged. Explain why the spikes show there and not in the median.
9. **Warm air.** Blow warm air from a hair dryer, on low, across the beam at a fixed mark. Predict the change in `us` from the speed rule first.

## Key Concepts

- **Time of flight**: `d = t x c / 2`. The factor of 2 is the round trip.
- **Speed of sound**: `c = 331.3 + 0.606 x T` m/s in dry air, with `T` in degrees C. A 10 degree error in the assumed temperature is about 1.8 percent, or 9 mm at 50 cm.
- **Offset**: a constant extra time the module adds whatever the distance, plus any error in where the tape starts. The fit separates it from the slope.
- **Missing readings**: a timeout is not a distance. The filter keeps only valid readings and reports nothing when too few are left.
- **Median filter**: sort the window and take the middle. It rejects isolated outliers completely. A mean only shrinks them.
- **Latency**: a filter that looks back over N readings delays the signal. For a median of 5 at 16 Hz, that's 2 pings, 125 ms, on a steady move.
- **Hysteresis**: two thresholds (a Schmitt trigger) instead of one, so noise near a threshold cannot flip a decision back and forth. The output depends on the history, not only on the reading.
- **Fail safe**: when the input is missing, choose the output that does the least harm.
- **Blocking read**: `pulseIn()` stops the loop while it waits, here for up to 30 ms. That's harmless with nothing to move, but with motors it isn't: an estop must act at once.

## Code Structure

- [`09_ultrasonic.ino`](09_ultrasonic.ino): the sketch. `ping()` sends the trigger and times the echo. `medianOfValid()` is the filter. The loop runs at 16 Hz from `RateLoop`, applies the LED band, and writes one telemetry line per ping. The range code stays in the sketch until `RangeSensor` joins [`VneLab`](../../../firmware/README.md) in `02_smart_car`.
- [`main.py`](main.py): replays `data/run.csv`, checks the filter, the arithmetic and the LEDs on every line, finds the holds, and reports each mark, the fit and the lag. Run it with `--csv` for another file.
- [`filters.py`](../../../src/vertexnova/lab/filters.py): `median_of_valid` and `mean_of_valid`, the rules for a window with missing readings.
- [`ultrasonic.py`](../../../src/vertexnova/lab/ultrasonic.py): the speed of sound, echo time to millimetres, the board's integer rule, the LED band (`obstacle_near`) and the fit.
- [`serial_log.py`](../../../src/vertexnova/lab/serial_log.py) and [`plot.py`](../../../src/vertexnova/lab/plot.py): the logger and plotter from earlier samples.
- [`images/`](images/): the schematic and the wiring diagram.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| `us` is always 0 and red stays lit | `Trig` and `Echo` are swapped, `VCC` is not connected, or nothing hard is in the beam. |
| `us` is 0 after every missed echo for several pings | Some clone modules hold `Echo` high for up to 200 ms after a miss. Raise the period (lower `kRateHz`) or try another module. |
| Neither LED lights, but `rd` or `gn` is 1 | The LED is in backwards (long leg to the pin), or its resistor misses the `-` rail. |
| Readings jump to a short distance now and then | Something else is in the cone: the table top, a cable, your arm. Move the module to the table edge and aim it level. |
| Every mark reads long by the same few millimetres | The tape does not start at the front of the cans, or it's the module's offset. The fit reports it. |
| Every mark is off by the same percentage | The speed of sound: check `--temp-c`. The board's `mm` assumes 343 m/s. |
| `main.py` finds more holds than marks | You paused during a move, or something still sat in the beam for 2 s. Its list shows where. Record again, or pass the distances you really held as `--marks-cm`. |
| `main.py` finds fewer holds than marks | A mark was held for less than 2 s, or a hand or the target moved during it. |
| No lines in `vnelab-log`, or `pyserial is missing` | Close the serial monitor. Run `uv sync --extra hardware`. |

## Where This Goes

- **Firmware.** `ping()`, the filter and the band graduate into [`VneLab`](../../../firmware/README.md) as `RangeSensor` in `02_smart_car`. There it must not block: the echo is timed with a pin-change interrupt while the motors and the estop keep running.
- **The car.** [`02_smart_car/03_obstacle_scan`](../../02_smart_car/03_obstacle_scan/README.md) turns the red LED into a stop and puts the sensor on the 07 servo, so the car sees a fan of ranges instead of one.
- **Perception.** `04_perception` adds a VL53L0X time-of-flight sensor that uses light instead of sound: a narrower beam and a much shorter round trip.

Next: [`10_imu`](../10_imu/README.md).
