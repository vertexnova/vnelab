# ----------------------------------------------------------------------
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
# ----------------------------------------------------------------------

"""06_imitation/02_train_act: pin the ACT train command. Training itself runs on a GPU, not in this file."""

from __future__ import annotations

from vertexnova.lab.policies.act import train_argv


def run() -> int:
    argv = train_argv("vertexnova/pick-cube", "outputs/train/act")
    print(" ".join(argv))
    if argv[0] != "lerobot-train" or "--policy.type=act" not in argv:
        return 1
    if "--policy.device=cuda" not in argv:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
