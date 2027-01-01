"""``scripts/workspaces/migrate_copy.py conversations``: 3h-M2 #4, each person's own conversations copied into default
(docs/multi-workspace.md, the row families' "Conversations"), against moto (DynamoDB and KMS).

``USER#{sub}``'s conversations (``CONV#{id}``) move to ``WS#{d}#USER#{sub}``, the partition
shared/conversations.py ``conversation_partition`` gives a member's conversations in default, and each owner is listed
in ``WS#{d}#CONVERSANTS`` / ``{sub}`` (``conversant_key``, the list default's export and hard delete read), listed
before the rows it lists. ``kind`` and ``updated_at`` (``gsi1-by-kind-updated-at``) stay as they are. An owner who is not
default's member refuses the step, and so does a partition with no owner. The audit rows (``AUDIT#``) are the
deployment's and never copied, and a stopped run's marker (``RUNCANCEL#{id}``, a day's ``ttl``) is a short-lived row,
never copied either. The script is loaded by path."""
from __future__ import annotations

import json
from dataclasses import replace
from typing import Any

import pytest

from shared.migration_writes import MIGRATED_AT
from shared.test.migrate_scripts import (
    assert_rows_kept,
    copies_of,
    copy_deployment,
    migrate_copy_script,
    recording_puts,
    rows_by_key,
    step_runner,
)

HOLDER = 'migration-m2-conv123'
TABLE = 'voc-conversations'
ROWS = [
    {'pk': 'USER#sub-ada', 'sk': 'CONV#c1', 'kind': 'assistant', 'updated_at': '2026-12-01T09:00:00+00:00',
     'message_count': 3, 'title': 'Pricing questions', 'scope_kind': 'assistant'},
    {'pk': 'USER#sub-ada', 'sk': 'RUNCANCEL#c1', 'cancelled_at': '2026-12-01T09:01:00+00:00'},
    {'pk': 'USER#sub-ed', 'sk': 'CONV#c2', 'kind': 'assistant', 'updated_at': '2026-12-02T09:00:00+00:00',
     'message_count': 1},
]
OWNERS = ('sub-ada', 'sub-ed')
#: The rows the step copies: the conversations, never a stopped run's marker (migration_families.py, a ttl form).
COPIED = [row for row in ROWS if row['sk'].startswith('CONV#')]
#: The deployment's audit (kept, never copied) and another workspace's conversation (never the deployment's).
AUDIT = {'pk': 'AUDIT#2026-12', 'sk': '2026-12-01T09:00:00+00:00#c1', 'action': 'deleted'}
OTHER = {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9#USER#sub-ada', 'sk': 'CONV#c9', 'title': 'another workspace'}


@pytest.fixture(scope='module')
def script():
    yield from migrate_copy_script()


@pytest.fixture
def deployment(script):
    """The shared deployment, holding ``ROWS`` with ``AUDIT`` and ``OTHER``, every owner already default's member."""
    deployments = copy_deployment(script, (), tables={TABLE: [*ROWS, AUDIT, OTHER]})
    dep = next(deployments)
    for sub in OWNERS:
        _add_member(dep, sub)
    yield dep
    next(deployments, None)  # runs the shared fixture to its end: out of moto


def _add_member(dep, sub: str) -> None:
    """Default's member as the members step leaves them (shared/workspace_members.py: ``WS#{ws}`` / ``MEMBER#{sub}``)."""
    dep.workspaces.put_item(Item={'pk': f'WS#{dep.ws}', 'sk': f'MEMBER#{sub}', 'role': 'editor'})


_run = step_runner('conversations', HOLDER)


def _defaults(dep) -> dict[tuple[str, str], dict[str, Any]]:
    return copies_of(dep, dep.tables[TABLE])


def test_a_dry_run_counts_the_conversations_only_and_writes_nothing(script, deployment):
    before = rows_by_key(deployment.tables[TABLE])
    report = _run(script, deployment.store, apply=False)
    assert (report['status'], report['outcome'], report['families']) == ('ready', 'would_copy', {'conversations': 2})
    assert rows_by_key(deployment.tables[TABLE]) == before


def test_each_persons_conversations_are_copied_and_listed(script, deployment):
    report = _run(script, deployment.store)
    assert (report['status'], report['outcome']) == ('ready', 'copied')
    assert report['families'] == {'conversations': {'read': 2, 'copied': 2, 'already': 0, 'changed': 0, 'listed': 2,
                                                    'listed_already': 0}}
    ws = deployment.ws
    assert set(_defaults(deployment)) == {
        *((f'WS#{ws}#{row["pk"]}', row['sk']) for row in COPIED), *((f'WS#{ws}#CONVERSANTS', sub) for sub in OWNERS)}
    ada = _defaults(deployment)[f'WS#{ws}#USER#sub-ada', 'CONV#c1']
    assert (ada['title'], ada['migrated_from'], MIGRATED_AT in ada) == (
        'Pricing questions', {'pk': 'USER#sub-ada', 'sk': 'CONV#c1'}, True)
    assert all((row['pk'], row['sk']) in rows_by_key(deployment.tables[TABLE]) for row in ROWS)  # M2 deletes nothing


def test_the_listing_row_is_the_stores_own_with_the_migrations_marks(script, deployment):
    """conversant_key's row and its ``first_at`` (when it was kept in default: the copy's time), with the two marks."""
    _run(script, deployment.store)
    listing = _defaults(deployment)[f'WS#{deployment.ws}#CONVERSANTS', 'sub-ada']
    assert set(listing) == {'pk', 'sk', 'first_at', 'migrated_from', MIGRATED_AT}
    assert (listing['migrated_from'], listing['first_at']) == ({'pk': 'USER#sub-ada'}, listing[MIGRATED_AT])


def test_the_kind_index_attributes_stay_as_they_are(script, deployment):
    """``gsi1-by-kind-updated-at`` is keyed by ``kind``, not by a scope's partition: never rewritten."""
    _run(script, deployment.store)
    ed = _defaults(deployment)[f'WS#{deployment.ws}#USER#sub-ed', 'CONV#c2']
    assert (ed['kind'], ed['updated_at'], ed['message_count']) == ('assistant', '2026-12-02T09:00:00+00:00', 1)


def test_the_scope_kind_is_defaults_own_and_a_row_without_one_gets_none(script, deployment):
    """8.00.00, decision #4: ``gsi2-by-scope-kind-updated-at`` is keyed by the scope's kind, so a copy is counted in
    default's scope (``WS#{d}#assistant``), never the deployment's; a conversation kept before it carries none and
    gets it from voc-retention's walk (jobs/retention/scope_kinds.py)."""
    _run(script, deployment.store)
    copies = _defaults(deployment)
    assert copies[f'WS#{deployment.ws}#USER#sub-ada', 'CONV#c1']['scope_kind'] == f'WS#{deployment.ws}#assistant'
    assert 'scope_kind' not in copies[f'WS#{deployment.ws}#USER#sub-ed', 'CONV#c2']


def test_the_listing_row_goes_in_before_the_rows_it_lists(script, deployment):
    """The store's order (record_conversant before the conversation): a stop leaves a listed, empty partition."""
    store, written = recording_puts(deployment.store)
    _run(script, store)
    ws = deployment.ws
    for row in COPIED:
        sub = row['pk'].removeprefix('USER#')
        assert written.index((f'WS#{ws}#CONVERSANTS', sub)) < written.index((f'WS#{ws}#{row["pk"]}', row['sk']))


def test_a_listing_row_already_there_is_counted_and_kept(script, deployment):
    theirs = {'pk': f'WS#{deployment.ws}#CONVERSANTS', 'sk': 'sub-ada', 'first_at': '2026-11-30T08:00:00+00:00'}
    deployment.tables[TABLE].put_item(Item=theirs)
    report = _run(script, deployment.store)
    assert report['families']['conversations'] == {'read': 2, 'copied': 2, 'already': 0, 'changed': 0, 'listed': 1,
                                                   'listed_already': 1}
    assert rows_by_key(deployment.tables[TABLE])[theirs['pk'], 'sub-ada'] == theirs


def test_the_audit_and_another_workspaces_conversations_are_never_copied(script, deployment):
    _run(script, deployment.store)
    assert not any(sk in (AUDIT['sk'], OTHER['sk']) for _pk, sk in _defaults(deployment))
    assert_rows_kept(deployment.tables[TABLE], AUDIT, OTHER)


@pytest.mark.parametrize('apply', [True, False])
def test_an_owner_who_is_not_defaults_member_refuses_the_step(script, deployment, apply):
    """A conversation of someone default does not hold as a member (an account the pool no longer lists, or one the
    members step has not added) would be theirs in a workspace they cannot open: refused, nothing written, and the
    report names no one."""
    deployment.tables[TABLE].put_item(Item={'pk': 'USER#sub-zed', 'sk': 'CONV#c3', 'kind': 'assistant'})
    before = rows_by_key(deployment.tables[TABLE])
    report = _run(script, deployment.store, apply=apply)
    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', 'owner_not_member',
                                                                              'conversations')
    assert rows_by_key(deployment.tables[TABLE]) == before
    assert 'sub-zed' not in json.dumps(report, default=str)


def test_a_member_check_the_store_cannot_answer_refuses(script, deployment):
    """The store's own default answers no: a store wired without the check never copies a conversation."""
    from dataclasses import fields

    default = next(field.default for field in fields(type(deployment.store)) if field.name == 'is_member')
    report = _run(script, replace(deployment.store, is_member=default))
    assert (report['status'], report.get('reason')) == ('refused', 'owner_not_member')
    assert _defaults(deployment) == {}


@pytest.mark.parametrize('apply', [True, False])
def test_a_partition_with_no_owner_refuses_the_step(script, deployment, apply):
    """``USER#`` with no sub: its listing key has no sub, so default's hard delete would never find the copy. Beside a
    non-member's conversation on the same page, the dry run names the same rule ``--apply`` does."""
    deployment.tables[TABLE].put_item(Item={'pk': 'USER#', 'sk': 'CONV#c4'})
    deployment.tables[TABLE].put_item(Item={'pk': 'USER#sub-zed', 'sk': 'CONV#c5'})
    before = rows_by_key(deployment.tables[TABLE])
    report = _run(script, deployment.store, apply=apply)
    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', 'unlisted_partition',
                                                                              'conversations')
    assert rows_by_key(deployment.tables[TABLE]) == before


def test_a_walk_redone_without_its_checkpoint_writes_nothing_twice(script, deployment):
    _run(script, deployment.store)
    after = rows_by_key(deployment.tables[TABLE])  # the checkpoints are voc-workspaces' rows, never this table's
    assert _run(script, deployment.store)['outcome'] == 'copied'  # a finished walk: its checkpoint says done
    deployment.workspaces.delete_item(Key={'pk': f'WS#{deployment.ws}', 'sk': f'MIGRATION#{TABLE}#conversations'})
    redone = _run(script, deployment.store)
    assert redone['families']['conversations'] == {'read': 2, 'copied': 0, 'already': 2, 'changed': 0, 'listed': 0,
                                                   'listed_already': 2}
    assert rows_by_key(deployment.tables[TABLE]) == after


def test_another_conversation_at_defaults_key_stops_the_family_and_is_kept(script, deployment):
    """The "already" path compares: a different item at the copy's key (not the migration's own) stops the family,
    named, and the item there is never overwritten."""
    theirs = {'pk': f'WS#{deployment.ws}#USER#sub-ada', 'sk': 'CONV#c1', 'title': 'a different conversation'}
    deployment.tables[TABLE].put_item(Item=theirs)
    report = _run(script, deployment.store)
    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', 'family_differs',
                                                                              'conversations')
    assert rows_by_key(deployment.tables[TABLE])[theirs['pk'], 'CONV#c1'] == theirs


def test_a_stopped_runs_marker_is_never_copied(script, deployment):
    _run(script, deployment.store)
    assert (f'WS#{deployment.ws}#USER#sub-ada', 'RUNCANCEL#c1') not in _defaults(deployment)
    assert ('USER#sub-ada', 'RUNCANCEL#c1') in rows_by_key(deployment.tables[TABLE])


def test_an_owner_with_only_a_stopped_runs_marker_is_neither_listed_nor_checked(script, deployment):
    """A marker is no conversation: its owner, not default's member, refuses nothing and is listed nowhere."""
    deployment.tables[TABLE].put_item(Item={'pk': 'USER#sub-mo', 'sk': 'RUNCANCEL#c7', 'ttl': 1767225600})
    report = _run(script, deployment.store)
    assert (report['status'], report['families']['conversations']['read']) == ('ready', 2)
    assert not any('sub-mo' in pk or sk == 'sub-mo' for pk, sk in _defaults(deployment))
