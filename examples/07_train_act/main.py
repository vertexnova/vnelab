"""Task 7: pin the ACT train command. Training itself runs on a GPU, not in this file."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _boot import install

install()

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
