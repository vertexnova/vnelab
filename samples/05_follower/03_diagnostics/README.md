# 03 Diagnostics

The follower is assembled (task 02) and every servo has its ID (task 01). Confirm the kit supply under load. Write the port, the ID, and the measured voltage into `configs/so101.yaml`.

`main.py` runs diagnostics on that file and on `configs/so101_sim.yaml`. The simulator must pass. The real file fails until the ports and the calibration directory are on this machine. That failure is the checklist, not a broken example.

Done when every joint has moved once and your note lists ID, port, and supply voltage under load.

## Run

```bash
uv run python samples/05_follower/03_diagnostics/main.py
```
