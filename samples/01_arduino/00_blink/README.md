# 00 - Blink

The first vnelab sample. An Arduino Uno blinks its onboard LED and a breadboard LED together once a second. It proves the toolchain (compile, upload) and the first output circuit that every later sample reuses.

## What This Sample Shows

1. **Build and flash**: compile a sketch and upload it to an Uno with `arduino-cli`.
2. **Digital output**: `pinMode` and `digitalWrite` drive a pin to 0 V or 5 V.
3. **An LED circuit**: pin `A2` to an LED to a resistor to `GND`. The resistor sets the current.
4. **Ohm's law on the bench**: predict a voltage or current, measure it with a multimeter, explain the gap.
5. **A bench check in Python**: `main.py` takes the supply voltage you measured and the resistor you used, and applies Ohm's law to them. It checks your numbers against the rules (current between 0.5 and 20 mA), not the circuit itself. The Uno blinking is the hardware proof.

## Circuit and Output

![Schematic](images/00_blink_schematic.svg)
*Figure 1: The circuit. With A2 HIGH, I = (5 V - 2 V) / 1k ohm = 3 mA through the LED.*

![The circuit running](images/00_blink_led.jpeg)
*Figure 2: The output. The breadboard LED lit, driven by pin A2. A still photo catches one half of the blink; the LED is dark for the other 500 ms.*

## Hardware

- Arduino Uno and a USB data cable
- Breadboard and three jumper wires
- One LED
- Resistors: 1k ohm for the circuit, plus a 10k ohm (and a 220k ohm if you have one) for the Try it step
- Multimeter (jacks, dial, and habits: [`hardware/multimeter.md`](../../../hardware/multimeter.md))

Resistor colour bands, with the gold band on the right: red-red-brown is 220 ohm, brown-black-red is 1k ohm, brown-black-orange is 10k ohm, red-red-yellow is 220k ohm. Confirm with the meter. Under about 150 ohm lets more than 20 mA through on 5 V, and [`circuit.py`](../../../src/vertexnova/lab/circuit.py) reports `overcurrent`.

### Wiring

Unplug the USB cable before you move a wire. On the Uno, `5V` and `GND` are on the POWER header, and `A2` is the third pin of the ANALOG IN header (A0, A1, A2).

![Wiring diagram](images/00_blink_wiring.svg)
*Figure 3: Wiring. Five holes in a column are joined inside the breadboard, so the A2 jumper, the LED long leg, the LED short leg and the resistor connect through their columns. The red rail is only a 5 V reference for your meter; the LED is driven from A2.*

| # | From | To |
|---|---|---|
| 1 | Uno `GND` | Breadboard blue rail (-) |
| 2 | Uno `5V` | Breadboard red rail (+) |
| 3 | Uno `A2` | A column (call it column X) |
| 4 | LED long leg (anode, +) | Column X |
| 5 | LED short leg (cathode, -) | The next column (column Y) |
| 6 | 1k resistor, one leg | Column Y |
| 7 | 1k resistor, other leg | Blue rail (-) |

- The LED works one way round. The long leg goes in the `A2` column. The flat edge on the LED rim is the short (-) side.
- No wire or leg may link the red rail to the blue rail. With the meter on continuity across the rails, it must not beep.
- After plugging in USB, the breadboard LED stays off until the sketch runs.

## Building

Install once (Mac; other systems in [setup.md](../setup.md)):

```bash
brew install arduino-cli
arduino-cli core install arduino:avr
```

From the repo root:

```bash
arduino-cli compile --fqbn arduino:avr:uno --warnings all samples/01_arduino/00_blink
```

Expected: no warnings, and a size line such as `Sketch uses 972 bytes (3%) of program storage space`.

## Uploading

Find the port, then upload:

```bash
arduino-cli board list
arduino-cli upload -p <port> --fqbn arduino:avr:uno samples/01_arduino/00_blink
```

`<port>` is the Port column for the Uno: `/dev/cu.usbmodem...` on a Mac, `/dev/ttyACM0` on the Spark. It changes with the USB socket, so look it up before each upload.

## Running

The Uno runs the sketch as soon as the upload finishes, and again at every power-up. To run the Python bench check on your numbers (your measured rail voltage is in `configs/bench.yaml`; pass the resistor you used in ohms):

```bash
uv sync
uv run python samples/01_arduino/00_blink/main.py --resistor 1000
```

The exit code is 0 when your circuit is safe and visible, and 1 otherwise.

## Expected Output

On the Uno: the onboard `L` LED and the breadboard LED (Figure 2) turn on together for 500 ms, then off together for 500 ms, forever.

From `main.py`:

```
ok   kind: sim
ok   joint_limits: 0 joints
ok   servo_ids: 0 ids
ok   port: sim port is sim
ok   supply: measured 4.9 V
ok   calibration: calibration dir not set
ok   arm_ids: not so101 hardware
your circuit: 4.9 V, 1000 ohm -> 2.90 mA, lit=True fault=None
demo, no resistor: fault=resistor
demo, short: fault=short
```

The `supply` line shows the value of `supply_measured_v` in [`configs/bench.yaml`](../../../configs/bench.yaml). A value under 85 percent of the nominal 5 V prints `FAIL`. The `your circuit` line uses that voltage and the `--resistor` value. The two `demo` lines are fixed cases that show the other faults. Try `--resistor 10000` (`dim`, 0.29 mA) and `--resistor 100` (`overcurrent`, 29 mA).

## Try It (quick checklist)

Write each prediction down before you measure it, then compare.

1. **Rails.** Meter on DC volts across red and blue: about 5 V. Put your reading into `supply_measured_v` in `configs/bench.yaml` and run `main.py` again.
2. **Resistor.** Meter on ohms, resistor out of the circuit: within 5 percent of the printed value.
3. **Voltages.** Make the lamp stay on (comment out the `LOW` line, upload). Measure across the LED (about 2 V for red) and across the resistor. The two add up to the rail.
4. **Current, computed.** I = V across the resistor / R: about 3 mA with 1k.
5. **Current, measured.** Red probe to the mA jack, meter on mA, in series between `A2` and the LED. Compare with step 4. Move the probe back to the V jack afterwards: a meter left on mA shorts the next thing you touch.
6. **Other resistors.** Swap in 10k (predict 0.3 mA, dim) and 220k (predict 14 microamps, a faint glow at best in a dark room). Run `main.py --resistor 10000` and `--resistor 220000` and compare its current with your meter.
7. **No resistor.** Pull the resistor out and the breadboard LED goes dark. Put it back. Do not power the LED without a resistor.
8. **Fast blink.** Change both delays to 5 ms. Predict what your eye sees, then look. Task 04 turns this into PWM.

## Key Concepts

- **`setup()` and `loop()`**: `setup()` runs once at power-on or reset. `loop()` runs forever. There is no operating system, so this loop is the whole program.
- **`pinMode(pin, OUTPUT)`**: pins start as inputs. OUTPUT lets a pin drive 0 V (`LOW`) or 5 V (`HIGH`).
- **Current limiting**: a red LED drops about 2 V, so the resistor takes the other 3 V. An Uno pin is good for about 20 mA, and 40 mA is the absolute limit.
- **`LED_BUILTIN`**: the `L` LED next to the USB socket is wired inside the board to pin 13. The sketch blinks it too, so you can tell your sketch from a factory one.
- **`delay()`**: it stops the whole chip while it waits. Fine here. On a robot it would mean an emergency stop is ignored for 500 ms, so task 05 replaces it with a fixed-rate loop.
- **Named pins**: `kLampPin = A2` says what the pin is for. `A2` is the status lamp in every later sketch. The full pin map is in the [track README](../README.md).

## Code Structure

- [`00_blink.ino`](00_blink.ino): the sketch. The folder and the file name must match for the Arduino tools.
- [`main.py`](main.py): runs [`diagnose`](../../../src/vertexnova/lab/diagnostics.py) on `configs/bench.yaml`, then [`led_circuit`](../../../src/vertexnova/lab/circuit.py) on your measured voltage and resistor, plus two fixed demo cases. The rules are tested in [`tests/test_circuit.py`](../../../tests/test_circuit.py), and CI runs `main.py` through [`tests/test_lab.py`](../../../tests/test_lab.py).
- [`images/`](images/): the photo, the schematic, and the wiring diagram.

Format the sketch with `python3 scripts/formatter.py --file samples/01_arduino/00_blink/00_blink.ino` (clang-format 17, the VertexNova style). CI compiles and format-checks every sketch under `samples/`.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| `board list` shows no Uno | Charge-only USB cable, a loose plug, or a short on the breadboard. Check the green ON LED, re-seat the cable, try another port. |
| Upload fails with "port busy" | Another program holds the port, such as a serial monitor. Close it. |
| Upload fails with "no such file" | The port changed. Run `board list` again. |
| Onboard LED blinks, breadboard LED stays dark | LED the wrong way round, jumper not in `A2`, or the LED and resistor are not in the same row. |
| Breadboard LED always on, dimly | Resistor too large (such as 220k), or the jumper is on `5V` instead of `A2`. |
| Both LEDs blink but not with your timing | The factory sketch is still running. Upload again and read the upload output. |
| Compile error | Read the first error line. It names the file and the line. |

## Where This Goes

This circuit is the first piece of three layers in [docs/architecture.md](../../../docs/architecture.md):

- **Electrical.** The `A2` LED stays on the bench through the whole Arduino track as the status lamp: 1 Hz means the loop is alive, a 5 Hz blink means STOP, and a lamp stuck on or off means the loop hung.
- **Firmware.** Named pins, safe outputs in `setup`, work in `loop`: every later sketch has this shape. Task 05 turns this blink into the heartbeat of a fixed-rate loop.
- **Lab services.** The voltage you measured lives in a hardware file that diagnostics checks before a run. Every robot after this works the same way.

Next: [`01_button`](../01_button/README.md).
