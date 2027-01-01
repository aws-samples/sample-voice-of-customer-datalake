"""The voc-conversations keys the chat routes build agree with the stream Lambda's (record.ts, LOCKSTEP).

Both sides read the same cases, ``voc-datalake/schemas/conversation-keys-cases.json``; the stream's own test
(lambda/stream/src/assistant/session/conversation-keys.test.ts) checks ``sessionKey``, ``cancelKey``,
``enteredCancelKey`` and ``conversantKey`` against them, this one ``conversation_partition``, ``CANCEL_SK_PREFIX``,
``entered_cancel_key`` and ``conversant_key``; both check the assistant conversation's ``scope_kind`` (8.00.00).
"""
from __future__ import annotations

import json

import pytest

from chat_handler import CANCEL_SK_PREFIX, entered_cancel_key
from shared.conversations import (
    CONVERSATION_SK_PREFIX,
    conversant_key,
    conversation_partition,
    scope_kind,
    stored_scope_kind,
)
from shared.test.repo_paths import repo_root
from shared.ws_repo import WorkspaceScope

_CASES = json.loads((repo_root() / 'schemas' / 'conversation-keys-cases.json').read_text(encoding='utf-8'))['cases']


def _scope(case: dict) -> WorkspaceScope | None:
    return None if case['workspace'] is None else WorkspaceScope(case['workspace'])


@pytest.mark.parametrize('case', _CASES, ids=lambda case: f"{case['workspace']}:{case['sub']}")
def test_the_conversation_and_its_stop_marker_have_the_streams_keys(case):
    partition = conversation_partition(case['sub'], _scope(case))
    assert {'pk': partition, 'sk': f"{CONVERSATION_SK_PREFIX}{case['conversation_id']}"} == case['conversation']
    assert {'pk': partition, 'sk': f"{CANCEL_SK_PREFIX}{case['conversation_id']}"} == case['cancel']


@pytest.mark.parametrize('case', _CASES, ids=lambda case: f"{case['workspace']}:{case['sub']}")
def test_the_owner_row_has_the_streams_key(case):
    scope = _scope(case)
    built = None if scope is None else conversant_key(scope, case['sub'])
    assert built == case['conversant']


@pytest.mark.parametrize('case', _CASES, ids=lambda case: f"{case['workspace']}:{case['sub']}")
def test_the_scope_kind_is_the_streams_and_follows_from_the_partition(case):
    """8.00.00, decision #4: what both writers store (record.ts ``scopeKind``), and what the backfill gives a
    conversation from its partition alone (``stored_scope_kind``)."""
    assert scope_kind(_scope(case)) == case['scope_kind']
    assert stored_scope_kind(case['conversation']['pk']) == case['scope_kind']


@pytest.mark.parametrize('partition', [
    'USER#', 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#USER#', 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#CONVERSANTS',
    'WS#not-a-workspace#USER#sub-a', 'RUNCANCEL#x', '', None, 7])
def test_no_scope_kind_for_a_partition_that_is_no_persons_conversations(partition):
    assert stored_scope_kind(partition) is None


@pytest.mark.parametrize('case', [case for case in _CASES if case['workspace'] is not None],
                         ids=lambda case: f"{case['workspace']}:{case['sub']}")
def test_an_entered_platform_admins_stop_marker_has_the_streams_key(case):
    """G36: their own partition outside any workspace, keyed by the workspace (record.ts ``enteredCancelKey``)."""
    assert entered_cancel_key(case['sub'], case['workspace'], case['conversation_id']) == case['entered_cancel']


def test_the_cases_cover_both_scopes():
    assert {case['workspace'] is None for case in _CASES} == {True, False}


def test_an_owner_row_needs_a_subject():
    with pytest.raises(ValueError, match='subject'):
        conversant_key(WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'), '')
