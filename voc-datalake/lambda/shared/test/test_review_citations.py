"""The citation index's families name their artifacts as their stores key them (8.00.00, W7b item 6;
shared/review_citations.py)."""
from shared import review_citations as citations
from shared.conversations import CONVERSATION_SK_PREFIX, USER_PARTITION_PREFIX
from shared.memory_store import COMPANY_PK, MEMORY_SK_PREFIX, PERSONAL_PK_PREFIX
from shared.ws_repo import WorkspaceScope

WS = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')


def test_the_families_prefixes_are_the_stores():
    assert (citations.CONVERSATIONS.artifact_pk_prefix, citations.CONVERSATIONS.artifact_sk_prefix) == (
        USER_PARTITION_PREFIX, CONVERSATION_SK_PREFIX)
    assert citations.MEMORIES.artifact_sk_prefix == MEMORY_SK_PREFIX
    assert all(pk.startswith(citations.MEMORIES.artifact_pk_prefix) for pk in (COMPANY_PK, PERSONAL_PK_PREFIX))


def test_an_artifact_is_its_scopes_alone():
    owns = citations.CONVERSATIONS.owns
    assert (owns({'pk': 'USER#a', 'sk': 'CONV#c'}, None), owns({'pk': f'{WS.prefix}USER#a', 'sk': 'CONV#c'}, WS)) == (
        True, True)
    assert not any((owns({'pk': f'{WS.prefix}USER#a', 'sk': 'CONV#c'}, None), owns({'pk': 'USER#a', 'sk': 'CONV#c'}, WS),
                    owns({'pk': 'USER#a', 'sk': 'RUNCANCEL#c'}, None), owns({'pk': 'USER#', 'sk': 'CONV#c'}, None)))
