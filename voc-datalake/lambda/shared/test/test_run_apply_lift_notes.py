"""The release that lifts ``run --apply`` names question 13 in its Upgrade notes (7.598.00, the owner's follow-up 4;
scripts/workspaces/migrate_cutover.py ``LIFT_UPGRADE_NOTES``, ``lift_notes_missing``; docs/multi-workspace.md (g)).

The owner accepted question 13 (2026-12-10 23:23, "1. accept"): after the move a deployment token routed into default
loses the agents tools (api/mcp_global_handler.py ``NOT_OFFERED_TO_A_WORKSPACE_TOKEN``), named in the upgrade notes of
the release that lifts ``run --apply``. 7.603.00 lifted it (``RUNS_AFTER_M3_2`` is gone), so a release newer than the
one that brought this check must name the note (the lifting release, or one after it, never repeated after).
"""
from __future__ import annotations

import pytest

from api import mcp_global_handler
from shared.test.repo_paths import repo_root
from shared.test.test_migrate_cutover_paths import cutover_script  # noqa: F401 - the `script` fixture, shared

CHANGELOG = repo_root().parent / 'CHANGELOG.md'
Q13 = 'question 13'


def _changelog(*sections: str) -> str:
    return '# Changelog\n\n## [Unreleased]\n\n' + ''.join(sections)


NOTE = ("### Upgrade notes\n\n- **Routed MCP tokens lose the agents tools** (question 13): after the move a deployment "
        "token routed into default no longer offers the agents tools; make a token in default for them.\n\n")
BRINGING = '## [7.598.00] - 2026-12-15\n\nAdds `LIFT_UPGRADE_NOTES`.\n\n'


def test_the_release_that_lifts_run_apply_names_its_upgrade_notes(script):
    """``run --apply`` is lifted (7.603.00), so the repository's CHANGELOG names question 13 in a newer release."""
    assert script.lift_notes_missing(CHANGELOG.read_text(encoding='utf-8')) == []


def test_a_newer_release_without_the_note_misses_question_13(script):
    lifting = '## [9.0.0] - 2027-01-01\n\nLifts run --apply.\n\n### Upgrade notes\n\n- Deploy it.\n\n'
    assert script.lift_notes_missing(_changelog(lifting, BRINGING)) == [Q13]


def test_the_note_in_a_newer_releases_upgrade_notes_names_it(script):
    lifting = '## [9.0.0] - 2027-01-01\n\nLifts run --apply.\n\n' + NOTE + '### Tests\n\n- One.\n\n'
    assert script.lift_notes_missing(_changelog(lifting, BRINGING)) == []


def test_a_release_after_the_lifting_one_need_not_repeat_it(script):
    after = '## [9.1.0] - 2027-01-02\n\nSomething else.\n\n### Upgrade notes\n\n- Unrelated.\n\n'
    lifting = '## [9.0.0] - 2027-01-01\n\nLifts run --apply.\n\n' + NOTE
    assert script.lift_notes_missing(_changelog(after, lifting, BRINGING)) == []


def test_the_phrases_split_across_two_releases_do_not_name_it(script):
    """Every phrase of a note in one release's Upgrade notes: 'token' alone is common in this CHANGELOG."""
    one = '## [9.1.0] - 2027-01-02\n\nLater.\n\n### Upgrade notes\n\n- question 13: see the docs.\n\n'
    other = '## [9.0.0] - 2027-01-01\n\nLifts.\n\n### Upgrade notes\n\n- A token loses the agents tools.\n\n'
    assert script.lift_notes_missing(_changelog(one, other, BRINGING)) == [Q13]


@pytest.mark.parametrize('where', ['bringing-release', 'older-release', 'other-section', 'unreleased'])
def test_a_mention_outside_a_newer_releases_upgrade_notes_does_not_count(script, where):
    newer = ('## [9.0.0] - 2027-01-01\n\nLifts run --apply.\n\n### Upgrade notes\n\n- Deploy it.\n\n'
             + (NOTE.replace('### Upgrade notes', '### Changed') if where == 'other-section' else ''))
    bringing = BRINGING + (NOTE if where == 'bringing-release' else '')
    older = '## [7.594.00] - 2026-12-14\n\n' + (NOTE if where == 'older-release' else '')
    changelog = _changelog(newer, bringing, older)
    if where == 'unreleased':
        changelog = changelog.replace('## [Unreleased]\n\n', '## [Unreleased]\n\n' + NOTE)
    assert script.lift_notes_missing(changelog) == [Q13]


def test_the_lift_asks_for_question_13_alone(script):
    assert [note for note, _phrases in script.LIFT_UPGRADE_NOTES] == [Q13]


def test_question_13s_note_still_describes_the_code():
    """LOCKSTEP: the note stands while the global MCP endpoint withholds the agents tools from a token routed into a
    workspace; the day it stops, the note is stale and goes."""
    assert 'agents_run' in mcp_global_handler.NOT_OFFERED_TO_A_WORKSPACE_TOKEN
