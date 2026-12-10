# 02 Color segmentation

Point OpenCV at the same camera the policy uses and draw a box on the cube. Then shift the cube, the light, and the camera by a small amount. Write down which change breaks the detector and which change breaks the policy.

`detect_red` is that check on a single image: a bounding box, or nothing when the cube is gone. Swap the body of this function for OpenCV when the cameras are clamped.

Done when a script draws a box on the cube in the live view.

## Run

```bash
uv run python samples/03_perception/02_color_segmentation/main.py
```
