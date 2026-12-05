# 12 Closed-loop joint

One task. Motor A, the shoulder, turns until the pot reads 90 degrees, then the H-bridge brakes.

## Parts for this task

Couple the task 03 pot to the task 08 motor shaft so the motor turns the wiper. Print the coupler: it is your first Onshape part. Keep estop wired.

## Behavior to write

Folder `12_closed_loop_joint`.

- Target is 90 degrees.
- Error inside 2 degrees: brake.
- Outside that band: PWM from 80 to 150, larger error closer to 150. Do not use 255.
- Positive error drives one direction. Negative error drives the other.
- Estop releases the driver immediately.

If the joint runs away from 90, swap the two motor wires and try again.

## Done when

The joint stops near 90. Estop lets you turn the shaft by hand. Reset lets it return to 90.

Stop here.
