# 07 Imitation learning

Record demonstrations with LeRobot, train policies on the DGX Spark, and evaluate them honestly on held-out conditions.

- Hardware: SO-101 leader + follower, cameras. Training: DGX Spark.
- Back to Engineering nodes: SO-101 Arm, Neural Networks (https://www.backtoengineering.com/)

## Tasks

One folder per task, in order. Finish a task's Done when line before the next folder.

| Task | Concept | Physical AI |
|---|---|---|
| [`00_record_dataset`](00_record_dataset/README.md) Record dataset | LeRobot record, manifest pinned to the hardware | demonstrations become training data |
| [`01_inspect_dataset`](01_inspect_dataset/README.md) Inspect dataset | replay, joint plots, find and drop bad episodes | look at your data before you train on it |
| [`02_train_act`](02_train_act/README.md) Train ACT | ACT on the Spark, inputs and outputs named | a learned policy from your own demonstrations |
| [`03_eval_rollouts`](03_eval_rollouts/README.md) Eval rollouts | tagged trials: ok, estop, camera_moved, limit, policy_miss | measure success, and name every failure |
| [`04_held_out`](04_held_out/README.md) Held-out positions | positions kept out of training, scored after | generalization, not memorization |
| [`05_diffusion_vs_act`](05_diffusion_vs_act/README.md) Diffusion Policy vs ACT | same data, two policies, success and smoothness compared | the policy class matters |
| [`06_second_task`](06_second_task/README.md) Second task | a new task file through the same recorder and eval | the lab scales to new tasks without new code |
