# 03 Eval rollouts

Run ten autonomous trials at the trained spot. Keep one hand on power. After each miss, write the physical cause: slip, camera nudge, bad grasp, joint at the stop, light change, or brownout.

The evaluator stores that cause as a tag: `ok`, `estop`, `camera_moved`, `limit`, or `policy_miss`. This example runs a goal policy on the simulator, which should finish 10 of 10.

Done when the real arm completes the pick on its own more than half the time. Record 10 to 20 episodes of whatever stage still fails, then train once more.

## Run

```bash
uv run python samples/06_imitation/03_eval_rollouts/main.py
```
