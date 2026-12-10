# 01 - Button

An Arduino Uno reads a push button on `D4` and drives two lamps from it: the breadboard LED toggles once per press, and the Uno's built-in `L` LED toggles on every raw falling edge, bounce included. Setting `kDebounceMs` to 0 gives the breadboard LED the same behaviour as `L`. It shows what a digital input is, why a real button needs debouncing, and the difference between a level (held down) and an event (pressed).

## What This Sample Shows

1. **Digital input with a pull-up**: `pinMode(D4, INPUT_PULLUP)` ties the pin to 5 V inside the chip. Released reads `HIGH`, pressed reads `LOW`, and no external resistor is needed.
2. **Edge, not level**: the sketch acts when the input changes from `HIGH` to `LOW`, so holding the button gives one toggle.
3. **Contact bounce and debounce**: a mechanical contact chatters for a few milliseconds. A level must hold for `kDebounceMs` (20 ms) before it counts.
4. **Non-blocking timing**: `millis()` replaces `delay()`, so the loop never stops reading. Every later sketch with a motor needs this.
5. **A model in Python**: [`debounce.py`](../../../src/vertexnova/lab/debounce.py) applies the same rule to a synthetic bouncing trace, and `main.py` prints the result. It verifies the algorithm, not your button. The two LEDs are the hardware proof.
6. **Link to physical AI**: a press is the simplest observation a robot gets: one bit, as an event. Cleaning noise out of a signal in time, before anything uses it, is the first step of every sensor pipeline that follows.

## Circuit and Output

![Schematic](images/01_button_schematic.svg)
*Figure 1: The button circuit. The pull-up inside the Uno holds D4 at 5 V until the button joins it to GND. The LED circuit from 00_blink is unchanged and is not drawn.*

![Button released, LED off](images/01_button_off.jpeg)
*Figure 2: Released. The breadboard LED is dark.*

![Button pressed, LED on](images/01_button_on.jpeg)
*Figure 3: After a tap. The breadboard LED is on. A still photo shows one instant: it cannot show the bounce.*

## Hardware

- Arduino Uno and a USB data cable
- The 00_blink circuit: breadboard, one LED, 1k ohm resistor, and the `A2` jumper. No second LED: the other lamp is the Uno's built-in `L` LED next to pin 13
- One 4-pin tactile push button
- Two more jumper wires (`D4`, and the button's GND corner)
- Multimeter

The LED in the photos is blue. A blue LED drops about 3 V, so with the 1k resistor it takes about (4.9 V - 3 V) / 1000 ohm = 1.9 mA. That is well above the 0.5 mA below which `circuit.py` calls an LED dim. The resistor rules are in [`circuit.py`](../../../src/vertexnova/lab/circuit.py).

### Wiring

Unplug the USB cable before you move a wire. `D4` is on the DIGITAL header, the long edge of the Uno opposite the POWER and ANALOG IN headers.

![Wiring diagram](images/01_button_wiring.svg)
*Figure 4: Wiring. The LED and resistor are the 00_blink circuit. The amber `L` LED is built into the Uno and needs no wire. The button straddles the centre gap, `D4` goes to its top-right column, and its bottom-left column goes to the GND rail. Your layout can differ from the drawing, the photos show one: only the connections in the table matter.*

| # | From | To |
|---|---|---|
| 1 | Uno `GND` | Breadboard blue rail (-) |
| 2 | Uno `5V` | Breadboard red rail (+) |
| 3 | Uno `A2` | LED long leg (anode, +) column |
| 4 | LED short leg (cathode, -) column | 1k resistor, then the blue rail (-) |
| 5 | Uno `D4` | Button pin, top-right |
| 6 | Button pin, bottom-left | Blue rail (-) |

- Rows 1 to 4 are the 00_blink circuit and do not change.
- A 4-pin tactile button has two pairs of pins that are joined inside; a press joins the pairs. Wire two pins on opposite corners, one across the centre gap from the other. Whichever way the pairs run, a press is then the only path from `D4` to `GND`.
- Check before powering: meter on continuity between `D4` and the blue rail. It beeps only while the button is held. A beep with the button released means the two wires sit on a joined pair.
- No wire may link the red rail to the blue rail. Continuity across the rails must not beep.
- `D4` is an input in the sketch. Never set it to `OUTPUT` with the button wired: a press would short a driven pin to GND.

## Building

From the repo root:

```bash
arduino-cli compile --fqbn arduino:avr:uno --warnings all samples/01_arduino/01_button
```

Expected: no warnings, and `Sketch uses 1142 bytes (3%) of program storage space` with 21 bytes of global variables.

## Uploading

```bash
arduino-cli board list
arduino-cli upload -p <port> --fqbn arduino:avr:uno samples/01_arduino/01_button
```

`<port>` is the Port column for the Uno (`/dev/cu.usbmodem...` on a Mac, `/dev/ttyACM0` on the Spark). It changes with the USB socket, so look it up before each upload. Install and port notes are in [setup.md](../setup.md).

## Running

The Uno runs the sketch as soon as the upload finishes. To run the Python model:

```bash
uv sync
uv run python samples/01_arduino/01_button/main.py
```

The exit code is 0 when the debounced count equals the number of pushes in the trace and the raw count is higher.

## Expected Output

On the Uno: both LEDs start off. Each tap toggles the breadboard LED once, every time. The onboard `L` LED toggles on every raw falling edge, so on a bouncing press it can toggle two or three times and end up out of step with the breadboard LED. A clean button may bounce rarely, so a single tap rarely shows it. Holding the button down changes nothing after the first toggle.

From `main.py`:

```
synthetic trace: 3 pushes, 13001 samples, window 20 ms
raw presses (no debounce): 11
debounced presses: 3
model only: the two LEDs on the board are the hardware proof
```

The trace is made up: three pushes, each with a few sub-millisecond bounces when it goes down and when it comes back up. The 11 is what a sketch that trusts every edge would count, and the 3 is what the debounce rule keeps.

## Try It (quick checklist)

Write each prediction down before you measure it, then compare.

1. **Levels.** Meter on DC volts between `D4` and `GND`. Released: about 5 V. Pressed: about 0 V. Why is the released reading not exactly 5 V?
2. **Pull-up current.** Predict 5 V divided by 20 to 50 kohm, so 0.1 to 0.25 mA. Put the meter on mA in series between the button and GND, and press. Compare. Move the red probe back to the V jack afterwards: a meter left on mA shorts the next thing you touch.
3. **Count disagreements.** Tap 20 times. Note how often the onboard `L` ends up differently from the breadboard LED. A clean button may give none. Then touch a jumper wire straight to `GND` instead of using the button: a scraped wire contact bounces far more.
4. **Debounce off.** Set `kDebounceMs` to `0`, upload, and tap again. The breadboard LED now follows every edge, like `L`. Then try 5, 20, and 100 ms. Predict what 100 ms does to a fast double tap.
5. **Hold.** Hold the button for five seconds. One toggle, not many: the sketch reacts to the edge, not the level.
6. **Float the input.** Change `INPUT_PULLUP` to `INPUT`, upload, and release the button. Bring a finger near the `D4` jumper. An input with nothing on it picks up noise. Put `INPUT_PULLUP` back.
7. **Model.** Run `main.py` with a different window: edit `STABLE_MS` to 0.2 and see which bounces get through.

## Key Concepts

- **Pull-up**: a resistor from the pin to 5 V gives a pin a defined level when nothing else drives it. The Uno has one inside each pin, switched on by `INPUT_PULLUP`. The button then only has to pull the pin down.
- **Active low**: pressed reads `LOW`. The wiring decides the meaning of a level, and the sketch has to know it.
- **Contact bounce**: metal contacts rebound for roughly 1 to 5 ms. The loop reads the pin every few microseconds, so it sees every rebound as a separate press.
- **Debounce by stable time**: ignore a change until it has held for `kDebounceMs`. A human tap lasts 50 ms or more, so 20 ms loses nothing. A longer window adds delay and eats fast taps.
- **Edge vs level**: a level is a state (the button is down); an edge is an event (the button just went down). Controllers and policies want events for commands and levels for state.
- **`millis()` without `delay()`**: the sketch compares times instead of waiting, so the loop keeps running. `now_ms - raw_changed_ms_` is correct even when the clock wraps around, because the subtraction is unsigned.
- **Named state**: `is_raw_pressed_` and `is_stable_pressed_` are the two levels `vne::lab::Debouncer` tracks inside `Button`: what the pin says now, and what has been steady long enough to trust.

## Code Structure

- [`01_button.ino`](01_button.ino): the sketch. It uses `D4` for the button, `A2` for the lamp, and `LED_BUILTIN` for the raw-edge LED. `vne::lab::Button` from [`vnelab`](../libraries/vnelab/README.md) does the debounce; the raw edge is a compare with the level on the last pass. `loop()` toggles each LED from its edge. `setup()` drives both outputs `LOW` before it configures the input.
- [`main.py`](main.py): runs the debounce rule on a synthetic bounce trace.
- [`debounce.py`](../../../src/vertexnova/lab/debounce.py): `Debouncer`, the same rule as the sketch. One difference: it takes its starting level from the first sample, and the sketch assumes the button is released at power-up. [`test_debounce.py`](../../../tests/test_debounce.py) tests it, including the 19 ms against 20 ms boundary, and CI runs `main.py` through [`tests/test_lab.py`](../../../tests/test_lab.py).
- [`images/`](images/): the two photos, the schematic, and the wiring diagram.

Format the sketch with `python3 scripts/formatter.py --file samples/01_arduino/01_button/01_button.ino`. CI compiles and format-checks every sketch under `samples/`.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| The breadboard LED toggles once at power-up and never again | `D4` is always joined to GND: the two button wires sit on a joined pair of pins. Move one wire to the opposite corner. |
| Nothing toggles, neither LED | The `D4` jumper is not in the button column, or the button is not across the gap. Meter on continuity from `D4` to the blue rail: it must beep while pressed. |
| It toggles on some presses only | A loose leg or jumper. Re-seat the button and press it firmly. |
| The onboard LED disagrees with the breadboard LED | Contact bounce. This is the demonstration, not a fault. |
| Both LEDs toggle at random | `D4` is floating: the jumper is not in `D4`, or the sketch is not this one. |
| Breadboard LED dark all the time | The 00_blink circuit changed: check the LED direction and the `A2` jumper. |
| Upload or port errors | Same as 00_blink: close the serial monitor, run `board list` again. |

## Where This Goes

- **Firmware.** The debounce logic becomes the `Button` module in [`vnelab`](../libraries/vnelab/README.md) (debounce and edges), which later sketches include. The estop in task 06 is a button read through this same rule, then latched.
- **Observation.** A press is the first discrete event in the stack. The edge-detection habit reappears for every limit switch and trigger a robot has.
- **Timing.** `millis()` arithmetic is the first step to the fixed-rate loop of task 05.
- **Lab services.** The `Debouncer` in `vertexnova.lab` lets Python code process the same signal later, when a host reads button events from a robot.

Next: [`02_serial_plot`](../02_serial_plot/README.md).
