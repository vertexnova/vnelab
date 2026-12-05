# 09 Reinforcement learning

Write PPO once by hand, then train in parallel on the DGX Spark with Isaac Lab or mjlab, and bring a sim-trained policy to the real arm.

- Hardware: Mac for small runs, DGX Spark (Isaac Sim 6.2, Isaac Lab 3, mjlab) for parallel training.
- Back to Engineering nodes: GPUs, CUDA Basics, Simulation (Isaac Sim) (https://www.backtoengineering.com/)

## Tasks

One folder per task, in order. Finish a task's Done when line before the next folder.

| Task | Concept | Physical AI |
|---|---|---|
| [`00_rl_basics`](00_rl_basics/README.md) RL basics | Gymnasium, CartPole, random agent, returns | the reward-driven loop |
| [`01_ppo_from_scratch`](01_ppo_from_scratch/README.md) PPO from scratch | one-file PPO on CartPole and Pendulum | know the algorithm before using a library |
| [`02_reach_env`](02_reach_env/README.md) Reach environment | SO-101 reach task in MuJoCo, reward and termination design | tasks are defined by rewards and resets |
| [`03_train_reach`](03_train_reach/README.md) Train reach | PPO on the reach env, learning curves | a policy learned in sim |
| [`04_isaac_lab_setup`](04_isaac_lab_setup/README.md) Isaac Lab setup | Isaac Sim 6.2 and Isaac Lab 3 on the Spark | thousands of parallel robots on one GPU |
| [`05_parallel_training`](05_parallel_training/README.md) Parallel training | Isaac Lab or mjlab, many envs, rsl_rl or skrl | scale is what makes RL practical |
| [`06_domain_randomization`](06_domain_randomization/README.md) Domain randomization | randomized mass, friction, delay, lighting | robust policies survive the real world |
| [`07_sim_to_real`](07_sim_to_real/README.md) Sim to real | deploy the sim policy on the real arm, eval tags | the payoff of sim |
