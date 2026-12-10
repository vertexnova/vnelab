# ----------------------------------------------------------------------
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
# ----------------------------------------------------------------------

"""A leader that replays joint targets. The real SO-101 leader replaces this."""

from __future__ import annotations

from vertexnova.lab.observation import Action


class ScriptedLeader:
    def __init__(self, actions: list[Action]) -> None:
        if not actions:
            raise ValueError("a leader needs at least one action")
        self.actions = actions
        self.index = 0

    def read_action(self) -> Action:
        action = self.actions[min(self.index, len(self.actions) - 1)]
        self.index += 1
        return action
