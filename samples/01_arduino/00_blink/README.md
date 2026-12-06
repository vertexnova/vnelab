# 00 Blink and the toolchain

One task. You write a sketch, build it, flash it, and blink a breadboard LED. Then you measure that circuit with the meter until the numbers match Ohm's law. No motor is wired.

- Concept: compile and upload, the breadboard, Ohm's law, LED forward voltage, current.
- Physical AI: every robot starts as code you can build, flash, and trust. The meter habit (predict, then measure, then explain the gap) is the same discipline you will use to evaluate a policy.
- Back to Engineering: Electronics Fundamentals, Circuits, Blink an LED (https://www.backtoengineering.com/).

## Tools

Install `arduino-cli` and the Uno core with [setup.md](../setup.md). On the Mac, `brew install arduino-cli` is enough. On the DGX Spark, follow **CLI on the DGX Spark**.

`arduino-cli board list` shows the port: `/dev/cu.usbmodem...` on the Mac, `/dev/ttyACM0` on the Spark. This README writes `<port>`.

## Parts

- Arduino Uno and a USB data cable
- Breadboard and jumpers
- One LED
- Resistors: at least two values from 220 ohm to 10k ohm, for example 1k and 10k. Kit resistors are fine.
- Multimeter

Read each resistor's colour bands first (on 4-band resistors, red-red-brown is 220 ohm, orange-orange-brown is 330 ohm, brown-black-red is 1k ohm, brown-black-orange is 10k ohm), then confirm with the meter. Under 150 ohm is too small for this LED on 5 V; `src/vertexnova/lab/circuit.py` calls that a fault.

Leave the motors, the H-bridge, and the LCD in the box. While the box is open, list what the smart car kit contains in [`hardware/bom.md`](../../../hardware/bom.md). Later tasks check that list before they ask you to buy anything.

## Wire

Unplug the USB cable before you move a wire.

1. Uno `5V` to the breadboard red rail. Uno `GND` to the blue rail.
2. LED long leg (anode) in its own row. Short leg (cathode) in the next row.
3. The smallest resistor you have (220 ohm or more; 1k is a good choice) from the short-leg row to the blue rail.
4. Jumper from Uno `A2` to the long-leg row.

`A2` is the status lamp in every later sketch, so this LED stays. The full pin map is in the [track README](../README.md).

## Sketch to write

Create `samples/01_arduino/00_blink/00_blink.ino`. The folder name and the file name must match.

- Name the pin once as a constant: `const int kLampPin = A2;`.
- In `setup()`, set `LED_BUILTIN` (pin 13) and `kLampPin` as outputs.
- In `loop()`, turn both on, wait 500 ms, turn both off, wait 500 ms.
- You need `pinMode`, `digitalWrite`, and `delay`. The reference is at https://docs.arduino.cc/language-reference/.

Build, flash, and format from the repo root:

```bash
arduino-cli compile --fqbn arduino:avr:uno samples/01_arduino/00_blink
arduino-cli upload -p <port> --fqbn arduino:avr:uno samples/01_arduino/00_blink
uvx --from clang-format==17.0.6 clang-format -i samples/01_arduino/00_blink/00_blink.ino
```

CI compiles every sketch under `samples/`, so a sketch that does not build fails the check.

## Measure

Write each prediction in `notes.md` before you measure it.

1. **Rails.** Meter on DC volts across red and blue: about 5 V. With the USB cable unplugged, meter on continuity across red and blue: no beep. A beep is a short.
2. **Resistor.** Meter on ohms, resistor out of the circuit: within 5 percent of the printed value.
3. **Voltages.** Change the sketch so the lamp stays on. Measure across the LED (forward voltage, about 2 V for red) and across the resistor. The two add up to the rail.
4. **Current, computed.** I = V across the resistor / R. Predict it first: (5 - 2) / R, so about 14 mA with 220 ohm, 3 mA with 1k, 0.3 mA with 10k.
5. **Current, measured.** Move the red probe to the mA jack, set the meter to mA, and put it in series between `A2` and the LED. Compare with step 4. Move the probe back to the V jack when you finish. A meter left on mA shorts the next thing you touch.
6. **Into the bench file.** Put the measured rail voltage into `supply_measured_v` in [`configs/bench.yaml`](../../../configs/bench.yaml), then run `main.py` (below). Diagnostics now checks your number, not a guess.

An Uno pin is good for about 20 mA. 40 mA is the absolute limit. That is why the resistor is not optional.

## Try

- Swap in each of your other resistor values. Predict the current and the brightness, then measure.
- Pull the resistor out. The breadboard LED goes dark and the onboard LED keeps blinking. Put it back.
- Change the delays to 5 ms on and 5 ms off. Predict what your eye sees, then look. Task 04 turns that effect into PWM.

## Check in code

`main.py` checks the same rules in Python: a bare LED is a resistor fault, a link from 5 V to ground is a short, and `configs/bench.yaml` passes diagnostics. A measured rail under 85 percent of 5 V fails the supply check, the same brownout gate the SO-101 gets later.

```bash
uv run python samples/01_arduino/00_blink/main.py
```

## Where this goes

This circuit is the first piece of three layers in [docs/architecture.md](../../../docs/architecture.md):

- **Electrical.** The `A2` LED stays on the bench through task 13 as the status lamp: 1 Hz means the loop is alive, a 5 Hz blink means STOP, and a lamp stuck on or off means the loop hung. The resistor is the first safety part.
- **Firmware.** Pins as named constants, safe outputs in `setup`, work in `loop`: every later sketch has this shape. Task 05 replaces `delay` with a fixed-rate loop, and this blink becomes the heartbeat.
- **Lab services.** The voltage you measured is now in a hardware file that diagnostics checks before a run. Every robot after this works the same way.

## Done when

- Both LEDs blink together once a second (500 ms on, 500 ms off), from a sketch you wrote, built, and flashed with `arduino-cli`.
- `notes.md` has predicted and measured values for the rail voltage, the resistor, the LED forward voltage, and the current with at least two resistors.
- `configs/bench.yaml` holds your measured rail voltage, and `main.py` prints `led lit=True` with no `FAIL` line.
- `hardware/bom.md` lists the kit contents.
- You can rebuild the circuit from a blank breadboard in ten minutes.

Stop here. Task 01 adds a button.
