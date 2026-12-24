"""A job module's configuration (its table and bucket names, read from the environment at import) pointed at a suite's
own resources for the time of a test."""
from __future__ import annotations

from collections.abc import Generator
from contextlib import ExitStack, contextmanager
from typing import Any
from unittest.mock import patch


@contextmanager
def patched_names(module: Any, **values: Any) -> Generator[None]:
    """Each of ``module``'s names in ``values`` set to its value meanwhile (one ``patch.object`` each)."""
    with ExitStack() as stack:
        for name, value in values.items():
            stack.enter_context(patch.object(module, name, value))
        yield
