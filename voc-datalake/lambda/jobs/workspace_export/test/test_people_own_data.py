"""The owner's decision (8.00.00): the members' conversations and personal memories stay out of a workspace's export by
design, and every manifest entry that says so gives the same reason (TENETS.md D5: they belong to the people who made
them; tenet 6: no administrator reaches into people's own data). The counts stay as they were."""
from __future__ import annotations

import pytest

from jobs.workspace_export import entities


@pytest.mark.parametrize('text', [entities.EXCLUDED['conversations'], entities.EXCLUDED['personal_memory'],
                                  entities.CONVERSATIONS_NOTE, entities.CONVERSATIONS_NOT_COUNTED,
                                  entities.MEMORY_NOTE], ids=['excluded-conversations', 'excluded-personal-memory',
                                                              'conversations-note', 'conversations-not-counted',
                                                              'memory-note'])
def test_each_entry_names_the_decision_and_its_reason(text: str) -> None:
    assert [part for part in ('By design', 'D5', 'tenet 6', 'people who made them') if part not in text] == []
