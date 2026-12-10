# 06 Second task

A new object or a new bin is `configs/tasks/pick_cube_v2.yaml`. Recording, training, and eval stay the functions from the earlier tasks. The hardware file changes only when the cameras, ports, or joint limits change.

Fill in the one-page operator note in `hardware/so101_operator.md`: ports, IDs, supply voltage, dataset name, success counts, and the calibration backup path.

Done when someone else could power the arm and find the dataset from that page.

## Run

```bash
uv run python samples/06_imitation/06_second_task/main.py
```
