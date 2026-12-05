# 04 Calibrate and teleoperate

Calibrate the follower, then the leader. Move every joint to the middle of its range first, then through the safe range. Back up `~/.cache/huggingface/lerobot/calibration`.

On the arm the printed `lerobot-calibrate` lines are the commands, with ports and ids taken from the hardware file. This example also writes a lab calibration JSON per arm id so diagnostics can find it later.

Done when the follower copies the leader, and you can recalibrate from your own note.
