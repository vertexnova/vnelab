# ----------------------------------------------------------------------
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
# ----------------------------------------------------------------------

"""One task file describes the sentence, the cameras, and the table positions."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml


@dataclass(frozen=True)
class Task:
    name: str
    sentence: str
    episode_s: float
    reset_s: float
    cameras: tuple[str, ...]
    success: str
    positions: tuple[str, ...]
    held_out_positions: tuple[str, ...]


def load_task(path: str | Path) -> Task:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path} did not contain a task mapping")
    return Task(
        name=str(data["name"]),
        sentence=str(data["sentence"]),
        episode_s=float(data["episode_s"]),
        reset_s=float(data["reset_s"]),
        cameras=tuple(str(name) for name in data.get("cameras") or ()),
        success=str(data.get("success", "")),
        positions=tuple(str(name) for name in data.get("positions") or ()),
        held_out_positions=tuple(str(name) for name in data.get("held_out_positions") or ()),
    )


def train_positions(task: Task) -> tuple[str, ...]:
    held = set(task.held_out_positions)
    return tuple(position for position in task.positions if position not in held)
