# 03 SO-101 hardware

Bolt the base, set the horns, route the cables, and confirm the kit supply under load. Plug in one servo at a time and set IDs. Write the port, the ID, and the measured voltage into `configs/so101.yaml`.

`python3 examples/03_so101_hardware/main.py` runs diagnostics on that file and on `configs/so101_sim.yaml`. The simulator must pass. The real file fails until the ports and the calibration directory are on this machine. That failure is the checklist, not a broken example.

Done when every joint has moved once and your note lists ID, port, and supply voltage under load.
