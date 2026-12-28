"""Single-word statuses and outcomes that several stores and workers spell alike, held once.

Each reader keeps its own vocabulary (which words it writes, what each means for its rows); these are only the
spellings it shares with the others, so one word is never typed twice.
"""
from __future__ import annotations

from typing import Final

#: Work not started yet.
PENDING: Final = 'pending'
#: Work under way.
RUNNING: Final = 'running'
#: Work that failed.
FAILED: Final = 'failed'
#: Work that ran to its end (a job's ``completed``).
COMPLETED: Final = 'completed'
#: Work that finished.
DONE: Final = 'done'
#: A row or an object that is no longer there.
GONE: Final = 'gone'
#: A write that landed and was recorded.
RECORDED: Final = 'recorded'
#: A request that was refused.
REFUSED: Final = 'refused'
