# 00 - Blink

The first vnelab sample. An Arduino Uno blinks its onboard LED and a breadboard LED together once a second. It proves the toolchain (compile, upload) and the first output circuit that every later sample reuses.

## What This Sample Shows

1. **Build and flash**: compile a sketch and upload it to an Uno with `arduino-cli`.
2. **Digital output**: `pinMode` and `digitalWrite` drive a pin to 0 V or 5 V.
3. **An LED circuit**: pin `A2` to an LED to a resistor to `GND`. The resistor sets the current.
4. **Ohm's law on the bench**: predict a voltage or current, measure it with a multimeter, explain the gap.
5. **Physical AI step**: the `A2` lamp becomes the robot's status lamp, the first output that tells you the controller is alive.

## Circuit and Output

![Schematic](images/00_blink_schematic.svg)
*Figure 1: The circuit. With A2 HIGH, I = (5 V - 2 V) / 1k ohm = 3 mA through the LED.*

![The circuit running](images/00_blink_led.jpeg)
*Figure 2: The output. The breadboard LED lit, driven by pin A2. A still photo catches one half of the blink; the LED is dark for the other 500 ms.*

## Hardware and Wiring

- Arduino Uno and a USB data cable; breadboard and three jumper wires; one LED
- Resistors: 1k ohm for the circuit, plus 10k ohm (and 220k ohm if you have one) for Try It
- Multimeter ([`hardware/multimeter.md`](../../../hardware/multimeter.md))

Colour bands, gold band on the right: brown-black-red is 1k, brown-black-orange is 10k, red-red-yellow is 220k. Confirm with the meter. Unplug the USB cable before you move a wire. `A2` is the third pin of the ANALOG IN header.

![Wiring diagram](images/00_blink_wiring.svg)
*Figure 3: Wiring. Five holes in a column are joined inside the breadboard. The red rail is only a 5 V reference for your meter; the LED is driven from A2.*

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

## Building, Uploading, Running

Install the tools once ([setup.md](../setup.md)), then from the repo root:

```bash
arduino-cli compile --fqbn arduino:avr:uno --warnings all samples/01_arduino/00_blink
arduino-cli board list                                  # the Uno's port, e.g. /dev/cu.usbmodem11401
arduino-cli upload -p <port> --fqbn arduino:avr:uno samples/01_arduino/00_blink
uv run vnelab-diagnose configs/bench.yaml               # after you put your measured rail in the file
```

The port changes with the USB socket: look it up before each upload. The board runs the sketch as soon as the upload ends, and at every power-up.

## Expected Output

- Compile: no warnings, and `Sketch uses 972 bytes (3%) of program storage space`.
- On the Uno: the onboard `L` LED and the breadboard LED turn on together for 500 ms, then off together for 500 ms, forever.
- `vnelab-diagnose` prints `ok   supply: measured 4.9 V` for the committed [`configs/bench.yaml`](../../../configs/bench.yaml). Under 85 percent of the nominal 5 V it prints `FAIL`.

## Try It

1. **Rails.** Predict about 5 V across red and blue. Measure it, put the reading into `supply_measured_v` in `configs/bench.yaml`, and run `vnelab-diagnose` again.
2. **Current.** Make the lamp stay on (comment out the `LOW` line, upload). Measure the volts across the LED and across the resistor: they add up to the rail. Compute I = V / R, then measure it with the meter in series on mA. Move the probe back to the V jack afterwards.
3. **Other resistors.** Swap in 10k (predict 0.3 mA, dim) and 220k (predict 14 microamps, a faint glow at best). Never power the LED with no resistor.

## Key Concepts

### Arduino

- **`setup()` and `loop()`**: `setup()` runs once at power-on or reset; `loop()` runs forever. There is no operating system: this loop is the whole program.
- **`pinMode(pin, OUTPUT)`**: pins start as inputs. OUTPUT lets a pin drive 0 V (`LOW`) or 5 V (`HIGH`).
- **`LED_BUILTIN`**: the `L` LED by the USB socket is pin 13. The sketch blinks it too, so you can tell your sketch from a factory one.
- **`delay()`**: it stops the whole chip while it waits. Fine here; on a robot it would ignore an estop for 500 ms, so task 05 replaces it.

### Circuit 101

- **Ohm's law**: V = I x R. Through 1k, 3 V of drop is 3 mA.
- **A series circuit**: the same current flows through every part, and the voltages across the parts add up to the supply.
- **LED forward drop**: a red LED drops about 2 V whatever the current, so the resistor takes the rest and sets the current.
- **Pin limits**: an Uno pin is good for about 20 mA; 40 mA is the absolute limit. Under about 150 ohm, a red LED on 5 V passes more than 20 mA.

## Code Structure

- [`00_blink.ino`](00_blink.ino): the sketch, the only one with no vnelab library, so everything it does is on the page. The folder and the file name must match.
- [`images/`](images/): the photo, the schematic, and the wiring diagram.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| `board list` shows no Uno | Charge-only USB cable, a loose plug, or a short on the breadboard. Check the green ON LED. |
| Upload fails with "port busy" or "no such file" | A serial monitor holds the port, or the port changed. Close it, run `board list` again. |
| Onboard LED blinks, breadboard LED dark | LED the wrong way round, the jumper not in `A2`, or the LED and resistor not in the same column. |

## Where This Goes

Every later sketch has this shape: named pins, safe outputs in `setup()`, work in `loop()`. Task 05 turns this blink into the heartbeat of a fixed-rate loop.

Next: [`01_button`](../01_button/README.md).
