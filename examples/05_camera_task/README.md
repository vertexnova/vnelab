# 05 Camera task

Clamp two cameras, one overhead or in front and one at the wrist. Pick one cube and one bin. Practice the grasp ten times with no recording. From the images alone you should see the cube and the gripper.

`configs/tasks/pick_cube.yaml` names those cameras. Diagnostics refuses the task when a name is missing from the hardware.

Done when 8 of 10 teleop attempts succeed and a tap on the table does not shift the mounts.
