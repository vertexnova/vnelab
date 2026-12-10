# ----------------------------------------------------------------------
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
# ----------------------------------------------------------------------

"""Run a policy on a robot and tag why a trial failed."""

from __future__ import annotations

from dataclasses import dataclass

from vertexnova.lab.policies.act import GoalPolicy
from vertexnova.lab.robots.sim import SimRobot
from vertexnova.lab.safety.limits import Estop, clamp_action
from vertexnova.lab.tasks.spec import Task

TAGS = ("ok", "estop", "camera_moved", "limit", "policy_miss")


@dataclass(frozen=True)
class Trial:
    index: int
    success: bool
    tag: str
    error: float


def evaluate(
    robot: SimRobot,
    policy: GoalPolicy,
    task: Task,
    trials: int,
    steps: int = 20,
    tolerance: float = 0.5,
    estop: Estop | None = None,
    start: dict[str, float] | None = None,
) -> list[Trial]:
    if trials < 1 or steps < 1:
        raise ValueError("trials and steps must be positive")
    stop = estop or robot.estop
    results: list[Trial] = []
    for index in range(trials):
        robot.reset(start)
        limited = False
        camera_moved = False
        for _step in range(steps):
            obs = robot.read()
            missing = [name for name in task.cameras if name not in obs.images]
            camera_moved = camera_moved or bool(missing)
            if stop.tripped:
                break
            action = policy.act(obs)
            clamped, hit = clamp_action(action, robot.hardware)
            limited = limited or hit
            robot.write(clamped)
        obs = robot.read()
        error = _error(obs.joints, policy.goal)
        success = error <= tolerance and not stop.tripped and not camera_moved
        tag = _tag(success, stop.tripped, camera_moved, limited)
        results.append(Trial(index=index, success=success, tag=tag, error=error))
    return results


def _error(joints: dict[str, float], goal: dict[str, float]) -> float:
    return max(abs(joints[name] - target) for name, target in goal.items())


def _tag(success: bool, estop: bool, camera_moved: bool, limited: bool) -> str:
    if estop:
        return "estop"
    if camera_moved:
        return "camera_moved"
    if success:
        return "ok"
    if limited:
        return "limit"
    return "policy_miss"
