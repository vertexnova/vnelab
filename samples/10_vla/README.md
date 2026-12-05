# 10 Vision-language-action models

Foundation models for robots: one policy, many tasks, chosen by a sentence. Fine-tune on your own SO-101 data.

- Hardware: DGX Spark for fine-tuning and inference, SO-101 + cameras.
- Back to Engineering nodes: VLA Models, LLMs (https://www.backtoengineering.com/)

## Tasks

One folder per task, in order. Finish a task's Done when line before the next folder.

| Task | Concept | Physical AI |
|---|---|---|
| [`00_vla_concepts`](00_vla_concepts/README.md) VLA concepts | read RT-2, OpenVLA, pi0, GR00T; run one pretrained model | how language becomes action |
| [`01_language_dataset`](01_language_dataset/README.md) Language dataset | episodes recorded with task sentences | data that names the task |
| [`02_finetune_smolvla`](02_finetune_smolvla/README.md) Fine-tune SmolVLA | LeRobot SmolVLA on your dataset | a small VLA on your own robot |
| [`03_finetune_large_vla`](03_finetune_large_vla/README.md) Fine-tune a larger VLA | pi0 or GR00T on the Spark | bigger priors, same data |
| [`04_eval_by_sentence`](04_eval_by_sentence/README.md) Eval by sentence | two tasks chosen by sentence, tagged trials | one policy, many tasks |
