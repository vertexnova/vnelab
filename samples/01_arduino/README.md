# 01 Arduino

Electronics and embedded control on an Arduino Uno, from one LED to a small robot: the assembled smart car. Every later robot in vnelab rests on these skills.

- Hardware: Uno, breadboard, the smart car kit, multimeter, bench supply. Host: Mac or DGX Spark.
- Back to Engineering nodes: Electronics Fundamentals, Circuits, Blink an LED, Soldering (https://www.backtoengineering.com/)

## How to work through a task

One folder per task, in order. In each README:

1. Read **What This Sample Shows**: the five ideas, the last one the link to physical AI.
2. Wire it from **Hardware and Wiring**, and do every safety check before power.
3. Build and upload with the one command block, then compare with **Expected Output**.
4. Do **Try It**: predict, change one thing, measure, explain the gap.
5. Read **Key Concepts** last, as the summary of what you just saw.

## Tasks

| Task | Concept | Physical AI |
|---|---|---|
| **Inputs and outputs** | | |
| [`00_blink`](00_blink/README.md) Blink and the toolchain | compile, upload, Ohm's law, LED current on the meter | every robot starts as code you can build, flash, and trust |
| [`01_button`](01_button/README.md) Button | digital input, pull-up, debounce, edge detection | a clean digital signal is the simplest observation |
| [`02_serial_plot`](02_serial_plot/README.md) Serial print and plotter | telemetry, baud rate, Serial Plotter | your first observation stream; every dataset starts as logged telemetry |
| [`03_analog_pot`](03_analog_pot/README.md) Analog pot | ADC, voltage divider, quantization, counts to degrees | a joint sensor is an angle sensor; this is the cheapest one |
| **Signals and time** | | |
| [`04_pwm`](04_pwm/README.md) PWM | duty cycle, frequency, average volts on the meter | PWM is how an action becomes power at a motor |
| [`05_fixed_rate_loop`](05_fixed_rate_loop/README.md) Fixed-rate loop | millis() scheduling without delay(), loop jitter | controllers and policies run at a fixed rate; jitter is noise in time |
| **Safety** | | |
| [`06_estop_lcd`](06_estop_lcd/README.md) Estop and LCD | interrupt, latch, I2C bus, LCD | a robot that learns needs a stop the policy cannot override |
| **Actuators and sensors** | | |
| [`07_servo`](07_servo/README.md) Servo | hobby servo pulses, position loop inside the servo, supply dip | SO-101 joints are smart servos; this is the simple version |
| [`08_dc_motor_hbridge`](08_dc_motor_hbridge/README.md) DC motor and H-bridge | direction, speed, brake vs coast, stall current, flyback, shared ground | torque is current; the motor is where actions meet physics |
| [`09_ultrasonic`](09_ultrasonic/README.md) Ultrasonic range | time of flight, speed of sound, median filter | real sensors are noisy; filtering trades noise for latency |
| **The robot** | | |
| [`10_smart_car`](10_smart_car/README.md) Smart car, in four steps | bring-up, (v, w) drive, obstacle stop, line follow; the car's own pin map | the first whole robot: a remote, a guard no source of motion can skip, and two autonomous modes |

## Concept index

Where each idea is taught first. Use it to look something up again.

| Concept | Where |
|---|---|
| Ohm's law, LED current, series circuit | [00_blink](00_blink/README.md#key-concepts) |
| Pull-up, floating input, debounce, edge vs level | [01_button](01_button/README.md#key-concepts) |
| Baud rate, telemetry line format, port reset | [02_serial_plot](02_serial_plot/README.md#key-concepts) |
| ADC, voltage divider, quantization, two-point calibration, hysteresis | [03_analog_pot](03_analog_pot/README.md#key-concepts) |
| PWM duty and frequency, timers, RC filter | [04_pwm](04_pwm/README.md#key-concepts) |
| Fixed-rate loop, jitter vs drift, `RateLoop` | [05_fixed_rate_loop](05_fixed_rate_loop/README.md#key-concepts) |
| Interrupt, `volatile`, latch, normally closed, I2C | [06_estop_lcd](06_estop_lcd/README.md#key-concepts) |
| Servo pulses, slew limit, separate supplies, decoupling | [07_servo](07_servo/README.md#key-concepts) |
| H-bridge, brake vs release, back-EMF, stall current, flyback | [08_dc_motor_hbridge](08_dc_motor_hbridge/README.md#key-concepts) |
| Time of flight, median filter, no reading means stop | [09_ultrasonic](09_ultrasonic/README.md#key-concepts) |
| Pin map per robot, power path, battery and regulator | [10_smart_car step 1](10_smart_car/step1_bring_up.md#key-concepts) |
| Twist (v, w), mixing, deadband, open-loop drift | [10_smart_car step 2](10_smart_car/step2_drive.md#key-concepts) |
| Stopping distance, guard, deadman, IR remote, state machines | [10_smart_car step 3](10_smart_car/step3_obstacle_stop.md#key-concepts) |
| PID, line position, the first feedback policy | [10_smart_car step 4](10_smart_car/step4_line_follow.md#key-concepts) |

## Setup

Tool install for macOS, Linux (including the DGX Spark), and Windows is in [setup.md](setup.md). Each sketch lives in `samples/01_arduino/<folder>/<folder>.ino`. The folder name and the `.ino` name must match.

Code the sketches share is the [`vnelab` Arduino library](libraries/vnelab/README.md), beside them in `libraries/` (compile with `--library samples/01_arduino/libraries/vnelab`, or point the IDE sketchbook at this folder). A run is logged with `vnelab-log` into the sample's `data/run.csv`, drawn with `vnelab-plot`, and `vnelab-diagnose` (a run, or the port while the board runs) says what looks wrong. Every line follows [docs/telemetry.md](../../docs/telemetry.md); from 06 on it starts with the board clock `t_ms`.

## Pins

One map for every breadboard task, so a later sketch never fights an earlier wire. In code it is `vne::lab::pins` in [`pin_map.h`](libraries/vnelab/src/arduino/pin_map.h), which mirrors this table. Motor A and motor B are two kit motors on the breadboard. The assembled car has its own map, fixed by its shield: see [Car pins](#car-pins).

| Pin | Function | From task |
|---|---|---|
| D2 | Estop button to ground (interrupt 0) | 06 |
| D4 | Button to ground. In 08 it starts the motor cycle | 01 (08) |
| D5 | Motor A enable, PWM | 08 |
| D6 | Motor B enable, PWM | 08 |
| D7, D8 | Motor A direction | 08 |
| D9 | Servo signal | 07 |
| D10, D11 | Motor B direction. D11 is also the PWM test output of 04, on Timer2 | 08 (04) |
| D12, D13 | Ultrasonic trigger, echo | 09 |
| A0 | Potentiometer wiper. In 09, with no pot wired, the green LED through 1k | 03 (09) |
| A1 | Telemetry analog probe: open, or a jumper to GND, 3V3, or 5V. In 04 it is the PWM loopback input from D11. In 07 and 08 the supply divider. In 09 the red LED through 1k | 02 (04, 07, 08, 09) |
| A2 | Status lamp: heartbeat and status patterns ([contract](libraries/vnelab/README.md#status-lamp-contract)), through 220 ohm to 1 kohm; compute the current first | 00 |
| A3 | Reset button to ground | 06 |
| A4, A5 | I2C SDA, SCL for the LCD | 06 |

The Servo library takes Timer1, so D9 and D10 lose `analogWrite`. D10 is only a direction pin here, so nothing breaks.

## Car pins

The ELEGOO Smart Robot Car V3.0 Plus carries its own shield, and the shield fixes the wiring, so `10_smart_car` uses its own map: `vne::lab::car_pins` in [`car_pin_map.h`](libraries/vnelab/src/arduino/car_pin_map.h). Never call the bench `pins::motorPinsBegin()` on the car: it drives D10, which is a line-sensor output there, and two outputs would fight.

| Pin | Function on the car | Shield port |
|---|---|---|
| D0, D1 | Bluetooth module RX, TX. Unplug the module to upload or to log over USB | Bluetooth (UART) |
| D2, D4, D10 | Line sensors left, middle, right | Line Tracking |
| D3 | Pan servo under the ultrasonic | SERVO |
| D5, D6 | ENA (left side), ENB (right side), PWM on Timer0 | L298N_CONTROL |
| D7, D8 | IN1, IN2: left side direction | L298N_CONTROL |
| D9, D11 | IN3, IN4: right side direction | L298N_CONTROL |
| D12 | IR receiver, read on a pin-change interrupt (no timer) | Infrared Sensor |
| D13 | On-board `L` LED: the car's status lamp | - |
| A4, A5 | Ultrasonic echo, trigger | Ultrasonic Sensor |
| A0 to A3 | Free, on the shield's `IO` header | - |

The left and right in the table are ELEGOO's. Which side each channel drives, and which IN pin is forward, depend on how the motor leads were plugged in: on our car channel A drives the right wheels. `10_smart_car` builds its sides from the measured wiring ([step 1](10_smart_car/step1_bring_up.md#what-this-step-shows), item 3).

The pack feeds the L298N and the Uno's `Vin` through the shield's L298N_POWER port. Each L298N channel drives the two motors on one side in parallel.

## Rules for every sketch

- From 06 on, a sketch that does not mean to move a motor still drives the H-bridge pins low in `setup` (`pins::motorPinsBegin()`, or `car_pins::motorPinsBegin()` on the car). A floating input can spin a motor.
- Motors run from the motor pack or the bench supply, never the Uno 5 V pin. Tie the grounds.
- Serial runs at 115200.
- No long `delay()` once a motor is wired. An estop press must act at once.

## Next

Every task here runs on the board alone. The host link (a command line from the Pi, with a timeout) arrives in [`02_raspberry_pi/04_pi_drives_car`](../02_raspberry_pi/04_pi_drives_car/README.md). The Raspberry Pi track starts at [`02_raspberry_pi/00_os_ssh_uv`](../02_raspberry_pi/00_os_ssh_uv/README.md).
