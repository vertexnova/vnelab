"""01_arduino/02_serial_plot: log the Uno's telemetry to a CSV.

    uv run --extra hardware python samples/01_arduino/02_serial_plot/log_serial.py <port> --seconds 20 --out run.csv

The logger was born here and now lives in the package as `vertexnova.lab.serial_log` (the `vnelab-log`
command), because 03 uses it too. This file keeps the commands in this README working.
"""

from __future__ import annotations

from vertexnova.lab.serial_log import main

if __name__ == "__main__":
    raise SystemExit(main())
