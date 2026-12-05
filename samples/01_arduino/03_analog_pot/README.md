# 03 Analog pot

One task. A potentiometer becomes a joint angle on the Serial Plotter. No motor is wired yet.

## Parts for this task

- One 10k potentiometer
- The breadboard and lamp from task 00

## Wire

Outer legs to the red rail and the blue rail. Wiper to `A0`. Turn the pot by hand. Do not couple it to the motor yet.

## Behavior to write

Folder `03_analog_pot`.

- Read `A0` a few times and average.
- Volts are the count times `5 / 1023`.
- Degrees are the count times `180 / 1023`.
- Keep the last shown angle until the new reading moves by at least 2 degrees.
- Print volts and degrees on one serial line, the way task 02 prints, and watch both in the Serial Plotter.

## Done when

Turning the pot moves the angle from about 0 to about 180. A still pot stays on one number.

Stop here.
