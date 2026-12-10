# 06 - Estop and LCD

An Arduino Uno latches a stop from an interrupt on `D2`, shows `ARMED` or `STOP` on a 16x2 LCD over I2C, and blinks the lamp on `A2` at 1 Hz when armed and 5 Hz when stopped. A stop clears only when the estop is closed again and reset is held for a full second. No motor moves.

## What This Sample Shows

1. **A normally-closed estop fails safe**: the switch is closed to `GND` while armed. If the contact opens, or the wire falls out, the pull-up lifts `D2` high and that is the stop.
2. **A latch, cleared on purpose**: letting go of the estop does not clear the stop. Clearing needs the estop closed and reset held `kResetHoldMs` (1000 ms); any new estop edge, however short, starts the hold again.
3. **An interrupt does the minimum**: the handler drives the motor pins low and sets the flag. It never touches I2C or `Serial`. Pull the `SDA` wire and the stop still works with a dead display.
4. **I2C and a slow display**: two wires, an address (`0x27` or `0x3F`, whichever answers), and a redraw that takes about 51.5 ms, so the sketch redraws only when the screen changes.
5. **Physical AI step**: a robot that learns needs a stop the policy cannot override. This stop sits under every later sample, and its rule is small enough to test.

## Circuit and Output

![Schematic](images/06_estop_lcd_schematic.svg)
*Figure 1: The circuit. The NC estop holds `D2` low while armed. The reset button pulls `A3` low while held. Both pins use the Uno's pull-ups. The LCD backpack is on `A4` and `A5`. The `A2` lamp is unchanged and not drawn.*

![The circuit running](images/06_estop_lcd.jpeg)
*Figure 2: The assembled circuit, armed. The LCD shows `ARMED` and `ESTOP OK`. A still photo catches one screen: it cannot show the lamp blink or the stop.*

![One logged session](images/06_estop_lcd_run.png)
*Figure 3: One 75 s session, from [`data/run.csv`](data/run.csv). `state` stays at 1 after `estop` drops back to 0, until a reset has been held long enough. `stops` counts latches. The session ends in `STOP`. `lcd_us` moves by tens of microseconds around 51.5 ms.*

## Hardware and Wiring

- The 00 lamp on `A2`; a 16x2 LCD with an I2C backpack (`GND`, `VCC`, `SDA`, `SCL`); a 3-pin SPDT slide switch for the estop (a red NC mushroom button wires the same); a 4-pin tactile button for reset; four female-to-male and about five male-to-male jumpers; multimeter

Find the estop's pins, USB unplugged, meter on continuity: `COM` (usually the middle pin) touches one outer pin in each slider position. The outer pin that beeps with `COM` in the position you call armed is `NC`, the pin for `D2`. If nothing beeps, or two pairs beep at once, use a different part.

![Wiring diagram](images/06_estop_lcd_wiring.svg)
*Figure 4: Wiring. `COM` to the `GND` rail, `NC` to `D2`. The reset button's diagonal legs go to `A3` and the `GND` rail. The backpack takes four wires. Only the connections in the table matter.*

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

- No resistors: both inputs use the internal pull-up. Armed, the closed contact holds `D2` low; open, the pull-up lifts it high.
- Use diagonal corners of the 4-pin button. Two legs on the same side are always joined, and would hold `A3` low for ever.
- Never connect `D2` or `A3` to `5V`, and never make them outputs: a closed switch would short a driven pin.
- The LCD runs on 5 V logic and has its own I2C pull-ups. The blue trimmer on the backpack sets contrast; a multi-turn trimmer needs many turns.
- Check before powering: continuity across the rails must not beep. With the estop closed, `D2` to `GND` beeps; open it and the beep stops.
- The sketch drives the motor pins (`D5` to `D8`, `D10`, `D11`) low in `setup()`. Nothing is wired to them yet.

## Building, Uploading, Running

From the repo root. During a log, trip the estop, release it, hold reset; also try a short reset and a reset with the estop still open.

```bash
arduino-cli lib install "LiquidCrystal I2C"
arduino-cli compile --fqbn arduino:avr:uno --warnings all --library samples/01_arduino/libraries/vnelab samples/01_arduino/06_estop_lcd
arduino-cli board list
arduino-cli upload -p <port> --fqbn arduino:avr:uno samples/01_arduino/06_estop_lcd
uv run --extra hardware vnelab-log <port> --seconds 75 --out samples/01_arduino/06_estop_lcd/data/run.csv
uv run --extra plot vnelab-plot samples/01_arduino/06_estop_lcd/data/run.csv --channels state,estop,reset,stops,lcd_us --save run.png
```

## Expected Output

Compile: `Sketch uses 7230 bytes (22%)`, `Global variables use 548 bytes (26%)`, no warnings. `ARMED` and a 1 Hz lamp on boot, then:

| State | Line 1 | Line 2 | Lamp |
|---|---|---|---|
| Armed | `ARMED` | `ESTOP OK` | 1 Hz |
| Stopped, estop still open | `STOP` | `RELEASE ESTOP` | 5 Hz |
| Stopped, estop closed | `STOP` | `HOLD RESET 1s` | 5 Hz |

Lines from the committed session (recorded before the sketch moved onto the library `Estop`; the line is the same). The trip at 5713 ms, a clear when the hold reaches 1000 ms at 16194 ms, and a 619 ms reset that lets go with `state` still 1:

```
t_ms:5694,state:0,estop:0,reset:0,stops:0,lcd_us:51504,lcd_addr:39
t_ms:5713,state:1,estop:1,reset:0,stops:1,lcd_us:51536,lcd_addr:39
t_ms:16174,state:1,estop:0,reset:1,stops:1,lcd_us:51508,lcd_addr:39
t_ms:16194,state:0,estop:0,reset:1,stops:1,lcd_us:51456,lcd_addr:39
t_ms:31313,state:1,estop:0,reset:1,stops:2,lcd_us:51480,lcd_addr:39
t_ms:31334,state:1,estop:0,reset:0,stops:2,lcd_us:51480,lcd_addr:39
```

On this bench the reset button did not register on `A3`, so the recorded reset is a jumper from `A3` touched to `GND`: the same contact, but not the button itself.

## Try It

1. **Pull `SDA`.** Predict what still works. Trip the estop: the lamp goes to 5 Hz and `state` to 1, with a frozen display.
2. **Open at power-up.** Open the estop, then plug in USB. Predict the first screen: there is no edge, so `begin()` reads the level and latches.
3. **Bounce.** Flick the estop open and shut as fast as you can while holding reset. The hold restarts on every edge, so clearing takes a full second after the last flick.

## Key Concepts

### Arduino

- **`attachInterrupt`**: `D2` is interrupt 0. A `RISING` edge (NC opening) runs the handler at once, whatever `loop()` is doing.
- **`volatile` and atomic reads**: the latch and the counters change inside the interrupt. A `long` is read in four steps on an 8-bit chip, so the library copies them with interrupts off (`Estop::snapshot()`).
- **Level backstop**: an edge can be missed (open at power-up, or while interrupts were off), so `Estop::update()` also reads the level every tick.
- **`Wire.setWireTimeout`**: a stuck I2C bus must not freeze the loop. Needs the `arduino:avr` core 1.8.3 or newer.

### Circuit 101

- **Normally closed vs normally open**: NC is closed at rest, so a cut wire reads as a stop. NO is open at rest, so a cut wire reads as armed.
- **Pull-up as the fail-safe level**: with the contact open or gone, the 20 to 50 kohm pull-up decides the level, and the sketch defines HIGH as stop.
- **I2C**: two open-drain wires with pull-ups; every device has a 7-bit address, and the master starts every transfer.

## Code Structure

- [`06_estop_lcd.ino`](06_estop_lcd.ino): the sketch. The LCD probe and screens stay here; the latch is the library's.
- [`Estop`](../libraries/vnelab/src/arduino/estop.h) (born here), [`Button`](../libraries/vnelab/src/arduino/button.h), [`StatusLamp`](../libraries/vnelab/src/arduino/status_lamp.h), [`RateLoop`](../libraries/vnelab/src/core/rate_loop.h), and `pins::motorPinsLow()` as the make-safe. [`estop_test.cpp`](../../../tests/cpp/arduino/estop_test.cpp) tests the latch, release, hold, restart, power-up, and missed-edge cases.
- [`data/run.csv`](data/run.csv): the recorded session. [`images/`](images/): the schematic, the photo, the plot, and the wiring diagram.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| Backlight on, no text or all blocks | Contrast. Turn the blue trimmer on the backpack, a little at a time. |
| Boots in `STOP`; `STOP` never appears on opening | `NC` is on the wrong pin of the switch. Redo the continuity test. |
| `STOP` clears 1 s after the estop closes, untouched | `A3` is held low: the button's wires are on the same side. `reset` reads 1 in the whole log. |

## Where This Goes

Sketches 07 and 08 put an actuator under this same `Estop`, with a make-safe that does more than drive pins low.

Next: [`07_servo`](../07_servo/README.md).
