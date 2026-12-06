# 04 Calibrate

Calibrate the follower. The leader gets the same treatment in `06_teleop/01_calibrate_leader`. Move every joint to the middle of its range first, then through the safe range. Back up `~/.cache/huggingface/lerobot/calibration`.

On the arm the printed `lerobot-calibrate` lines are the commands, with ports and ids taken from the hardware file. This example also writes a lab calibration JSON per arm id to `samples/05_follower/04_calibrate/out/`. Diagnostics only checks that `calibration_dir` exists; it does not read these files.

Done when the follower's readings match its real pose at the middle and both ends of every joint, and you can recalibrate from your own note.

## Run

```bash
uv run python samples/05_follower/04_calibrate/main.py
```
