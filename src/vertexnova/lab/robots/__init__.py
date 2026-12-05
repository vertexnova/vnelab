"""Robot adapters. Training code never opens a serial port."""

from vertexnova.lab.robots.sim import SimRobot
from vertexnova.lab.robots.so101 import calibrate_follower_argv, record_argv

__all__ = ["SimRobot", "calibrate_follower_argv", "record_argv"]
