"""The dependency cache's layout (deps_layout.py) ships in the engineering images without shared/timestamps.py, so it
keeps its own copy of the platform's UTC time format: held equal here (scripts/audit/allowlists/py_shared_constants.json)."""
from __future__ import annotations

from engineering.connectors import deps_layout
from shared.timestamps import UTC_SECOND_FORMAT


def test_the_dependency_caches_time_format_is_the_platforms():
    assert deps_layout.TIME_FORMAT == UTC_SECOND_FORMAT
