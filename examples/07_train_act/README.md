# 07 Train ACT

Train ACT for about five epochs on a machine with an NVIDIA GPU. The Raspberry Pi can run the arm. It does not train the policy.

`train_argv` is the lab's copy of that command: dataset repo, policy type `act`, device, and output directory. Change the device here when you rent a GPU, not inside a one-off shell line.

Done when training finishes and you can name the inputs (camera images, joint angles) and the outputs (next joint targets).
