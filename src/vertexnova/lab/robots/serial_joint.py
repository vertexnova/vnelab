# ----------------------------------------------------------------------
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
# ----------------------------------------------------------------------

"""One servo on a serial port. The simulator and the Arduino share this command."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import serial


def format_joint_command(name: str, value: float) -> bytes:
    return f"{name} {value:.2f}\n".encode("ascii")


class SerialJoint:
    """Talks to a sketch that accepts ``name value`` lines and replies with the position."""

    def __init__(self, port: str, joint: str, baud: int = 115200) -> None:
        self.port = port
        self.joint = joint
        self.baud = baud
        self._serial: serial.Serial | None = None

    def connect(self) -> None:
        try:
            import serial
        except ImportError as exc:
            raise ImportError("install vnelab[hardware] to open a serial joint") from exc
        self._serial = serial.Serial(self.port, self.baud, timeout=1)

    def write_position(self, value: float) -> None:
        if self._serial is None:
            raise RuntimeError("connect the serial joint before writing")
        self._serial.write(format_joint_command(self.joint, value))

    def read_position(self) -> float:
        if self._serial is None:
            raise RuntimeError("connect the serial joint before reading")
        line = self._serial.readline().decode("ascii").strip()
        return float(line)

    def close(self) -> None:
        if self._serial is not None:
            self._serial.close()
            self._serial = None
