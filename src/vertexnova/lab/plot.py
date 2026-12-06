"""Plot logged telemetry: one panel per channel on a shared time axis. matplotlib is the `plot` extra."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path

MIN_SPAN = 1.0  # A panel shows at least this much range, so a flat channel does not fill it with its own noise.


def plot_channels(
    times_s: Sequence[float],
    rows: Sequence[Mapping[str, float]],
    title: str,
    save: Path | None = None,
    show: bool = False,
) -> None:
    """Draw every channel in `rows` against `times_s`. Write a PNG to `save`, open a window if `show`, or both.

    Raises ImportError when matplotlib is not installed (`uv sync --extra plot`), and ValueError with no rows.
    """

    if not rows:
        raise ValueError("no rows to plot")
    import matplotlib

    if not show:
        matplotlib.use("Agg")  # Draw to a file without opening a window.
    import matplotlib.pyplot as plt

    labels = list(rows[0])
    figure, grid = plt.subplots(len(labels), 1, sharex=True, squeeze=False, figsize=(8, 1.6 * len(labels) + 0.8))
    axes = list(grid[:, 0])
    for axis, label in zip(axes, labels, strict=True):
        values = [row[label] for row in rows]
        axis.plot(times_s, values, linewidth=1.2)
        low, high = min(values), max(values)
        if high - low < MIN_SPAN:
            middle = (low + high) / 2
            axis.set_ylim(middle - MIN_SPAN / 2, middle + MIN_SPAN / 2)
        axis.set_ylabel(label)
        axis.grid(True, alpha=0.3)
    axes[-1].set_xlabel("host time (s)")
    figure.suptitle(title)
    figure.tight_layout()
    if save is not None:
        figure.savefig(save, dpi=120)
    if show:
        plt.show()
    plt.close(figure)
