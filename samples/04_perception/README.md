# 04 Perception

Cameras as measuring instruments. The pinhole model is familiar from graphics; calibration, pose, and frames are where robotics adds to it.

- Hardware: Pi camera or USB webcam, printed checkerboard and ArUco markers, OpenCV. Mac or Pi.
- Back to Engineering nodes: Computer Vision, Tensors (https://www.backtoengineering.com/)

## Tasks

One folder per task, in order. Finish a task's Done when line before the next folder.

| Task | Concept | Physical AI |
|---|---|---|
| [`00_pinhole_projection`](00_pinhole_projection/README.md) Pinhole projection | intrinsics by hand vs cv2.projectPoints | the camera model under every vision policy |
| [`01_intrinsics_calibration`](01_intrinsics_calibration/README.md) Calibrate intrinsics | checkerboard, reprojection error, undistort | measured cameras, not assumed ones |
| [`02_color_segmentation`](02_color_segmentation/README.md) Color segmentation | HSV threshold, contours, a box on the red cube | a hand-made detector, the baseline for learned ones |
| [`03_aruco_pose`](03_aruco_pose/README.md) ArUco pose | solvePnP, 6-DOF marker pose, axes drawn on the image | object pose for scripted grasps and for checking learned ones |
| [`04_pixel_to_robot`](04_pixel_to_robot/README.md) Pixel to robot frame | homography to the table plane, extrinsics, frames | perception is only useful in the robot's frame |
| [`05_depth`](05_depth/README.md) Depth | ToF or stereo depth, point cloud in Rerun | 3D observations |
| [`06_learned_detector`](06_learned_detector/README.md) Learned detector | pretrained detector, latency vs accuracy on Pi and Mac | learned perception and what it costs in compute |
