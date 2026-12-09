"""M3's delta-gone step: ``memory``, ``agents`` and ``agent_runs`` placed ``stop`` (7.517.00, voc-lead's 09:36 12-09).
No writer in the deployment deletes or expires one of their rows: a memory, its events, its imports and its cursors
are only archived or updated, an agent and a workflow archived, their runs and journals kept. So a gone source in one is a hand
edit, never an owner's act: M3 stops by name (``delta_source_gone``) before any delete, every copy kept, as for the
feedback items. Against moto (DynamoDB and KMS), through the store's real wiring."""
from __future__ import annotations

import dataclasses
import json
from typing import Any, Final

import pytest

from shared.test.migrate_scripts import READY_DRY_RUN, copy_deployment, migrate_copy_script, rows_by_key

HOLDER: Final = 'migration-m3-stp123'
FREEZE: Final = '2026-12-09T16:00:00+00:00'
AT: Final = '2026-12-01T10:00:00+00:00'
TABLES: Final = ('voc-feedback', 'voc-participants', 'voc-memory', 'voc-conversations', 'voc-watermarks',
                 'voc-projects', 'voc-agents', 'voc-radar', 'voc-feature-requests')
#: A breaker's row, which goes by design (``expire``): with a stop beside it, it must not expire either.
CIRCUIT: Final = {'pk': 'CIRCUIT#acme_reviews', 'sk': 'STATE'}


@pytest.fixture(scope='module')
def script():
    yield from migrate_copy_script()


@pytest.fixture
def deployment(script):
    """Default and every table the step walks, empty, voc-aggregates among them by its name."""
    for found in copy_deployment(script, (), tables={name: [] for name in TABLES}):
        found.tables['voc-aggregates'] = found.aggregates
        yield found


def _with_copy(deployment: Any, table: str, key: dict[str, str]) -> tuple[str, str]:
    """``key``'s source in the deployment and the migration's copy of it in default; the copy's key."""
    rows = deployment.tables[table]
    rows.put_item(Item={**key, 'text': 'source'})
    copy = (f"WS#{deployment.ws}#{key['pk']}", key['sk'])
    rows.put_item(Item={'pk': copy[0], 'sk': copy[1], 'text': 'source', 'migrated_from': dict(key),
                        'migrated_at': AT})
    return copy


#: How each test runs M3's delta-gone step: the apply, as the migration's holder.
RUN: Final = {'apply': True, 'holder': HOLDER}


def _run(script, store: Any) -> dict[str, Any]:
    """The delta-gone step in this freeze's delta pass, after a ready dry run."""
    in_the_delta = dataclasses.replace(store, delta=FREEZE)
    return script.STEP_RUNS['delta-gone'](in_the_delta, lambda: READY_DRY_RUN, now=script.m1.utc_now, **RUN)


def _gone_stops_and_keeps(script, deployment: Any, table: str, key: dict[str, str], family: str) -> None:
    copy = _with_copy(deployment, table, key)
    deployment.tables[table].delete_item(Key=key)

    report = _run(script, deployment.store)

    assert (report['status'], report.get('reason'), report.get('gone')) == ('refused', 'delta_source_gone',
                                                                             {family: 1}), report
    assert copy in rows_by_key(deployment.tables[table])
    shown = json.dumps(report)  # D4: counts, never a key
    assert key['pk'] not in shown
    assert key['sk'] not in shown


@pytest.mark.parametrize('key', [
    {'pk': 'MEM#company', 'sk': 'MEM#m1'},
    {'pk': 'MEM#user#sub-1', 'sk': 'MEM#m2'},
    {'pk': 'MEMEVT#m1', 'sk': '2026-12-01T10:00:00+00:00#1'},
    {'pk': 'MEMIMPORT', 'sk': 'imp_1'},
    {'pk': 'MEMCURSOR', 'sk': 'SESSION#s1'},
], ids=['company', 'personal', 'event', 'import', 'cursor'])
def test_a_gone_memory_row_stops_m3_and_keeps_its_copy(script, deployment, key):
    _gone_stops_and_keeps(script, deployment, 'voc-memory', key, 'memory')


@pytest.mark.parametrize(('key', 'family'), [
    ({'pk': 'AGENT#ag_1', 'sk': 'META'}, 'agents'),
    ({'pk': 'WORKFLOW#wf_1', 'sk': 'CURRENT'}, 'agents'),
    ({'pk': 'AGENT#ag_1', 'sk': 'RUN#ar_1'}, 'agent_runs'),
    ({'pk': 'RUN#ar_1', 'sk': 'EVT#00000001'}, 'agent_runs'),
], ids=['agent', 'workflow', 'agent-run', 'run-journal'])
def test_a_gone_agent_workflow_or_run_stops_m3_and_keeps_its_copy(script, deployment, key, family):
    _gone_stops_and_keeps(script, deployment, 'voc-agents', key, family)


def test_a_stop_beside_a_copy_that_goes_by_design_expires_nothing(script, deployment):
    """Fail-closed over the whole walk: the breaker's copy, which would expire, stays while a memory stops M3."""
    circuit = _with_copy(deployment, 'voc-aggregates', CIRCUIT)
    deployment.aggregates.delete_item(Key=CIRCUIT)
    memory = _with_copy(deployment, 'voc-memory', {'pk': 'MEM#company', 'sk': 'MEM#m1'})
    deployment.tables['voc-memory'].delete_item(Key={'pk': 'MEM#company', 'sk': 'MEM#m1'})

    report = _run(script, deployment.store)

    assert (report['status'], report.get('reason'), report.get('gone')) == (
        'refused', 'delta_source_gone', {'circuits': 1, 'memory': 1})
    assert circuit in rows_by_key(deployment.aggregates)
    assert memory in rows_by_key(deployment.tables['voc-memory'])


def test_the_three_are_placed_stop_and_none_waits_for_an_apply(script):
    assert {family: script.GONE_POLICY[family] for family in ('memory', 'agents', 'agent_runs')} == dict.fromkeys(
        ('memory', 'agents', 'agent_runs'), 'stop')
    assert not {'memory', 'agents', 'agent_runs'} & (script.GONE_APPLIED | script.GONE_UNPLACED)
