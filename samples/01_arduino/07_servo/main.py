"""01_arduino/07_servo: one joint moves to a target inside its measured limits."""

from __future__ import annotations

from pathlib import Path

from vertexnova.lab.hardware import load_hardware
from vertexnova.lab.observation import Action
from vertexnova.lab.robots.serial_joint import format_joint_command
from vertexnova.lab.robots.sim import SimRobot
from vertexnova.lab.safety.limits import clamp_action

ROOT = Path(__file__).resolve().parents[3]


def run() -> int:
    hardware = load_hardware(ROOT / "configs" / "servo.yaml")
    robot = SimRobot(hardware)
    robot.connect()
    robot.reset({"joint": 0.0})
    command = format_joint_command("joint", 90.0)
    action, limited = clamp_action(Action(joints={"joint": 90.0}), hardware)
    for _ in range(12):
        robot.write(action)
    position = robot.read().joints["joint"]
    print(command.decode("ascii").rstrip())
    print(f"position={position:.2f} limited={limited}")
    robot.close()
    if limited or abs(position - 90.0) > 0.5:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
