# ----------------------------------------------------------------------
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
# ----------------------------------------------------------------------

"""Robot adapters. Training code never opens a serial port."""

from vertexnova.lab.robots.sim import SimRobot
from vertexnova.lab.robots.so101 import calibrate_follower_argv, record_argv

__all__ = ["SimRobot", "calibrate_follower_argv", "record_argv"]
