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
- Resistors: 220 ohm, 330 ohm, and 1k ohm
- Multimeter

Leave the motors, the H-bridge, and the LCD in the box. While the box is open, list what the smart car kit contains in [`hardware/bom.md`](../../../hardware/bom.md). Later tasks check that list before they ask you to buy anything.

## Wire

Unplug the USB cable before you move a wire.

1. Uno `5V` to the breadboard red rail. Uno `GND` to the blue rail.
2. LED long leg (anode) in its own row. Short leg (cathode) in the next row.
3. 220 ohm resistor from the short-leg row to the blue rail.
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
4. **Current, computed.** I = V across the resistor / R. Predict it first: (5 - 2) / 220 is about 14 mA.
5. **Current, measured.** Move the red probe to the mA jack, set the meter to mA, and put it in series between `A2` and the LED. Compare with step 4. Move the probe back to the V jack when you finish. A meter left on mA shorts the next thing you touch.

An Uno pin is good for about 20 mA. 40 mA is the absolute limit. That is why the resistor is not optional.

## Try

- Swap 220 ohm for 330 ohm, then 1k. Predict the current and the brightness, then measure.
- Pull the resistor out. The breadboard LED goes dark and the onboard LED keeps blinking. Put it back.
- Change the delays to 5 ms on and 5 ms off. Predict what your eye sees, then look. Task 04 turns that effect into PWM.

## Check in code

`main.py` checks the same rules in Python: a bare LED is a resistor fault, a link from 5 V to ground is a short, and `configs/bench.yaml` passes diagnostics.

```bash
uv run python samples/01_arduino/00_blink/main.py
```

## Done when

- Both LEDs blink together about twice a second, from a sketch you wrote, built, and flashed with `arduino-cli`.
- `notes.md` has predicted and measured values for the rail voltage, the resistor, the LED forward voltage, and the current with at least two resistors.
- `main.py` prints `led lit=True`.
- `hardware/bom.md` lists the kit contents.
- You can rebuild the circuit from a blank breadboard in ten minutes.

Stop here. Task 01 adds a button.
