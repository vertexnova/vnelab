# 00 Record dataset

Record five throwaway episodes, watch them, and delete the bad ones. Then record 50 clean episodes at one or two fixed spots. Same grasp, same light, same approach.

On the hardware, the printed `lerobot-record` line is the command. Locally, `record_dataset` writes a manifest and keeps held-out position D out of the training positions. A later task reuses this function.

Done when the cube is visible in every replay and the motion looks the same from episode to episode.

## Run

```bash
uv run python samples/06_imitation/00_record_dataset/main.py
```
