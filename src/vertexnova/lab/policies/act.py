# ----------------------------------------------------------------------
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
# ----------------------------------------------------------------------

"""ACT training is pinned here. GoalPolicy is the stand-in used by local eval."""

from __future__ import annotations

from vertexnova.lab.observation import Action, Observation


class GoalPolicy:
    """Sends a fixed joint target. The sim arm converges; a real policy replaces this."""

    def __init__(self, goal: dict[str, float]) -> None:
        self.goal = dict(goal)

    def act(self, obs: Observation) -> Action:
        del obs
        return Action(joints=dict(self.goal))


def train_argv(dataset_repo: str, output_dir: str, device: str = "cuda", policy: str = "act") -> list[str]:
    return [
        "lerobot-train",
        f"--dataset.repo_id={dataset_repo}",
        f"--policy.type={policy}",
        f"--policy.device={device}",
        f"--output_dir={output_dir}",
    ]
