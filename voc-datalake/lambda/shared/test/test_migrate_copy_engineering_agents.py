"""``scripts/workspaces/migrate_copy.py engineering-agents``: 3g3-c Option A, M2's engineering agents' rows in voc-agents
(E3) copied into default, against moto (DynamoDB and KMS).

The engineering agents' rows in voc-agents name their scope after a head of their own (``CONNECTIONS#default…``,
``ISSUE_RUN#default``, ``ISSUE_TRIAGE#default``). Each moves with default's id in the scope's place, its sort key and
every other attribute as they are: the connections, the deployment's Apps, the issue switches and their audit rows,
the CI attestations, and the issue run and triage claims (create-only and kept for good: without them an issue would
run again). The setup states are left to their ttl, the hard cap is the deployment's, and the general agents' rows
are another step's. M1 reads the copies as a workspace's. The script is loaded by path."""
from __future__ import annotations

from typing import Any

import pytest

from shared.migration_writes import MIGRATED_AT
from shared.test.migrate_scripts import (
    dry_run_on,
    migrate_copy_script,
    redone_families,
    rows_by_key,
    run_copy_step,
)
from shared.test.migrate_scripts_retention import table_deployment_with_retention

HOLDER = 'migration-m2-engagt1'
TABLE = 'voc-agents'
ROWS = [
    {'pk': 'CONNECTIONS#default', 'sk': 'CONNECTION#c1', 'repository': 'owner/name', 'status': 'connected'},
    {'pk': 'CONNECTIONS#default', 'sk': 'GITHUB_APP#11', 'slug': 'quick-agents', 'owner_kind': 'Organization'},
    {'pk': 'CONNECTIONS#default', 'sk': 'ISSUES#c1', 'read': True, 'label_state': 'present'},
    {'pk': 'CONNECTIONS#default', 'sk': 'LOG#2026-12-01T09:00:00+00:00#ab12', 'action': 'connected', 'actor': 'sub-ada'},
    {'pk': 'CONNECTIONS#default#CI#c1', 'sk': 'V#1', 'status': 'attested', 'attested_by': 'sub-ada'},
    {'pk': 'ISSUE_RUN#default', 'sk': 'owner/name#7', 'agent_id': 'a1', 'agent_run_id': 'r1',
     'engineering_run_id': '01JC3Q8ZK6V7W9X2Y4A5B6C7D0', 'feedback_id': 'fb1', 'stage': 'act'},
    {'pk': 'ISSUE_RUN#default', 'sk': 'owner/name#7#triage', 'agent_id': 'a2', 'stage': 'triage'},
    {'pk': 'ISSUE_TRIAGE#default', 'sk': 'owner/name#7', 'run_id': '01JC3Q8ZK6V7W9X2Y4A5B6C7D0', 'triage': '{}'},
]
#: Not this step's: a setup state (ttl), the hard cap (the deployment's), a general agent and its run (another
#: step's), and another workspace's connection.
OTHER_WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
LEFT = [
    {'pk': 'CONNECTIONS#default#SETUP', 'sk': 'STATE#abc', 'purpose': 'create', 'ttl': 1767225600},
    {'pk': 'SETTINGS#engineering', 'sk': 'HARD_CAP', 'monthly_usd': 100},
    {'pk': 'AGENT#a1', 'sk': 'META', 'name': 'Bug fixer'},
    {'pk': 'AGENT#a1', 'sk': 'RUN#r1', 'status': 'done'},
    {'pk': f'CONNECTIONS#{OTHER_WS}', 'sk': 'CONNECTION#c9', 'repository': 'other/repo'},
]


STEP = 'engineering-agents'


def _run(script, store, *, apply: bool = True) -> dict[str, Any]:
    return run_copy_step(script, STEP, store, HOLDER, apply=apply)


def _counted(copied: int, already: int) -> dict[str, dict[str, int]]:
    """The family's counts after a walk over every row of ``ROWS``."""
    return {'engineering': {'read': len(ROWS), 'copied': copied, 'already': already, 'changed': 0}}


@pytest.fixture(scope='module')
def script():
    yield from migrate_copy_script()


def _moved(ws: str, pk: str) -> str:
    """Where a source partition goes: default's id in the scope's place, after its head."""
    head, _, rest = pk.partition('#default')
    return f'{head}#{ws}{rest}'


@pytest.fixture
def deployment(script):
    """The shared deployment, voc-agents holding the engineering rows and the ones left where they are."""
    yield from table_deployment_with_retention(script, TABLE, [*ROWS, *LEFT])


def _copies(dep) -> dict[tuple[str, str], dict[str, Any]]:
    return {key: row for key, row in rows_by_key(dep.tables[TABLE]).items() if dep.ws in key[0]}


def test_a_dry_run_counts_the_rows_writes_nothing_and_a_redone_walk_writes_nothing_twice(script, deployment):
    report, unchanged = dry_run_on(script, deployment, TABLE, STEP, HOLDER)
    assert unchanged
    assert report.get('families') == {'engineering': len(ROWS)}
    assert redone_families(script, deployment, TABLE, STEP, HOLDER) == _counted(0, len(ROWS))


def test_each_row_moves_with_defaults_id_in_the_scopes_place(script, deployment):
    report = _run(script, deployment.store)
    assert (report['status'], report.get('outcome'), report.get('families')) == ('ready', 'copied',
                                                                                 _counted(len(ROWS), 0))
    ws = deployment.ws
    assert set(_copies(deployment)) == {(_moved(ws, row['pk']), row['sk']) for row in ROWS}
    claim = _copies(deployment)[f'ISSUE_RUN#{ws}', 'owner/name#7']
    source = next(row for row in ROWS if row['sk'] == 'owner/name#7' and row['pk'] == 'ISSUE_RUN#default')
    assert {k: v for k, v in claim.items() if k not in ('pk', 'migrated_from', MIGRATED_AT)} == {
        k: v for k, v in source.items() if k != 'pk'}  # every other attribute as it is
    assert claim['migrated_from'] == {'pk': 'ISSUE_RUN#default', 'sk': 'owner/name#7'}
    assert all((row['pk'], row['sk']) in rows_by_key(deployment.tables[TABLE]) for row in ROWS)  # M2 deletes nothing


def test_the_setup_states_the_hard_cap_and_the_general_agents_are_left(script, deployment):
    _run(script, deployment.store)
    rows = rows_by_key(deployment.tables[TABLE])
    assert {(row['pk'], row['sk']) for row in LEFT} <= set(rows)
    copied_sources = {(row['migrated_from']['pk'], row['migrated_from']['sk']) for row in _copies(deployment).values()}
    assert not copied_sources & {(row['pk'], row['sk']) for row in LEFT}


def test_the_copies_are_defaults_rows_to_m1(script, deployment):
    """M1's next dry run reads each copy as a workspace's (migration_families.py ``ENGINEERING_WORKSPACE_KEY``), so
    the copies never refuse a later step."""
    _run(script, deployment.store)
    for pk, sk in _copies(deployment):
        assert script.m1.families.classify(TABLE, pk, sk) is None


@pytest.mark.parametrize('apply', [True, False])
def test_another_row_at_a_key_the_step_writes_stops_it_and_is_kept(script, deployment, apply):
    theirs = {'pk': f'ISSUE_RUN#{deployment.ws}', 'sk': 'owner/name#7', 'agent_id': 'someone else'}
    deployment.tables[TABLE].put_item(Item=theirs)
    report = _run(script, deployment.store, apply=apply)
    if apply:
        assert (report['status'], report.get('reason'), report.get('family')) == ('refused', 'family_differs',
                                                                                  'engineering')
    else:  # the dry run reads no target, as every copy step's
        assert report.get('outcome') == 'would_copy'
    assert rows_by_key(deployment.tables[TABLE])[theirs['pk'], theirs['sk']] == theirs


@pytest.mark.parametrize(('pk', 'moved'), [
    ('CONNECTIONS#default', 'CONNECTIONS#{ws}'),
    ('CONNECTIONS#default#CI#c1', 'CONNECTIONS#{ws}#CI#c1'),
    ('ISSUE_RUN#default', 'ISSUE_RUN#{ws}'),
    ('ISSUE_TRIAGE#default', 'ISSUE_TRIAGE#{ws}'),
])
def test_the_scope_after_each_head_names_default(script, pk, moved):
    ws = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
    copied = script.copier.copied_item({'pk': pk, 'sk': 'x'}, TABLE, 'engineering', ws, '')
    assert copied['pk'] == moved.format(ws=ws)


@pytest.mark.parametrize('pk', ['CONNECTIONS#defaults', 'CONNECTIONS#other', 'AGENT#default', 'ISSUE_RUN#',
                                'WS#default#CONNECTIONS', 'default'])
def test_an_engineering_agents_row_without_the_scope_after_its_head_is_refused(script, pk):
    with pytest.raises(script.copier.ItemRefused) as refused:
        script.copier.copied_item({'pk': pk, 'sk': 'x'}, TABLE, 'engineering', 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', '')
    assert (refused.value.family, refused.value.reason) == ('engineering', 'scope_missing')


def test_an_engineering_agents_row_holding_the_listing_index_is_refused(script):
    """No engineering row sets ``gsi1pk``: one that does is not the head rule's to rewrite."""
    with pytest.raises(script.copier.ItemRefused) as refused:
        script.copier.copied_item({'pk': 'CONNECTIONS#default', 'sk': 'x', 'gsi1pk': 'AGENTS'}, TABLE, 'engineering',
                                  'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', '')
    assert (refused.value.family, refused.value.reason) == ('engineering', 'index_not_placed')


def test_another_voc_agents_family_keeps_the_workspace_prefix_rule(script):
    """The agents' own rows (a later step) take default's ``WS#{d}#`` prefix, as every table's, never the head rule."""
    ws = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
    copied = script.copier.copied_item({'pk': 'AGENT#a1', 'sk': 'META', 'gsi1pk': 'AGENTS'}, TABLE, 'agents', ws, '')
    assert (copied['pk'], copied['gsi1pk']) == (f'WS#{ws}#AGENT#a1', f'WS#{ws}#AGENTS')
