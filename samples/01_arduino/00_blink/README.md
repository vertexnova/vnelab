# 00 Blink and the toolchain

One task. An Arduino Uno blinks an LED on a breadboard once a second. You build the circuit, build and flash the sketch, then measure the circuit with a multimeter until the numbers match Ohm's law. No motor is wired.

![The circuit running: the breadboard LED lit, driven by Uno pin A2](images/00_blink_led.jpeg)

- Concept: compile and upload, the breadboard, Ohm's law, LED forward voltage, current.
- Physical AI: every robot starts as code you can build, flash, and trust. The meter habit (predict, then measure, then explain the gap) is the same discipline you will use to evaluate a policy.
- Back to Engineering: Electronics Fundamentals, Circuits, Blink an LED (https://www.backtoengineering.com/).

## Quick start

From the repo root, with the Uno plugged in and the circuit wired (see [Wire](#wire)):

```bash
brew install arduino-cli                      # once (Mac). Spark and other systems: ../setup.md
arduino-cli core install arduino:avr          # once
arduino-cli board list                        # find the port, for example /dev/cu.usbmodem11401

arduino-cli compile --fqbn arduino:avr:uno --warnings all samples/01_arduino/00_blink
arduino-cli upload -p <port> --fqbn arduino:avr:uno samples/01_arduino/00_blink
```

Both LEDs should now blink together once a second. Then check the circuit rules in Python:

```bash
uv sync
uv run python samples/01_arduino/00_blink/main.py
```

`<port>` is the Port column from `board list`: `/dev/cu.usbmodem...` on a Mac, `/dev/ttyACM0` on the Spark. It changes if you use another USB socket, so look it up before each upload.

## What is in this folder

| File | What it is |
|---|---|
| [`00_blink.ino`](00_blink.ino) | The sketch that runs on the Uno |
| [`main.py`](main.py) | Python check of the same circuit rules, no hardware needed |
| [`notes.md`](notes.md) | Your predictions and measurements |
| [`images/`](images/) | The photo above and the schematic below |

## How it works

### The circuit

![Schematic: Uno A2 to the LED, to a 1k resistor, to GND](images/00_blink_schematic.svg)

When the sketch sets pin `A2` to `HIGH`, the pin outputs 5 V. Current flows from `A2` through the LED, then through the resistor, to `GND`, and the LED lights. When the sketch sets `A2` to `LOW`, the pin is at 0 V, no current flows, and the LED goes dark.

- **The resistor limits the current.** A lit red LED drops about 2 V. The resistor takes the remaining 5 - 2 = 3 V, so I = 3 V / 1000 ohm = 3 mA. Without it, the only limit is the pin itself, which can fail.
- **The LED only works one way round.** Long leg (anode, +) toward `A2`, short leg (cathode, -) toward the resistor.
- **An Uno pin** is good for about 20 mA. 40 mA is the absolute limit.
- **The onboard LED** (the `L` next to the USB socket) is wired inside the board to pin 13, `LED_BUILTIN`, with its own resistor. The sketch blinks it too, so you can tell your sketch from a factory one.

### The sketch

[`00_blink.ino`](00_blink.ino) has two functions:

- `setup()` runs once at power-on or reset. `pinMode(pin, OUTPUT)` makes a pin drive 0 V or 5 V. Pins start as inputs.
- `loop()` runs forever. There is no operating system, so this loop is the whole program: both pins `HIGH`, wait 500 ms, both `LOW`, wait 500 ms. That is a 1 Hz blink.

`delay()` stops the whole chip while it waits. That is fine here. On a robot it would mean an emergency stop is ignored for 500 ms, so task 05 replaces it with a fixed-rate loop.

The pin is named once, `kLampPin = A2`, so the code says what the pin is for. `A2` is the status lamp in every later sketch, so this LED stays. The full pin map is in the [track README](../README.md).

## Parts

- Arduino Uno and a USB data cable
- Breadboard and jumpers
- One LED
- Resistors: at least two values from 220 ohm to 10k ohm, for example 1k and 10k. Kit resistors are fine.
- Multimeter

Read each resistor's colour bands first, with the gold band on the right. On 4-band resistors, red-red-brown is 220 ohm, orange-orange-brown is 330 ohm, brown-black-red is 1k ohm, brown-black-orange is 10k ohm, and red-red-yellow is 220k ohm. Confirm with the meter. Under 150 ohm is too small for this LED on 5 V; [`src/vertexnova/lab/circuit.py`](../../../src/vertexnova/lab/circuit.py) calls that a fault.

Leave the motors, the H-bridge, and the LCD in the box. While the box is open, list what the smart car kit contains in [`hardware/bom.md`](../../../hardware/bom.md). Later tasks check that list before they ask you to buy anything.

## Wire

Unplug the USB cable before you move a wire. On the Uno, `5V` and `GND` are on the POWER header, and `A2` is the third pin of the ANALOG IN header (A0, A1, A2).

1. Jumper from Uno `5V` to the breadboard red rail.
2. Jumper from Uno `GND` to the blue rail.
3. LED long leg (anode) in one row, short leg (cathode) in the next row. Two different rows.
4. The smallest resistor you have (220 ohm or more; 1k is a good choice): one leg in the short-leg row, the other in the blue rail.
5. Jumper from Uno `A2` to the long-leg row.

```
 Uno 5V  ---------------> red (+) rail        (used when you measure)
 Uno GND ---------------> blue (-) rail <------------------+
 Uno A2  ---------------> row 10: LED long leg (+)         |
                          row 11: LED short leg (-)        |
                          row 11: resistor ----------------+
```

Before you plug in USB: no wire or leg may link the red rail to the blue rail. With the meter on continuity across the two rails, it must not beep. After plugging in, the breadboard LED stays off until the sketch runs, because nothing drives `A2` yet.

## Format

```bash
uvx --from clang-format==17.0.6 clang-format -i samples/01_arduino/00_blink/00_blink.ino
```

CI compiles and format-checks every sketch under `samples/`, so a sketch that does not build or is not formatted fails the check.

## Measure

Write each prediction in `notes.md` before you measure it.

1. **Rails.** Meter on DC volts across red and blue: about 5 V. With the USB cable unplugged, meter on continuity across red and blue: no beep. A beep is a short.
2. **Resistor.** Meter on ohms, resistor out of the circuit: within 5 percent of the printed value.
3. **Voltages.** Change the sketch so the lamp stays on. Measure across the LED (forward voltage, about 2 V for red) and across the resistor. The two add up to the rail.
4. **Current, computed.** I = V across the resistor / R. Predict it first: (5 - 2) / R, so about 14 mA with 220 ohm, 3 mA with 1k, 0.3 mA with 10k.
5. **Current, measured.** Move the red probe to the mA jack, set the meter to mA, and put it in series between `A2` and the LED. Compare with step 4. Move the probe back to the V jack when you finish. A meter left on mA shorts the next thing you touch.
6. **Into the bench file.** Put the measured rail voltage into `supply_measured_v` in [`configs/bench.yaml`](../../../configs/bench.yaml), then run `main.py`. Diagnostics now checks your number, not a guess.

## Try

- Swap in each of your other resistor values. Predict the current and the brightness, then measure. With 220k, expect about 14 microamps and, at best, a faint glow in a dark room.
- Pull the resistor out. The breadboard LED goes dark and the onboard LED keeps blinking. Put it back.
- Change the delays to 5 ms on and 5 ms off. Predict what your eye sees, then look. Task 04 turns that effect into PWM.

## Check in code

`main.py` checks the same rules in Python: a bare LED is a resistor fault, a link from 5 V to ground is a short, and `configs/bench.yaml` passes diagnostics. A measured rail under 85 percent of 5 V fails the supply check, the same brownout gate the SO-101 gets later.

```bash
uv run python samples/01_arduino/00_blink/main.py
```

It prints one `ok` line per check, then `led lit=True fault=None`, `no resistor fault=resistor`, and `short fault=short`. Any `FAIL` line names what to fix.

## If it does not work

| Symptom | Likely cause |
|---|---|
| `board list` shows no Uno | Charge-only USB cable, a loose plug, or a short on the breadboard. Check the green ON LED, re-seat the cable, try another port. |
| Upload fails with "port busy" | Another program holds the port, such as a serial monitor. Close it. |
| Upload fails with "no such file" | The port changed. Run `board list` again. |
| Onboard LED blinks, breadboard LED stays dark | LED the wrong way round, jumper not in `A2`, or the LED and resistor are not in the same row. |
| Breadboard LED always on, dimly | Resistor too large (such as 220k), or the jumper is on `5V` instead of `A2`. |
| Both LEDs blink but not with your timing | The factory sketch is still running. Upload again and look at the upload output. |
| Compile error | Read the first error line. It names the file and line number. |

## Where this goes

This circuit is the first piece of three layers in [docs/architecture.md](../../../docs/architecture.md):

- **Electrical.** The `A2` LED stays on the bench through task 13 as the status lamp: 1 Hz means the loop is alive, a 5 Hz blink means STOP, and a lamp stuck on or off means the loop hung. The resistor is the first safety part.
- **Firmware.** Pins as named constants, safe outputs in `setup`, work in `loop`: every later sketch has this shape. Task 05 replaces `delay` with a fixed-rate loop, and this blink becomes the heartbeat.
- **Lab services.** The voltage you measured is now in a hardware file that diagnostics checks before a run. Every robot after this works the same way.

## Done when

- Both LEDs blink together once a second (500 ms on, 500 ms off), from a sketch built and flashed with `arduino-cli`.
- `notes.md` has predicted and measured values for the rail voltage, the resistor, the LED forward voltage, and the current with at least two resistors.
- `configs/bench.yaml` holds your measured rail voltage, and `main.py` prints `led lit=True` with no `FAIL` line.
- `hardware/bom.md` lists the kit contents.
- You can rebuild the circuit from a blank breadboard in ten minutes.

Stop here. Task 01 adds a button.
