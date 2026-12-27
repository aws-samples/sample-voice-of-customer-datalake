"""The agent memory's retention pass (8.00.00, G204: agent_memory/retention.py): what is past its review is hidden,
never deleted. An approved memory is due 90 days after its review date, a draft nobody approved 90 days after it was
made; a memory whose newest version waits for review is left for that review, a forgotten one is left as it is."""
from __future__ import annotations

from dataclasses import replace
from datetime import date, timedelta

import pytest

from engineering.agent_memory.model import Scope
from engineering.agent_memory.retention import GRACE_DAYS, PAST_REVIEW, UNAPPROVED_DRAFT, due_reason
from engineering.agent_memory.store import ACTIVE, ARCHIVED, PROPOSED, AgentMemory

TODAY = date(2026, 12, 26)
#: The last review date the pass still keeps (GRACE_DAYS ago) and the first it hides (a day earlier).
KEPT, DUE = (TODAY - timedelta(days=GRACE_DAYS)).isoformat(), (TODAY - timedelta(days=GRACE_DAYS + 1)).isoformat()
LIVE = AgentMemory(memory_id='amem_0000000000000001', scope=Scope('repository', 'conn-harbor'), subject='test runner',
                   kind='convention', status=ACTIVE, latest_version=1, approved_version=1,
                   statement='Tests run in a container.', latest_statement='Tests run in a container.', confidence=1.0,
                   review_by='2026-09-01', confirmations=0, revision=1, created_at='2026-06-01T09:00:00+00:00',
                   updated_at='2026-06-01T09:00:00+00:00')


@pytest.mark.parametrize(('memory', 'due'), [
    (replace(LIVE, review_by=KEPT), ''),
    (replace(LIVE, review_by=DUE), PAST_REVIEW),
    (replace(LIVE, review_by='2027-01-10'), ''),
    (replace(LIVE, latest_version=2, review_by='2026-01-01'), ''),     # (a newer version waits for its review)
    (replace(LIVE, status=ARCHIVED, review_by='2026-01-01'), ''),
    (replace(LIVE, status=PROPOSED, approved_version=0, statement='', review_by='',
             created_at='2026-09-01T09:00:00+00:00'), UNAPPROVED_DRAFT),
    (replace(LIVE, status=PROPOSED, approved_version=0, statement='', review_by='',
             created_at='2026-12-01T09:00:00+00:00'), ''),
    (replace(LIVE, review_by='not a day'), ''),
], ids=['the grace period past review', 'a day more', 'before its review', 'a newer draft waits', 'forgotten',
        'an old draft', 'a recent draft', 'an unreadable review date'])
def test_what_the_pass_hides(memory: AgentMemory, due: str) -> None:
    assert due_reason(memory, TODAY) == due
