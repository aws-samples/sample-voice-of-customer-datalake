"""The codekb tests' shared setup."""
import sys
from pathlib import Path

import pytest

LAMBDA = str(Path(__file__).resolve().parents[3])


@pytest.fixture(autouse=True)
def clean_path(monkeypatch):
    """A build's pool spawns workers that start from this process's sys.path: keep none of the test folders other
    suites put on it (lambda/shared would shadow the standard library's logging in a fresh interpreter)."""
    monkeypatch.setattr(sys, 'path', [entry for entry in sys.path if not entry.startswith(LAMBDA + '/') and entry])
