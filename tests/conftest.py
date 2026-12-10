# ----------------------------------------------------------------------
# Copyright (c) 2026 Ajeet Singh Yadav. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License")
#
# Author:    Ajeet Singh Yadav
# Created:   December 2026
# ----------------------------------------------------------------------

"""Shared test setup: every test starts with the vertexnova logger as a library leaves it, unconfigured."""

from __future__ import annotations

import logging
from collections.abc import Iterator

import pytest


@pytest.fixture(autouse=True)
def _unconfigured_logger() -> Iterator[None]:
    """Undo a command's setup_logging(), so a later test sees records through caplog, not a stale stderr."""

    yield
    logger = logging.getLogger("vertexnova")
    for handler in list(logger.handlers):
        logger.removeHandler(handler)
        handler.close()
    logger.setLevel(logging.NOTSET)
    logger.propagate = True
