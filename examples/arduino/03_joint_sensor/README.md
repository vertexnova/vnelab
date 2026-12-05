# 03 Joint sensor

One task. The shoulder potentiometer becomes a joint angle on the LCD. The motor stays released.

## Parts for this task

- One 10k potentiometer
- The LCD and estop from the earlier tasks

## Wire

Outer legs to the red rail and the blue rail. Wiper to `A0`. Turn the pot by hand. Do not couple it to the motor yet.

## Behavior to write

Folder `03_joint_sensor`.

- Read `A0` a few times and average.
- Volts are the count times `5 / 1023`.
- Degrees are the count times `180 / 1023`.
- Keep the last shown angle until the new reading moves by at least 2 degrees.
- LCD line 1 is volts. Line 2 is degrees, or `STOP` while estop is latched.
- H-bridge pins stay released.

## Done when

Turning the pot moves the angle from about 0 to about 180. A still pot stays on one number.

Stop here.
