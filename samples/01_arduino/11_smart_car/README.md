# 11 Smart car

Not started. The full README (what it shows, hardware, build and run, expected output, Try It) is written when this sample starts.

- Concept: both L298N channels as the left and right wheels, a (v, w) command to two wheel duties, the 09 ultrasonic band as an obstacle stop, the 06 estop, wheels up before the floor.
- Physical AI: the first whole robot, sensing, deciding, and acting in one loop; v and w are the action space a policy outputs, and the stop is the layer no policy can override.
