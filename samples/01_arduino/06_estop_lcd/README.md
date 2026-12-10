# 06 - Estop and LCD

An Arduino Uno latches a stop from an interrupt on `D2`, shows `ARMED` or `STOP` on a 16x2 LCD over I2C, and blinks the lamp on `A2` at 1 Hz when armed and 5 Hz when stopped. A stop clears only when the estop is closed again and reset is held for a full second. No motor moves. The Uno logs every 20 ms tick, and `main.py` replays a recorded session against a model of the rule.

## What This Sample Shows

1. **A normally-closed estop fails safe**: the estop switch is closed to `GND` while armed. If the contact opens, or the wire falls out, the pull-up lifts `D2` high and that is the stop. A normally-open button reads "armed" when its wire is lost.
2. **Level and edge**: the interrupt fires on the rising edge of `D2`. A stop that is already there at power-up gives no edge, so `setup()` and `loop()` also read the level.
3. **A latch**: a stop stays until it is cleared on purpose. Letting go of the estop does not clear it: the session below shows the board in `STOP` with the estop closed for seconds.
4. **No debounce on the way in, a hold on the way out**: contact bounce re-enters the interrupt with the latch already set and changes nothing. Clearing is polled, debounced, and needs the estop closed and reset held `kResetHoldMs = 1000` ms. A 619 ms reset in the run did not clear it.
5. **An interrupt does the minimum**: the handler drives the motor pins low and sets the flag. It never touches I2C or `Serial`. Pull the `SDA` wire and the stop still works with a dead display.
6. **I2C**: two wires, `SDA` on `A4` and `SCL` on `A5`, with an address. The sketch tries `0x27`, then `0x3F`, and uses whichever acknowledges. It logs the one it found.
7. **The display is slow**: one LCD redraw takes about 51.5 ms, longer than the 20 ms tick. The sketch redraws only when the screen changes and times it with `micros()`, so the cost is a number and not a guess.
8. **Graduations**: `StatusLamp`, `Button` and `RateLoop` move into the [`vnelab`](../libraries/vnelab) library in this task, so every sketch from here on shares them. `Estop` was lifted out of this sketch into the library too, and the sketch now uses it.
9. **A model in Python**: [`latch.py`](../../../src/vertexnova/lab/safety/latch.py) is the rule as a pure function of the inputs. `main.py` feeds it the logged `estop`, `reset` and trip count and requires the board's state to match on every line.
10. **Link to physical AI**: a robot that learns needs a stop that the policy cannot override. This stop is the one that sits under every later sample, and its rule is small enough to test.

## Circuit and Output

![Schematic](images/06_estop_lcd_schematic.svg)
*Figure 1: The circuit. The NC estop holds `D2` low while armed. The reset button pulls `A3` low while held. Both pins use the Uno's pull-ups. The LCD backpack is on `A4` and `A5`. The `A2` lamp from 00 is unchanged and not drawn.*

![The circuit running](images/06_estop_lcd.jpeg)
*Figure 2: The assembled circuit, armed. The LCD, standing upright on the right, shows `ARMED` on its first line and `ESTOP OK` on its second. A still photo catches one screen: it cannot show the lamp blink or the stop.*

![One logged session](images/06_estop_lcd_run.png)
*Figure 3: One 75 s session on the bench, from [`data/run.csv`](data/run.csv). `state` is 1 while stopped, `estop` is 1 while the contact is open, `reset` is 1 while reset is held, and `stops` counts how many times the stop has latched, one for each change from armed into `STOP`. `state` stays at 1 after `estop` drops back to 0, until a reset has been held long enough. The session ends in `STOP`: the last trip was not cleared. `lcd_us` is the time of the last redraw and moves by tens of microseconds around 51.5 ms.*

## Hardware

- Arduino Uno and a USB data cable
- The 00_blink circuit: breadboard, one LED, 1k ohm resistor and its `GND` jumper (the lamp on `A2`)
- 16x2 character LCD with an I2C backpack, four pins: `GND`, `VCC`, `SDA`, `SCL`
- A 3-pin slide switch, SPDT, for the estop
- A 4-pin tactile button, for reset
- Female-to-male jumper wires, four, because the backpack header has male pins
- Male-to-male jumper wires, about five
- Multimeter (see [`hardware/multimeter.md`](../../../hardware/multimeter.md))

The slide switch stands in for a real normally-closed estop button. A red mushroom button with an NC contact wires the same way.

### Find the estop's pins

Unplug the USB cable. Put the meter on continuity.

1. The common pin (`COM`) is usually the middle one. It touches one outer pin in one slider position and the other outer pin in the other position.
2. Test `COM` against each outer pin in both positions. One outer pin beeps in the position you want to call armed: that is `NC`, the pin for `D2`.
3. If nothing beeps, or two pairs beep at once, it is not an SPDT switch. Use a different part.

### Wiring

Unplug the USB cable before you move a wire. The rails are from 00: the red rail is `5V`, the blue rail is `GND`.

![Wiring diagram](images/06_estop_lcd_wiring.svg)
*Figure 4: Wiring. `COM` goes to the `GND` rail and `NC` to `D2`. The reset button's diagonal legs go to `A3` and the `GND` rail. The LCD backpack takes four wires. Your layout can differ, the photo shows one: only the connections in the table matter.*

| # | From | To |
|---|---|---|
| 1 | LCD backpack `GND` | Breadboard blue rail (`GND`) |
| 2 | LCD backpack `VCC` | Breadboard red rail (`5V`) |
| 3 | LCD backpack `SDA` | Uno `A4` |
| 4 | LCD backpack `SCL` | Uno `A5` |
| 5 | Estop switch `COM` | Breadboard blue rail (`GND`) |
| 6 | Estop switch `NC` | Uno `D2` |
| 7 | Reset button, one leg | Uno `A3` |
| 8 | Reset button, the diagonally opposite leg | Breadboard blue rail (`GND`) |

- There are no resistors. Both inputs use the internal pull-up (`INPUT_PULLUP`). Armed, the closed estop contact holds `D2` low. Open, the pull-up lifts it high.
- A 4-pin tactile button has its legs joined in pairs. Use diagonal corners, so the two wires are on opposite sides of the contact. Two legs of the same side are always connected, and that holds `A3` low for ever.
- Never connect `D2` or `A3` to `5V`, and never make them outputs: a closed switch would short a driven pin.
- The LCD runs on 5 V logic, so it needs no level shifting. The backpack has its own I2C pull-ups.
- The blue trimmer on the backpack sets contrast. The backlight can be on with no text at all if it is turned the wrong way, and a multi-turn trimmer needs many turns.
- Check before powering: meter on continuity across the red and blue rails must not beep. With the estop closed, `D2` to `GND` beeps. Open it and the beep stops.
- The sketch drives the motor pins (`D5` to `D8`, `D10`, `D11`) low in `setup`. Nothing is wired to them yet.

## Building

The sketch uses the `vnelab` library and `LiquidCrystal I2C`. Install the display library once:

```bash
arduino-cli lib install "LiquidCrystal I2C"
```

From the repo root:

```bash
arduino-cli compile --fqbn arduino:avr:uno --warnings all --library samples/01_arduino/libraries/vnelab samples/01_arduino/06_estop_lcd
```

Expected: `Sketch uses 6918 bytes (21%) of program storage space` with 535 bytes of global variables. The compiler prints warnings from inside the `LiquidCrystal_I2C` library: none are from the sketch or from `vnelab`. The sketch calls `Wire.setWireTimeout`, which needs the `arduino:avr` core 1.8.3 or newer.

## Uploading

```bash
arduino-cli board list
arduino-cli upload -p <port> --fqbn arduino:avr:uno samples/01_arduino/06_estop_lcd
```

`<port>` is the Port column for the Uno (`/dev/cu.usbmodem...` on a Mac, `/dev/ttyACM0` on the Spark). It changes with the USB socket, so look it up before each upload. Install and port notes are in [setup.md](../setup.md).

## Running

The Uno runs the sketch as soon as the upload finishes. The LCD shows `ARMED`, and the lamp blinks at 1 Hz. Slide the estop open: `STOP`, and the lamp blinks at 5 Hz. To record a session (close the serial monitor first: it shares the port), 75 s leaves room for several trips:

```bash
uv sync --extra hardware
uv run vnelab-log <port> --seconds 75 --out samples/01_arduino/06_estop_lcd/data/run.csv
```

Run one logger at a time. A second one on the same port garbles both.

Do these in order, and wait for the screen each time:

| # | The LCD shows | You do | Then |
|---|---|---|---|
| 1 | `ARMED` | Open the estop | `STOP`, `RELEASE ESTOP` |
| 2 | `RELEASE ESTOP` | Hold reset with the estop still open | nothing changes |
| 3 | `RELEASE ESTOP` | Close the estop | `HOLD RESET 1s`, and it stays |
| 4 | `HOLD RESET 1s` | Tap reset for under a second | nothing changes |
| 5 | `HOLD RESET 1s` | Hold reset for 1.5 s | `ARMED` |

Then replay the session with no board attached:

```bash
uv sync
uv run python samples/01_arduino/06_estop_lcd/main.py
uv run --extra plot python samples/01_arduino/06_estop_lcd/main.py --save samples/01_arduino/06_estop_lcd/images/06_estop_lcd_run.png
```

`main.py` exits 0 for a good session. It exits 1 if a channel is missing, a flag is not 0 or 1, the time does not advance, the board's state differs from the rule on any line, the session never showed one of the four cases (a trip, a release that did not clear, a reset let go before the hold time, a full reset), or a clear took more than the hold time plus 3 ticks. It exits 2 for a missing file or a bad `--hold-ms`. If you change `kResetHoldMs`, pass the same number as `--hold-ms`.

## Expected Output

On the Uno: `ARMED` and a 1 Hz lamp on boot. These are the three screens:

| State | Line 1 | Line 2 | Lamp |
|---|---|---|---|
| Armed | `ARMED` | `ESTOP OK` | 1 Hz |
| Stopped, estop still open | `STOP` | `RELEASE ESTOP` | 5 Hz |
| Stopped, estop closed | `STOP` | `HOLD RESET 1s` | 5 Hz |

A few lines from the recorded session. The trip: `stops` goes to 1 on the first tick after the estop opens. The clear: `state` returns to 0 on the tick where the hold reaches 1000 ms. The 619 ms reset let go with `state` still 1.

```
t_ms:5694,state:0,estop:0,reset:0,stops:0,lcd_us:51504,lcd_addr:39
t_ms:5713,state:1,estop:1,reset:0,stops:1,lcd_us:51536,lcd_addr:39
t_ms:5767,state:1,estop:1,reset:0,stops:1,lcd_us:51536,lcd_addr:39
t_ms:16174,state:1,estop:0,reset:1,stops:1,lcd_us:51508,lcd_addr:39
t_ms:16194,state:0,estop:0,reset:1,stops:1,lcd_us:51456,lcd_addr:39
t_ms:31313,state:1,estop:0,reset:1,stops:2,lcd_us:51480,lcd_addr:39
t_ms:31334,state:1,estop:0,reset:0,stops:2,lcd_us:51480,lcd_addr:39
```

From `main.py`, on the committed run:

```
run.csv: 3751 lines over 75.0 s of board time, tick 20 ms (largest gap 54 ms)
transitions:
  t=    5713 ms  STOP   latched by estop open
  t=   11694 ms  still STOP after the estop was released
  t=   16194 ms  ARMED  reset held 1000 ms with the estop closed
  t=   22473 ms  STOP   latched by estop open
  t=   27654 ms  still STOP after the estop was released
  t=   31334 ms  reset let go after 619 ms: still STOP
  t=   33214 ms  ARMED  reset held 1020 ms with the estop closed
  t=   37153 ms  STOP   latched by estop open
  t=   44493 ms  still STOP after the estop was released
  t=   49174 ms  ARMED  reset held 1000 ms with the estop closed
  t=   53334 ms  STOP   latched by estop open
the board's state matches the rule on all 3751 lines
LCD: 0x27, 10 redraws, median 51488 us (largest 51536 us) against a 20000 us tick
```

What it says:

- **The rule holds.** The board's state equals `StopLatch`'s on all 3751 lines, with four trips, three releases that stayed stopped, one short reset, and three full resets.
- **A hold of 1000 ms clears it, and not before.** The clears show holds of 1000, 1020 and 1000 ms: the board clears on the first 20 ms tick at or after the hold, and the log shows the tick, not the moment.
- **The session shows no reset with the estop open.** The rule says it must do nothing, and `main.py` checks that case only when it appears in the file. This session did not include it, so the sketch's behavior there was checked by eye on the bench (the LCD stayed on `RELEASE ESTOP`), not in the log.
- **The display is slow.** A redraw took 51.5 ms. The loop tick that draws is the longest in the run, 54 ms against 20 ms: the line after the trip at 5713 ms comes at 5767 ms. The loop then catches up to its grid. The interrupt does not wait for it: the stop is latched before the redraw starts.
- **How the reset was made in this recording.** On this bench the 4-pin button did not register on `A3`, so the reset in the recorded session is a jumper wire from `A3`, touched to `GND` by hand. It is the same contact as a pressed button, so the sketch and the replay are unchanged, but the button itself is not what was recorded here. If your reset button works, the run will look the same.

The line the board prints has seven channels:

| Label | Meaning | Unit |
|---|---|---|
| `t_ms` | the board's `millis()` | milliseconds |
| `state` | 0 `ARMED`, 1 `STOP` (latched) | 0 or 1 |
| `estop` | 1 while the estop contact is open (active) | 0 or 1 |
| `reset` | 1 while reset is held, debounced | 0 or 1 |
| `stops` | how many times the stop latched since power-up | count |
| `lcd_us` | how long the last LCD redraw took | microseconds |
| `lcd_addr` | the I2C address that answered: 39 is `0x27`, 63 is `0x3F`, 0 is no display | decimal |

## Try It (quick checklist)

Write each prediction down before you measure it, then compare.

1. **Identify the switch.** With the meter on continuity and the USB unplugged, find `COM` and `NC` as in the table above. Which outer pin is `NC` in your armed position?
2. **Pull the wire.** While armed, pull the `NC` wire out of `D2`. Predict the screen, then do it. A normally-open button would not have stopped.
3. **Reset first.** Open the estop, hold reset, then close the estop with reset still held. Predict when it clears: the hold counts only while both are true, so it takes a full second after the estop is closed.
4. **Tap it.** Tap reset for under a second with the estop closed. What does the screen show? Raise `kResetHoldMs` to 3000, upload, and pass `--hold-ms 3000` when you replay.
5. **Kill the display.** Pull the `SDA` wire and open the estop. The lamp goes to 5 Hz and the outputs are low, with a dead screen. The sketch looks for the display once, in `setup()`, so the screen stays dead after you plug the wire back in until you reset the Uno.
6. **Latency.** Add `delay(300)` to the end of `loop()` and upload. Open the estop: the screen and the lamp lag by up to 300 ms, while the interrupt has already driven the motor pins low. A polled stop would be this late. Remove the `delay` afterwards.
7. **The redraw.** Read `lcd_us` in the log and compare it with the 20 ms tick. How many ticks does one redraw cost? What would a loop that redraws every tick do to its rate?
8. **A normally-open estop.** Wire a tactile button from `D2` to `GND`, set `kEstopNormallyClosed = false`, upload and open the circuit by lifting its wire. Which fault does it miss?

## Key Concepts

- **Normally closed (NC) and fail-safe**: the safe state is the one reached by losing power or a wire. An NC contact held closed reads "stop" when it opens or breaks. A normally-open button reads "armed" when its wire breaks.
- **Level and edge**: an edge says "it changed", a level says "it is". The interrupt catches the edge. The loop's check of the level catches a stop that was already there, or one that came while interrupts were off.
- **Latch**: a state that holds after the cause goes away and clears only by a deliberate act. A latch with no debounce on the way in cannot miss a bounce, because a second trip changes nothing.
- **Debounce on the way out**: the reset button bounces, so `Button` filters it for 20 ms. A bounce on the way out could clear a stop by accident.
- **Deliberate reset**: held for a full second, with the estop closed. A bump or a tap cannot re-arm the robot.
- **An interrupt does the minimum**: it sets the latch and drives the outputs low. I2C and `Serial` use interrupts of their own and take milliseconds, so they stay out of it.
- **Atomic reads**: a `long` is read in four steps on an 8-bit chip. `loop()` copies the shared flag, the trip count and the pin level with interrupts off, so a line of telemetry never disagrees with itself.
- **I2C**: a shared bus of two wires. A master addresses a device and the device acknowledges. The LCD backpack uses `0x27` or `0x3F`. The IMU in `02_raspberry_pi/02_i2c_imu` talks over the same kind of bus. `Wire.setWireTimeout` keeps a stuck bus from freezing the loop for ever.
- **Software stop vs a real one**: this stop is code. It works while the Uno is running the sketch and the outputs are not written again. A real estop cuts motor power in hardware, which task 08 adds through the H-bridge enable.

## Code Structure

- [`06_estop_lcd.ino`](06_estop_lcd.ino): the sketch. `vne::lab::Estop` latches the stop in the interrupt, with `pins::motorPinsLow()` as its make-safe, and backs the interrupt up from the loop. `loop()` runs on a 50 Hz `RateLoop`, reads the inputs once, clears on a held reset, drives the lamp, redraws the LCD when the screen changes and prints a line every tick.
- [`main.py`](main.py): replays `data/run.csv` and checks it against `StopLatch`. Run it with `--csv` for another file.
- [`latch.py`](../../../src/vertexnova/lab/safety/latch.py): `StopLatch`, tested in [`test_safety_latch.py`](../../../tests/test_safety_latch.py).
- [`libraries/vnelab`](../libraries/vnelab): `StatusLamp`, `Button` and `RateLoop`, each with an example sketch. The contract for the lamp is in [`libraries/vnelab/README.md`](../libraries/vnelab/README.md#status-lamp-contract).
- [`serial_log.py`](../../../src/vertexnova/lab/serial_log.py) and [`plot.py`](../../../src/vertexnova/lab/plot.py): the logger and plotter from 02 and 03.
- [`images/`](images/): the photo, the schematic, the wiring diagram and the logged session.

Format the sketch with `python3 scripts/formatter.py --file samples/01_arduino/06_estop_lcd/06_estop_lcd.ino`. CI compiles and format-checks every sketch under `samples/`, passing `--library samples/01_arduino/libraries/vnelab`.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| The backlight is on and the screen shows no text, or all blocks | Contrast. Turn the blue trimmer on the backpack, a little at a time: a multi-turn trimmer needs many turns. |
| The backlight is off | `VCC` or `GND` on the backpack is not connected, or the backlight jumper on the backpack is missing. |
| The backlight is on, contrast is right, nothing is written, and `lcd_addr` is 0 | The backpack does not answer at `0x27` or `0x3F`. Check `SDA` on `A4` and `SCL` on `A5`, not swapped. |
| The sketch boots in `STOP` | The estop is open at power-up, or `NC` is on the wrong pin. Check with the meter: closed, `D2` to `GND` beeps. |
| `STOP` never appears when you open the estop | `D2` is on the wrong pin of the switch, or on `NO`. Redo the continuity test. |
| `STOP` clears by itself 1 s after the estop is closed | `A3` is held low: the button's wires are on the same side of the contact, or `A3` is wired to `GND`. `reset` reads 1 for the whole log. |
| Reset never clears `STOP` and `reset` stays 0 in the log | The button is not reaching `A3` or `GND`. Touch a jumper from `A3` to `GND` to prove the sketch and the pin, then check the button's legs and rows. |
| `main.py` says the session never showed a case | Record again and do each row of the table in Running. |
| `main.py` says the board and the rule disagree | `--hold-ms` is not the sketch's `kResetHoldMs`, or two loggers shared the port. Record again. |
| No lines in `vnelab-log`, or `pyserial is missing` | Close the serial monitor. Run `uv sync --extra hardware`. `uv run --extra plot` removes that extra again. |
| Compile error `LiquidCrystal_I2C.h: No such file` | `arduino-cli lib install "LiquidCrystal I2C"`. |
| Compile error `'class TwoWire' has no member named 'setWireTimeout'` | The `arduino:avr` core is older than 1.8.3. `arduino-cli core upgrade arduino:avr`. |
| Compile error `vnelab.h: No such file` | Add `--library samples/01_arduino/libraries/vnelab`. |

## Where This Goes

- **The lamp contract.** The 5 Hz blink for STOP is in the lamp table in [`libraries/vnelab/README.md`](../libraries/vnelab/README.md#status-lamp-contract). Every sketch from here keeps it.
- **A servo.** [`07_servo`](../07_servo/README.md) is the first output. The stop here is the one a servo sketch will be wired under.
- **A motor.** [`08_dc_motor_hbridge`](../08_dc_motor_hbridge/README.md) turns this into `Estop` in the library, and adds the hardware cut: the H-bridge enable low on a stop, and a latched flag that keeps later code from writing the outputs back.
- **The bus again.** [`02_raspberry_pi/02_i2c_imu`](../../02_raspberry_pi/02_i2c_imu/README.md) reads an IMU over I2C from Python. The probe and the timeout here are how a driver finds a device and survives a missing one.
- **A host timeout.** [`02_raspberry_pi/04_pi_drives_car`](../../02_raspberry_pi/04_pi_drives_car/README.md) adds a command timeout that latches the same stop when the host goes quiet.

Next: [`07_servo`](../07_servo/README.md).
