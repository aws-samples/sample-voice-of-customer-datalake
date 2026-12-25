"""The release that lifts ``run --apply`` tells the operator, in its Upgrade notes, that a routed MCP token loses the
agents tools (scripts/workspaces/migrate_cutover.py ``LIFT_UPGRADE_NOTES``, ``lift_notes_missing``;
docs/multi-workspace.md, "What is built").

After the move into default a deployment-wide MCP token routed into default loses the agents tools
(api/mcp_global_handler.py ``NOT_OFFERED_TO_A_WORKSPACE_TOKEN``). ``lift_notes_missing`` reads a CHANGELOG for that
note in its newest release's Upgrade notes; the synthetic cases below hold its rule, and the last case holds this
repository's 8.00.00 section, the release that brought the migration, to it. The operator-facing record of the loss is
docs/mcp.md ("After the move into default"), which the first test holds to the code.
"""
from __future__ import annotations

import re

import pytest

from api import mcp_global_handler
from shared.test.repo_paths import doc_paragraph, repo_root
from shared.test.test_migrate_cutover_paths import cutover_script  # noqa: F401 - the `script` fixture, shared

LOSS = 'routed MCP tokens lose the agents tools'


def _changelog(*sections: str) -> str:
    return '# Changelog\n\n## [Unreleased]\n\n' + ''.join(sections)


NOTE = ("### Upgrade notes\n\n- **Routed MCP tokens lose the agents tools:** after the move a deployment-wide MCP "
        "token routed into default no longer offers the agents tools; make a token in default for them.\n\n")
OLDER = '## [8.00.00] - 2026-12-24\n\nThe workspaces release.\n\n'


def test_the_mcp_doc_tells_the_operator_which_tools_a_token_in_default_loses():
    """docs/mcp.md's "After the move into default" names every tool a token made in a workspace is not offered, so the
    loss is documented for whoever deploys the move."""
    paragraph = doc_paragraph('mcp.md', '**After the move into default**')
    assert all(f'not offered `{tool}`' in paragraph for tool in mcp_global_handler.NOT_OFFERED_TO_A_WORKSPACE_TOKEN)


def test_the_newest_release_without_the_note_misses_it(script):
    lifting = '## [9.0.0] - 2027-01-01\n\nLifts run --apply.\n\n### Upgrade notes\n\n- Deploy it.\n\n'
    assert script.lift_notes_missing(_changelog(lifting, OLDER)) == [LOSS]


def test_the_note_in_the_newest_releases_upgrade_notes_names_it(script):
    lifting = '## [9.0.0] - 2027-01-01\n\nLifts run --apply.\n\n' + NOTE + '### Security\n\n- One.\n\n'
    assert script.lift_notes_missing(_changelog(lifting, OLDER)) == []


def test_the_phrases_are_matched_case_insensitively(script):
    lifting = '## [9.0.0] - 2027-01-01\n\nLifts.\n\n' + NOTE.upper().replace('### UPGRADE NOTES', '### Upgrade notes')
    assert script.lift_notes_missing(_changelog(lifting)) == []


def test_the_phrases_split_across_two_sections_do_not_name_it(script):
    """Every phrase of a note in one Upgrade notes section: 'token' alone is common in this CHANGELOG."""
    lifting = ('## [9.0.0] - 2027-01-01\n\nLifts.\n\n### Changed\n\n- The default workspace.\n\n'
               '### Upgrade notes\n\n- A token loses the agents tools.\n\n')
    assert script.lift_notes_missing(_changelog(lifting)) == [LOSS]


@pytest.mark.parametrize('where', ['older-release', 'other-section', 'unreleased'])
def test_a_mention_outside_the_newest_releases_upgrade_notes_does_not_count(script, where):
    newest = ('## [9.0.0] - 2027-01-01\n\nLifts run --apply.\n\n### Upgrade notes\n\n- Deploy it.\n\n'
              + (NOTE.replace('### Upgrade notes', '### Changed') if where == 'other-section' else ''))
    older = OLDER + (NOTE if where == 'older-release' else '')
    changelog = _changelog(newest, older)
    if where == 'unreleased':
        changelog = changelog.replace('## [Unreleased]\n\n', '## [Unreleased]\n\n' + NOTE)
    assert script.lift_notes_missing(changelog) == [LOSS]


def test_a_changelog_with_no_release_misses_it(script):
    assert script.lift_notes_missing(_changelog()) == [LOSS]


def test_the_lift_asks_for_the_routed_token_note_alone(script):
    assert [note for note, _phrases in script.LIFT_UPGRADE_NOTES] == [LOSS]


def test_this_repositorys_8_00_00_upgrade_notes_carry_the_note(script):
    """The release that brought the migration says it in plain words: its section alone, read as the newest release,
    carries the note (a released section is never rewritten, so this holds after later releases)."""
    text = (repo_root().parent / 'CHANGELOG.md').read_text(encoding='utf-8')
    section = re.search(r'^## \[8\.00\.00\][^\n]*\n.*?(?=^## \[)', text, re.MULTILINE | re.DOTALL)
    assert section, "CHANGELOG.md has no 8.00.00 section"
    assert script.lift_notes_missing(_changelog(section.group(0))) == []


def test_the_note_still_describes_the_code():
    """LOCKSTEP: the note stands while the global MCP endpoint withholds the agents tools from a token routed into a
    workspace; the day it stops, the note is stale and goes."""
    assert 'agents_run' in mcp_global_handler.NOT_OFFERED_TO_A_WORKSPACE_TOKEN
