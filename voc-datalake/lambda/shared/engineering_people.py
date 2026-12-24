"""How an engineering run names a person and when it has ended, one source for the runtime and voc-retention: the
board and the runtime write them (engineering/board/model.py, engineering/runtime/runs.py) and the erasure by email
rewrites an ended run's actors (jobs/retention/engineering_actors.py, 7.499.00), whose bundle holds no runtime module
(TENETS.md D5)."""
from __future__ import annotations

from typing import Final

__all__ = ['ENDED', 'PERSON_PREFIX']

#: A person's id on the board (a history row's actor, a held lease's agent): ``human:<their subject>``. An agent's id is
#: ``<role>-<n>``, so the two never meet.
PERSON_PREFIX: Final = 'human:'
#: How a run ends (``active`` and ``needs_human`` are its live statuses).
ENDED: Final = frozenset({'done', 'failed', 'stopped'})
