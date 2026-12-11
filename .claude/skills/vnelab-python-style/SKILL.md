---
name: vnelab-python-style
description: >
  Python conventions for vnelab. Use when writing or reviewing Python under
  src/, tests/, or a samples/**/main.py: naming with units, frozen dataclasses,
  Protocols, lazy hardware imports, honest checks, and the ruff, mypy, pytest
  gate.
---

# vnelab Python style

Full text: `CODING_GUIDELINES.md` section 2. This is the checklist to apply while editing.

## Before you write

- Is there already a function in `src/vertexnova/lab/` that does this? Reuse it. Check `hardware.py`, `diagnostics.py` (`check_run`), `telemetry.py` (`Run`), `safety/limits.py`, `robots/base.py` first.
- Is this code needed by a second sample? If not, keep it in the sample's `main.py`.

## Checklist

1. Module starts with the copyright banner (`#` form, after any shebang; copy it from a neighbour, `CODING_GUIDELINES.md` section 6), then a one-line docstring and `from __future__ import annotations`. `tests/test_copyright.py` checks it.
2. PEP 8 names. The unit is in the name: `supply_v`, `resistor_ohms`, `episode_s`, `angle_rad`.
3. Data is a `@dataclass(frozen=True)`. Interfaces are a `Protocol` (see `Robot`).
4. Every signature is typed. `X | None`, not `Optional[X]`.
5. `ValueError` for bad input, `RuntimeError` for bad state, `KeyError` for an unknown name. No bare `except`.
6. Library code does not `print`: it returns values and logs with `logger = logging.getLogger(__name__)` (stdlib `logging`, never configured in a module). A command calls `setup_logging()` from `vertexnova.lab.log`, prints its result to stdout, and logs progress and errors (stderr). Samples print.
7. Hardware imports (`serial`, cameras) are lazy, behind the `hardware` extra, with `TYPE_CHECKING` for types.
8. A comment says why. No narration of what the line does.

## Honest checks

A check that runs on hard-coded numbers verifies a model. Say so in the docstring, the printed output, and the README. If a value should come from the user's build (resistor, supply voltage), read it from `configs/*.yaml` or an argument, not a literal.

## Tests

- New behavior in `src/` gets a test in `tests/`. A bug fix gets a test that fails without it.
- Test the boundaries (149 vs 150 ohm), not only the middle.
- No hardware in tests. A `main.py` that runs without hardware goes in `SAMPLES` in `tests/test_lab.py`.

## Gate

```bash
python3 scripts/formatter.py --python   # fix formatting and import order
scripts/test.sh                          # ruff check, ruff format --check, mypy, pytest
```

Do not add a blanket `noqa` or `type: ignore`. Fix the cause, or change the rule in `pyproject.toml` with a reason.
