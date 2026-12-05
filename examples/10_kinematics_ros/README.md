# 10 Kinematics and joint state

Measure the real link lengths with a ruler and put them in `link_lengths_m` on the hardware file. Move one joint a known angle and compare the fingertip with `planar_fingertip`.

`joint_state_message` is the body a ROS 2 publisher sends. A second program can print those angles while you move the leader. The arm driver stays the lab robot adapter.

Done when you can point at a joint angle and at the fingertip, and a second program prints the angles live.
