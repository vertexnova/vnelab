# 06 Estop and LCD

One task. A button latches `STOP` on the LCD, and reset is the only way back to `ARMED`. No motor moves.

## Parts for this task

Keep the task 00 LED on `A2`. Add:

- Estop button, Uno `D2` to one leg, the other leg to ground
- Reset button, Uno `A3` to one leg, the other leg to ground
- 16x2 LCD with an I2C backpack: SDA `A4`, SCL `A5`, backpack `VCC` to the red rail, `GND` to the blue rail

The buttons use the Uno's internal pull-ups. Do not add an external pull-up resistor.

Install the LCD library once:

```bash
arduino-cli lib install "LiquidCrystal I2C"
```

If the display stays blank, the backpack address is the other common one. Try `0x27`, then `0x3F`.

## Behavior to write

Folder `06_estop_lcd`. The sketch name matches the folder.

- Boot shows `ARMED` and the `A2` lamp blinks at 1 Hz.
- Estop pressed latches `STOP` and the lamp blinks at 5 Hz. Releasing estop does not clear it.
- `STOP` clears only when estop is released and reset is held.
- Drive every H-bridge pin you already know (`D5` through `D8`, `D10`, `D11`) low in `setup`, so a driver plugged in early cannot spin.

## Upload

```bash
arduino-cli compile --fqbn arduino:avr:uno samples/01_arduino/06_estop_lcd
arduino-cli upload -p /dev/ttyACM0 --fqbn arduino:avr:uno samples/01_arduino/06_estop_lcd
```

## Done when

A press latches `STOP`. Letting go of estop leaves `STOP` on the screen. Reset, with estop released, is the only way back to `ARMED`.

Stop here. Task 07 is the first actuator, a servo.
