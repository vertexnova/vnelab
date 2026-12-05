# 00 Uno and breadboard

One task. The board blinks an LED on the breadboard. Do not wire a motor.

## What you are proving

The Spark can compile a sketch, the USB cable can upload it, and a breadboard circuit can light an LED without a short.

## Tools on this machine

This DGX Spark is ARM64. Arduino IDE 2 is published for Linux x86-64 only, so the windowed IDE does not install here. `arduino-cli` 1.6.0 is installed in `~/.local/bin`, and the AVR core `arduino:avr` 1.8.8 is installed. That is the compiler and the uploader.

The Uno is already visible:

```text
/dev/ttyACM0    Arduino UNO    arduino:avr:uno
```

The port is owned by group `dialout`. This user is not in that group yet, so upload will say permission denied until you run:

```bash
sudo usermod -aG dialout $USER
```

Log out and back in after that. Unplug and plug the USB cable once.

Use a data USB cable. A charge-only cable powers the board and never shows a port.

## Parts for this task

- Arduino Uno
- Breadboard
- One LED
- One 220 ohm or 330 ohm resistor
- Jumpers

Leave the motors, the H-bridge, the LCD, and the arm in the box.

## Wire

1. Uno `5V` to the breadboard red rail. Uno `GND` to the blue rail.
2. Meter the rails before the LED. You want about 5 V, and the red rail must not be tied to the blue rail.
3. LED long leg (anode) in its own row. Short leg (cathode) in the next row.
4. Resistor from the short-leg row to the blue rail.
5. Jumper from Uno `A2` to the long-leg row.

`A2` is the status lamp in every later sketch, so this LED stays.

## Sketch

Create `examples/arduino/00_uno_breadboard/00_uno_breadboard.ino` and type this. The onboard LED is pin 13. The breadboard LED is `A2`.

```cpp
const int kLampPin = A2;

void setup() {
  pinMode(LED_BUILTIN, OUTPUT);
  pinMode(kLampPin, OUTPUT);
}

void loop() {
  digitalWrite(LED_BUILTIN, HIGH);
  digitalWrite(kLampPin, HIGH);
  delay(500);
  digitalWrite(LED_BUILTIN, LOW);
  digitalWrite(kLampPin, LOW);
  delay(500);
}
```

From the repo root:

```bash
arduino-cli compile --fqbn arduino:avr:uno examples/arduino/00_uno_breadboard
arduino-cli upload -p /dev/ttyACM0 --fqbn arduino:avr:uno examples/arduino/00_uno_breadboard
```

## Done when

The onboard LED and the breadboard LED blink together, about twice a second. Pulling the resistor out makes the breadboard LED go dark, and the onboard LED keeps blinking. Put the resistor back.

Stop here. Task 01 adds the estop button and the LCD.
