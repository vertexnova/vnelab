"""Policies. ACT is the first one. The eval runner does not import LeRobot."""

from vertexnova.lab.policies.act import GoalPolicy, train_argv

__all__ = ["GoalPolicy", "train_argv"]
