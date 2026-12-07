"""voc-retention's engineering phases over both scopes (docs/multi-workspace.md 3g3-c part 3, D5): once the engineering
scope is default's workspace id (``ENGINEERING_WORKSPACE``), M2 has copied the engineering rows under the id and left
the originals under the literal ``default`` until its cleanup, so an erasure reaches both: the lineage pass marks the
runs and issue claims of each scope, and the agents' memory erases the person in each. Without the setting the walk is
the one scope ``default``, as before (test_engineering_erasure.py, whose cursors and calls stay as they were)."""
from __future__ import annotations

import json
from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any, Final
from unittest.mock import patch

import pytest

from engineering.agent_memory import erasure as memory_erasure
from engineering.agent_memory.model import MemoryInput, Provenance, Scope
from engineering.knowledge.store import Actor
from jobs.retention import agent_memory, engineering_lineage
from jobs.retention.test import test_engineering_erasure as base
from jobs.retention.test.conftest import put_feedback
from jobs.retention.test.test_engineering_erasure import (
    ADDRESS,
    OTHER_ADDRESS,
    RUN_ERASED,
    _account,
    _claim,
    _erase,
    _memory_store,
    _meta,
    _rows,
    _run_row,
    _walker,
)

#: voc-engineering, voc-agents and a user pool, the handler pointed at them (test_engineering_erasure.py's fixture).
engineering = base.engineering

#: Default's workspace id, as ``-c engineeringWorkspace`` names it (made up).
SCOPE_ID: Final = 'ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA'
RUN_COPY: Final = '01JD0000000000000000000005'
NOVEMBER_ROW: Final = f'RUN#2026-11-20T09:00:00Z#{RUN_COPY}'
REPO: Final = 'owner/harbor'


@pytest.fixture
def both_scopes() -> Iterator[None]:
    """The deployment with ``-c engineeringWorkspace=<SCOPE_ID>`` while M2's originals stay under ``default``."""
    with patch.object(engineering_lineage, 'ERASURE_SCOPES', engineering_lineage.erasure_scopes(SCOPE_ID)):
        yield


def _copied_run(engineering_tables: dict[str, Any], ids: list[str]) -> dict[str, str]:
    """A run's ``META`` and its runs-list row under the id, as the runtime keys them once the scope is the id."""
    table = engineering_tables['engineering']
    meta = {'pk': f'WS#{SCOPE_ID}#RUN#{RUN_COPY}', 'sk': 'META'}
    table.put_item(Item={**meta, 'run_id': RUN_COPY, 'status': 'done',
                         'feedback': {'ids': ids, 'count': len(ids), 'category': 'billing'}})
    table.put_item(Item={'pk': f'WS#{SCOPE_ID}#RUNLIST#2026-11', 'sk': NOVEMBER_ROW, 'run_id': RUN_COPY})
    return meta


def _copied_claim(engineering_tables: dict[str, Any], feedback_id: str) -> dict[str, str]:
    key = {'pk': f'ISSUE_RUN#{SCOPE_ID}', 'sk': f'{REPO}#12'}
    engineering_tables['agents'].put_item(Item={**key, 'feedback_id': feedback_id, 'engineering_run_id': RUN_COPY,
                                                'agent_run_id': 'run_y', 'stage': 'act'})
    return key


def _reviews(aws: dict[str, Any]) -> None:
    put_feedback(aws, 'fb_erased', metadata={'email': ADDRESS})
    put_feedback(aws, 'fb_kept', metadata={'email': OTHER_ADDRESS})


@pytest.mark.usefixtures('both_scopes')
class TestWithTheScopeSet:
    def test_an_erased_id_leaves_the_run_meta_under_the_id(self, aws, engineering, worker_context):
        _reviews(aws)
        meta = _copied_run(engineering, ['fb_erased', 'fb_kept'])

        assert _erase(aws, worker_context)['status'] == 'completed'

        assert engineering['engineering'].get_item(Key=meta)['Item']['feedback']['ids'] == ['fb_kept']

    def test_an_erased_id_leaves_the_run_meta_m2_left_under_default(self, aws, engineering, worker_context):
        _reviews(aws)
        _run_row(engineering, RUN_ERASED, int(datetime(2026, 11, 20, 9, tzinfo=UTC).timestamp()),
                 ['fb_erased', 'fb_kept'])

        _erase(aws, worker_context)

        assert _meta(engineering, RUN_ERASED)['feedback']['ids'] == ['fb_kept']

    def test_an_erased_id_leaves_the_issue_claim_under_the_id(self, aws, engineering, worker_context):
        put_feedback(aws, 'fb_issue', metadata={'email': ADDRESS})
        key = _copied_claim(engineering, 'fb_issue')

        _erase(aws, worker_context)

        claim = engineering['agents'].get_item(Key=key)['Item']
        assert 'feedback_id' not in claim
        assert claim['erased_evidence']['count'] == 1

    def test_an_erased_id_leaves_the_issue_claim_m2_left_under_default(self, aws, engineering, worker_context):
        put_feedback(aws, 'fb_issue', metadata={'email': ADDRESS})
        key = _claim(engineering, 12, 'fb_issue')

        _erase(aws, worker_context)

        assert 'feedback_id' not in engineering['agents'].get_item(Key=key)['Item']

    def test_the_persons_memory_under_the_id_is_erased(self, aws, engineering, worker_context):
        dana = _account(engineering, ADDRESS)
        _remember(engineering, SCOPE_ID, dana)

        _erase(aws, worker_context)

        assert _rows(engineering, memory_erasure.person_partition(SCOPE_ID, dana)) == []

    def test_the_persons_memory_m2_left_under_default_is_erased(self, aws, engineering, worker_context):
        dana = _account(engineering, ADDRESS)
        _remember(engineering, 'default', dana)

        _erase(aws, worker_context)

        assert _rows(engineering, memory_erasure.person_partition('default', dana)) == []

    def test_another_persons_memory_stays_in_either_scope(self, aws, engineering, worker_context):
        _account(engineering, ADDRESS)
        oscar = _account(engineering, OTHER_ADDRESS)
        for scope in ('default', SCOPE_ID):
            _remember(engineering, scope, oscar)

        _erase(aws, worker_context)

        assert all(_rows(engineering, memory_erasure.person_partition(scope, oscar)) != []
                   for scope in ('default', SCOPE_ID))

    def test_the_walk_reads_the_ids_scope_after_defaults(self, aws, engineering):
        aws['aggregates'].put_item(Item={'pk': 'AUDIT#tombstone#web', 'sk': 'fb_erased'})
        _copied_run(engineering, ['fb_erased'])
        _run, walker = _walker(aws, engineering)
        scopes, cursor = [], walker.step(None)
        for _step in range(20):
            if cursor is None:
                break
            scopes.append((cursor.get('scope', 0), cursor['part']))
            cursor = walker.step(json.loads(json.dumps(cursor)))

        assert cursor is None
        assert list(dict.fromkeys(scopes)) == [(0, 'runs'), (1, 'claims'), (1, 'runs')]
        assert engineering['engineering'].get_item(
            Key={'pk': f'WS#{SCOPE_ID}#RUN#{RUN_COPY}', 'sk': 'META'})['Item']['feedback']['ids'] == []


def _remember(engineering_tables: dict[str, Any], scope: str, person: str) -> None:
    """A memory of ``person``'s own under the engineering scope ``scope``, through the store."""
    _memory_store(engineering_tables, {person}).write_agent_memory(
        scope, Scope('person', person=person),
        MemoryInput('pull request size', 'preference', 'Keep my pull requests small.', Provenance(person=person)),
        by=Actor(person, 'person'), review_texts=())


class TestTheScopes:
    def test_without_the_setting_the_walk_is_defaults_alone(self):
        assert engineering_lineage.ERASURE_SCOPES == engineering_lineage.erasure_scopes('default') == ('default',)

    def test_with_the_setting_it_is_default_then_the_id(self):
        assert engineering_lineage.erasure_scopes(SCOPE_ID) == ('default', SCOPE_ID)

    def test_the_memory_phase_walks_the_same_scopes(self):
        assert agent_memory.erasure_scopes() == engineering_lineage.ERASURE_SCOPES

    @pytest.mark.usefixtures('both_scopes')
    @pytest.mark.parametrize('scope', [2, -1, True, '1', None])
    def test_a_carried_scope_of_the_wrong_shape_fails_the_job(self, aws, engineering, scope):
        _run, walker = _walker(aws, engineering)
        with pytest.raises(ValueError, match='a carried'):
            walker.step({'part': 'claims', 'start': None, 'scope': scope})
