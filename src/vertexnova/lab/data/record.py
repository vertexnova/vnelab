# ----------------------------------------------------------------------
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
# ----------------------------------------------------------------------

"""Record episodes and write a manifest the trainer can pin to the hardware."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from vertexnova.lab.hardware import Hardware
from vertexnova.lab.robots.sim import SimRobot
from vertexnova.lab.safety.limits import clamp_action
from vertexnova.lab.tasks.spec import Task, train_positions
from vertexnova.lab.teleop.leader import ScriptedLeader


@dataclass(frozen=True)
class Episode:
    position: str
    steps: int
    final_joints: dict[str, float]


@dataclass(frozen=True)
class Manifest:
    hardware: str
    hardware_fingerprint: str
    task: str
    sentence: str
    episodes: tuple[Episode, ...]
    positions: tuple[str, ...]
    held_out_positions: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "hardware": self.hardware,
            "hardware_fingerprint": self.hardware_fingerprint,
            "task": self.task,
            "sentence": self.sentence,
            "episode_count": len(self.episodes),
            "positions": list(self.positions),
            "held_out_positions": list(self.held_out_positions),
            "episodes": [
                {
                    "position": episode.position,
                    "steps": episode.steps,
                    "final_joints": episode.final_joints,
                }
                for episode in self.episodes
            ],
        }


def record_dataset(
    robot: SimRobot,
    leader: ScriptedLeader,
    task: Task,
    steps_per_episode: int,
    episodes_per_position: int = 1,
) -> Manifest:
    """Drive the sim (or a robot with the same write/read calls) and keep training spots only."""

    if steps_per_episode < 1:
        raise ValueError("an episode needs at least one step")
    positions = train_positions(task)
    if not positions:
        raise ValueError(f"task {task.name} has no training positions")
    episodes: list[Episode] = []
    for position in positions:
        for _ in range(episodes_per_position):
            robot.reset()
            leader.index = 0
            for _step in range(steps_per_episode):
                action, _limited = clamp_action(leader.read_action(), robot.hardware)
                robot.write(action)
            episodes.append(
                Episode(
                    position=position,
                    steps=steps_per_episode,
                    final_joints=dict(robot.read().joints),
                )
            )
    return Manifest(
        hardware=robot.hardware.name,
        hardware_fingerprint=robot.hardware.fingerprint(),
        task=task.name,
        sentence=task.sentence,
        episodes=tuple(episodes),
        positions=positions,
        held_out_positions=task.held_out_positions,
    )


def write_manifest(path: str | Path, manifest: Manifest) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(manifest.to_dict(), indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return target


def hardware_fingerprint(hardware: Hardware) -> str:
    return hardware.fingerprint()
