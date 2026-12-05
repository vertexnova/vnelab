# 10 Reach

One task. Both joints move until the fingertip is close to one point in the plane.

## Parts for this task

The two-joint arm from task 07, homed. Measure both links in millimetres and put those lengths in the sketch. The starting guess is 100 mm and 100 mm.

## Behavior to write

Folder `10_reach`.

- Home both joints first.
- Goal point: x = 50 mm, y = 130 mm, shoulder at the origin, zero at the home switch.
- Solve the two-link arm. The elbow angle is relative to the first link, the same model as `planar_fingertip` in `src/vertexnova/lab/kinematics.py`.
- Drive both joints with the speed cap from task 04.
- LCD `REACH` when the fingertip is inside 8 mm.
- LCD `UNREACH` when the point does not fit the two links.
- For 100 mm links that goal is about 23 degrees and 92 degrees. If your links differ, trust the solver, not those two numbers.

## Done when

The LCD reads `REACH` for that point. Change the point to something far outside the links and the LCD reads `UNREACH`.

Stop here.
