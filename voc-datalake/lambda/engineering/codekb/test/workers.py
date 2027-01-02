"""Stand-ins for the build's worker function, importable by the pool's spawned workers (module level)."""
from __future__ import annotations

import os
import time
from collections.abc import Sequence

from engineering.codekb.index.build import _parse_chunk
from engineering.codekb.index.parse import Parsed

MARKER = b'KILL-THIS-WORKER'


def crash_on_marker(items: Sequence[tuple[str, str, bytes]]) -> list[Parsed]:
    """Kills its own process on a file holding ``MARKER``, as a grammar crashing on hostile input would."""
    if any(MARKER in data for _path, _language, data in items):
        os._exit(3)
    return _parse_chunk(items)


def hang(items: Sequence[tuple[str, str, bytes]]) -> list[Parsed]:
    """Never returns in time, as a worker stuck in native code."""
    time.sleep(600)
    return _parse_chunk(items)
