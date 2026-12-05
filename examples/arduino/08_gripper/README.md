# 08 Gripper

One task. The kit servo closes only when the ultrasonic sees something close.

## Parts for this task

- Kit servo, signal on `D9`. Power the servo from 5 V that is not the Uno pin. Tie the grounds.
- Kit ultrasonic, trigger `D12`, echo `D13`

The arm motors stay released in this sketch.

## Behavior to write

Folder `08_gripper`.

- Servo holds an open angle, about 40 degrees.
- Range above 12 cm: stay open, LCD `FAR`.
- Range at or under 12 cm: hold a close angle, about 110 degrees.
- If the range is still under 12 cm after half a second, LCD `GRASP`.
- Estop opens the servo.

The servo has no angle wire. The ultrasonic reading is the grasp check.

## Done when

A hand in front of the sensor closes the gripper, and taking the hand away opens it.

Stop here.
