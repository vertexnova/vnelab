# 08 DC motor and H-bridge

One task. One car-kit motor runs forward, brake, and reverse from the kit pack. The Uno 5 V pin does not feed that pack.

## Parts for this task

Keep the estop, reset, lamp, and LCD from task 06. Add:

- One DC gear motor from the car kit
- The kit H-bridge
- The kit motor pack

## Wire

- Motor pack to the H-bridge motor screws.
- H-bridge ground tied to the Uno ground. Leave the H-bridge 5 V pin off the Uno if the module jumper is installed.
- Motor A: enable `D5`, direction `D7` and `D8`.
- Motor B (`D6`, `D10`, `D11`) stays off.

## Behavior to write

Folder `08_dc_motor_hbridge`. Cycle about every 1.5 seconds: forward, brake, reverse, brake. Estop from task 06 still latches, and while it is latched the driver is released so you can turn the shaft by hand. Brake is both direction pins high. Release is both direction pins low and enable 0.

Do not use `delay` for the whole cycle. An estop press during `delay` would wait until the delay ends.

## Done when

The shaft reverses on the kit pack. A meter on the Uno 5 V pin stays near 5 V while the motor runs. Estop makes the shaft free.

Stop here.
