# 04 Held-out positions

Add table positions, about ten episodes each. Keep one spot out of the training set. Retrain. Test that spot.

`pick_cube` lists positions A, B, C, and D, and holds out D. `train_positions` and `record_dataset` both drop D. The eval runner from task 03 is how you score the held-out spot.

Done when the policy succeeds on a position that is absent from the manifest.

## Run

```bash
uv run python samples/06_imitation/04_held_out/main.py
```
