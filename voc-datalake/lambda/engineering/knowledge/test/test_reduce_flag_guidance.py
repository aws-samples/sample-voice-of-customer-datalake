"""No flag's guidance tells the approver to edit a claim (the Mac's check at 20:51, voc-lead 20:53: 7.231.00's
"differs" heading said "edit the kept claim either way" and the rewordings' line "edit the kept claim to it", but a
draft is only approved or rejected: the backend's edit has no route).

Each review section says only what approving and rejecting do: approving keeps the kept claim and applies nothing
flagged and applies the rest of the draft; rejecting applies nothing from it, and the draft stays, marked rejected
(its reason is recorded for people and read by no refresh: review rounds 1 to 3). The sections' other words, what is flagged and what is applied are unchanged.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Final

from engineering.knowledge.reduce import REWORDED, REWORDED_HELP, differs_heading, render
from engineering.knowledge.test.test_reduce_paraphrase import PERCENT_V1, PERCENT_V6, _refresh
from engineering.runtime.test.test_engineering_flag_differs import (
    CONTRADICTS,
    OPPOSED,
    REFRESHED,
    _refreshed,
)

#: Any form of the verb to edit ("edit", "edits", "editing", "edited").
_EDIT_TOLD = re.compile(r'\bedit(?:s|ing|ed)?\b', re.IGNORECASE)
#: The two phrases the headings use for a person's edit, which name a claim's origin and never ask the approver to do
#: anything: only these are allowed (review round 3: "make an edit to it" is an instruction too).
_ORIGIN: Final = re.compile(r'contradicts an edit|\(edited by a person\)')


def _told_to_edit(text: str) -> bool:
    return _EDIT_TOLD.search(_ORIGIN.sub('', text)) is not None
#: A promise about what a later refresh does with a rejection, which no refresh reads (review round 1).
_LATER_REFRESH = re.compile(r'later refresh', re.IGNORECASE)
MOCK = Path(__file__).resolve().parents[4] / 'frontend' / 'mock-engineering-knowledge.js'


def _review_text() -> str:
    """The approver's view of the flagged sections that give guidance: a differing claim, a contradiction and a
    rewording (the dropped section only lists claims)."""
    differing = render(_refreshed(REFRESHED), 'architecture')
    contradicting = render(_refreshed(OPPOSED), 'architecture')
    assert CONTRADICTS in contradicting
    reworded = render(_refresh([PERCENT_V1], [PERCENT_V6]), 'convention')
    assert REWORDED in reworded
    return differing + contradicting + reworded


def test_no_flag_tells_the_approver_to_edit_a_claim() -> None:
    assert not _told_to_edit(_review_text())
    assert _told_to_edit('Make an edit to the kept claim.')   # (the rule itself: an instruction is caught)
    assert not _told_to_edit('## Flagged for review: contradicts an edit, not applied')
    assert _LATER_REFRESH.search(_review_text()) is None


def test_the_differs_heading_names_what_the_page_offers() -> None:
    heading = differs_heading("version 3's claim")
    assert "approving applies the rest of this draft and keeps version 3's claim as it is" in heading
    assert 'rejecting applies nothing from this draft' in heading
    assert 'discards' not in heading   # (a rejected draft stays, marked rejected: review round 2)
    assert heading in _review_text()


def test_the_rewordings_line_names_what_the_page_offers() -> None:
    assert 'The kept claim stands when you approve' in REWORDED_HELP
    assert 'the new wording is not applied' in REWORDED_HELP
    assert REWORDED_HELP in _review_text()


def test_the_mock_shows_the_rewordings_line_the_runtime_writes() -> None:
    # (the e2e suite reads the mock's copy, knowledge-reworded.spec.ts)
    shown = ''.join(MOCK.read_text().split("'\n        + '"))
    assert REWORDED_HELP in shown
    assert not _told_to_edit(shown.split('Said again in other words', 1)[1].split('[^1]:', 1)[0])
