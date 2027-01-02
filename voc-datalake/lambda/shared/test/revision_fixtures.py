"""The model's answer to a revise-from-comments pass, as the tests of shared/document_revision.py write it, and the
moto projects table those passes write their versions to."""
import json
from collections.abc import Generator, Iterable, Mapping
from contextlib import contextmanager
from typing import Any

from moto import mock_aws

from shared.test.moto_tables import create_pk_sk_table


def revision_change(before: str, after: str, threads: Iterable[str] = ('T1',),
                    reason: str = 'Thread asks for it') -> dict[str, Any]:
    """One proposed change: the exact ``before`` text, its ``after``, the threads that ask for it and why."""
    return {'threads': list(threads), 'before': before, 'after': after, 'reason': reason}


def revision_answer(recommendations: Iterable[Any] = (), changes: Iterable[Any] = ()) -> str:
    """The model's JSON reply: its recommendations and its changes."""
    return json.dumps({'recommendations': list(recommendations), 'changes': list(changes)})


@contextmanager
def projects_holding(document: Mapping[str, Any]) -> Generator[Any, None, None]:
    """A moto projects table holding project ``p1``'s ``META`` and *document*, one of its versions."""
    with mock_aws():
        projects = create_pk_sk_table('projects')
        projects.put_item(Item={'pk': 'PROJECT#p1', 'sk': 'META', 'project_id': 'p1', 'name': 'P'})
        projects.put_item(Item=dict(document))
        yield projects
