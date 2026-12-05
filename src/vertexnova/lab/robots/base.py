"""The calls every robot adapter implements."""

from typing import Protocol

from vertexnova.lab.observation import Action, Observation


class Robot(Protocol):
    def connect(self) -> None:
        """Open the port or start the simulator."""

    def read(self) -> Observation:
        """Cameras and joint positions."""

    def write(self, action: Action) -> None:
        """Joint targets already clamped by the caller."""

    def close(self) -> None:
        """Release the port."""
