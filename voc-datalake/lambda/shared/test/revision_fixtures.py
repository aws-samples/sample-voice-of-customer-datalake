"""The model's answer to a revise-from-comments pass, as the tests of shared/document_revision.py write it."""
import json
from collections.abc import Iterable
from typing import Any


def revision_change(before: str, after: str, threads: Iterable[str] = ('T1',),
                    reason: str = 'Thread asks for it') -> dict[str, Any]:
    """One proposed change: the exact ``before`` text, its ``after``, the threads that ask for it and why."""
    return {'threads': list(threads), 'before': before, 'after': after, 'reason': reason}


def revision_answer(recommendations: Iterable[Any] = (), changes: Iterable[Any] = ()) -> str:
    """The model's JSON reply: its recommendations and its changes."""
    return json.dumps({'recommendations': list(recommendations), 'changes': list(changes)})
