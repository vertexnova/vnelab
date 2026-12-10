# ----------------------------------------------------------------------
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
# ----------------------------------------------------------------------

"""LeRobot command lines built only from the hardware and the task.

The lab does not reimplement the SO-101 driver. These argv lists are the
single place that names ports, arm ids, and cameras.
"""

from __future__ import annotations

from vertexnova.lab.hardware import Hardware
from vertexnova.lab.tasks.spec import Task


def calibrate_follower_argv(hardware: Hardware) -> list[str]:
    return [
        "lerobot-calibrate",
        "--robot.type=so101_follower",
        f"--robot.port={hardware.follower_port}",
        f"--robot.id={hardware.follower_id}",
    ]


def calibrate_leader_argv(hardware: Hardware) -> list[str]:
    return [
        "lerobot-calibrate",
        "--teleop.type=so101_leader",
        f"--teleop.port={hardware.leader_port}",
        f"--teleop.id={hardware.leader_id}",
    ]


def record_argv(hardware: Hardware, task: Task, repo_id: str, num_episodes: int) -> list[str]:
    cameras = ", ".join(
        (
            f"{name}: {{type: opencv, index_or_path: {camera.index}, "
            f"width: {camera.width}, height: {camera.height}, fps: {camera.fps}}}"
        )
        for name, camera in hardware.cameras.items()
    )
    return [
        "lerobot-record",
        "--robot.type=so101_follower",
        f"--robot.port={hardware.follower_port}",
        f"--robot.id={hardware.follower_id}",
        f"--robot.cameras={{{cameras}}}",
        "--teleop.type=so101_leader",
        f"--teleop.port={hardware.leader_port}",
        f"--teleop.id={hardware.leader_id}",
        "--display_data=true",
        f"--dataset.repo_id={repo_id}",
        f"--dataset.num_episodes={num_episodes}",
        f"--dataset.single_task={task.sentence}",
        f"--dataset.episode_time_s={task.episode_s}",
        f"--dataset.reset_time_s={task.reset_s}",
    ]
