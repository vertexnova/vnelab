# 01 - Button

An Arduino Uno reads a push button on `D4` and drives two lamps from it: the breadboard LED toggles once per press (debounced), and the Uno's built-in `L` LED toggles on every raw press edge, bounce included. It shows what a digital input is, why a real button needs debouncing, and the difference between a level and an event.

## What This Sample Shows

1. **Digital input with a pull-up**: `INPUT_PULLUP` ties `D4` to 5 V inside the chip. Released reads `HIGH`, pressed reads `LOW`, and no external resistor is needed.
2. **Edge, not level**: the sketch acts when the input changes, so holding the button gives one toggle.
3. **Contact bounce and debounce**: a contact chatters for a few milliseconds. A level must hold for `kDebounceMs` (20 ms) before it counts.
4. **Non-blocking timing**: `millis()` replaces `delay()`, so the loop never stops reading.
5. **Physical AI step**: a press is the simplest observation a robot gets, one bit as an event. Cleaning noise out of a signal before anything uses it is the first step of every sensor pipeline.

## Circuit and Output

![Schematic](images/01_button_schematic.svg)
*Figure 1: The button circuit. The pull-up inside the Uno holds D4 at 5 V until the button joins it to GND. The LED circuit from 00_blink is unchanged and is not drawn.*

![Button released, LED off](images/01_button_off.jpeg)
*Figure 2: Released. The breadboard LED is dark.*

![Button pressed, LED on](images/01_button_on.jpeg)
*Figure 3: After a tap. The breadboard LED is on. A still photo shows one instant: it cannot show the bounce.*

## Hardware and Wiring

- The 00_blink circuit (Uno, breadboard, LED, 1k ohm, the `A2` jumper). The second lamp is the Uno's built-in `L` LED.
- One 4-pin tactile push button and two more jumper wires; multimeter

Unplug the USB cable before you move a wire. `D4` is on the DIGITAL header, the long edge opposite POWER and ANALOG IN.

![Wiring diagram](images/01_button_wiring.svg)
*Figure 4: Wiring. The button straddles the centre gap, `D4` goes to its top-right column, and its bottom-left column goes to the GND rail. Only the connections in the table matter, not the layout.*

| # | From | To |
|---|---|---|
| 1 | Uno `GND` | Breadboard blue rail (-) |
| 2 | Uno `5V` | Breadboard red rail (+) |
| 3 | Uno `A2` | LED long leg (anode, +) column |
| 4 | LED short leg (cathode, -) column | 1k resistor, then the blue rail (-) |
| 5 | Uno `D4` | Button pin, top-right |
| 6 | Button pin, bottom-left | Blue rail (-) |

- Rows 1 to 4 are the 00_blink circuit and do not change.
- A 4-pin button has two pairs of pins joined inside; a press joins the pairs. Wire two pins on opposite corners, so a press is the only path from `D4` to `GND`.
- Check before powering: meter on continuity between `D4` and the blue rail. It beeps only while the button is held. A beep with the button released means both wires sit on a joined pair.
- No wire may link the red rail to the blue rail. Continuity across the rails must not beep.
- `D4` is an input. Never set it to `OUTPUT` with the button wired: a press would short a driven pin to GND.

## Building, Uploading, Running

From the repo root:

```bash
arduino-cli compile --fqbn arduino:avr:uno --warnings all --library samples/01_arduino/libraries/vnelab samples/01_arduino/01_button
arduino-cli board list
arduino-cli upload -p <port> --fqbn arduino:avr:uno samples/01_arduino/01_button
```

## Expected Output

- Compile: no warnings, `Sketch uses 1556 bytes (4%)`, `Global variables use 33 bytes (1%)`.
- Both LEDs start off. Each tap toggles the breadboard LED once, every time.
- The onboard `L` LED toggles on every raw press edge, so a bouncing press can toggle it two or three times and leave it out of step with the breadboard LED. A good button bounces rarely, so a single tap rarely shows it.
- Holding the button changes nothing after the first toggle. A button held at power-up is not a press, for either LED.

## Try It

1. **Levels.** Predict the voltage between `D4` and `GND`, released and pressed. Measure both. Why is released not exactly 5 V?
2. **Debounce off.** Set `kDebounceMs` to `0`, upload, and tap 20 times: the breadboard LED now follows every edge, like `L`. Touch a jumper from `D4` straight to `GND` instead of the button: a scraped contact bounces far more. Then try 100 ms and a fast double tap.
3. **Float the input.** Add `pinMode(pins::kButton, INPUT);` after `g_button.begin();` in `setup()` (no pull-up), upload, release the button, and bring a finger near the `D4` jumper. An input with nothing on it picks up noise. Take the line out again.

## Key Concepts

### Arduino

- **`INPUT_PULLUP`**: switches on the resistor to 5 V inside each pin, so the button only has to pull the pin down.
- **Active low**: pressed reads `LOW`. The wiring decides what a level means, and the sketch has to know it.
- **Debounce by stable time**: ignore a change until it has held for `kDebounceMs`. A human tap lasts 50 ms or more, so 20 ms loses nothing; a longer window adds delay and eats fast taps.
- **Edge vs level**: a level is a state (the button is down); an edge is an event (it just went down). Commands want events; state wants levels.
- **`millis()` arithmetic**: `now_ms - since_ms` stays correct when the clock wraps after about 50 days, because the subtraction is unsigned.

### Circuit 101

- **Pull-up resistor**: it gives a pin a defined level when nothing else drives it. The Uno's are 20 to 50 kohm, so a press passes 5 V / 20k to 50k = 0.1 to 0.25 mA.
- **Floating input**: an input pin draws almost no current, so with nothing connected its level is whatever noise is near.
- **Contact bounce**: metal contacts rebound for roughly 1 to 5 ms. The loop reads the pin every few microseconds and sees each rebound.

## Code Structure

- [`01_button.ino`](01_button.ino): the sketch. The raw edge is a compare with the level on the last pass; the debounced edge comes from `vne::lab::Button`.
- [`Button`](../libraries/vnelab/src/arduino/button.h): the pull-up and the pin read, around [`Debouncer`](../libraries/vnelab/src/core/debouncer.h), which takes the time and the level as arguments. Tested in [`button_test.cpp`](../../../tests/cpp/arduino/button_test.cpp) and [`debouncer_test.cpp`](../../../tests/cpp/core/debouncer_test.cpp), clock wrap included.
- [`images/`](images/): the two photos, the schematic, and the wiring diagram.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| The breadboard LED never toggles; `D4` reads 0 V released | Both button wires sit on a joined pair of pins. Move one wire to the opposite corner. |
| It toggles on some presses only | A loose leg or jumper. Re-seat the button and press firmly. |
| Both LEDs toggle at random | `D4` is floating: the jumper is not in `D4`, or the board runs another sketch. |

## Where This Goes

The debounce rule is the `Button` module that later sketches include; the estop in task 06 is a button read through the same idea, then latched.

Next: [`02_serial_plot`](../02_serial_plot/README.md).
