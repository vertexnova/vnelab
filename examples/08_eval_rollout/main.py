"""Task 8: ten trials, each tagged ok or with a failure reason."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _boot import install

ROOT = install()

from vertexnova.lab.eval.run import evaluate
from vertexnova.lab.policies.act import GoalPolicy
from vertexnova.lab.hardware import load_hardware
from vertexnova.lab.robots.sim import SimRobot
from vertexnova.lab.tasks.spec import load_task


def run() -> int:
    hardware = load_hardware(ROOT / "configs" / "so101_sim.yaml")
    task = load_task(ROOT / "configs" / "tasks" / "pick_cube.yaml")
    robot = SimRobot(hardware)
    robot.connect()
    goal = {name: 15.0 for name in hardware.joints}
    goal["gripper"] = 70.0
    trials = evaluate(robot, GoalPolicy(goal), task, trials=10, steps=16)
    counts: dict[str, int] = {}
    for trial in trials:
        counts[trial.tag] = counts.get(trial.tag, 0) + 1
        print(f"trial {trial.index} tag={trial.tag} error={trial.error:.3f}")
    print(counts)
    robot.close()
    if counts.get("ok") != 10:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
