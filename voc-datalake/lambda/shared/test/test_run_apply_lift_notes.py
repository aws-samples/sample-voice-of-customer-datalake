"""The release that lifts ``run --apply`` names question 13 in its Upgrade notes (7.598.00, the owner's follow-up 4;
scripts/workspaces/migrate_cutover.py ``LIFT_UPGRADE_NOTES``, ``lift_notes_missing``; docs/multi-workspace.md (g)).

The owner accepted question 13 (2026-12-10 23:23, "1. accept"): after the move a deployment token routed into default
loses the agents tools (api/mcp_global_handler.py ``NOT_OFFERED_TO_A_WORKSPACE_TOKEN``), named in the upgrade notes of
the release that lifts ``run --apply``. That release does not exist yet, so the note is held here. While M3's command
line still refuses ``run --apply`` (``RUNS_AFTER_M3_2``) no release newer than the one that brought this check names
the note yet; once it does not, one of them must (the lifting release, or the one after it, never repeated after).
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import boto3
import pytest

from api import mcp_global_handler
from shared.test.repo_paths import repo_root
from shared.test.test_migrate_cutover_paths import cutover_script  # noqa: F401 - the `script` fixture, shared

CHANGELOG = repo_root().parent / 'CHANGELOG.md'
Q13 = 'question 13'


class _NoAws:
    """A boto3 session that never reaches AWS: any client it is asked for fails (a lifted path reads nothing real)."""

    def __init__(self, *_args: Any, region_name: str = '', **_kwargs: Any) -> None:
        self.region_name = region_name

    def client(self, *_args: Any, **_kwargs: Any) -> Any:
        raise RuntimeError('no AWS in this test')

    def resource(self, *_args: Any, **_kwargs: Any) -> Any:
        raise RuntimeError('no AWS in this test')


def _run_apply_refused(script, monkeypatch, tmp_path: Path) -> bool:
    """Whether M3's command line still refuses ``run --apply --hold`` before any read (``RUNS_AFTER_M3_2``): any other
    report (an answer, another refusal, an error past the refusal) counts as lifted. Nothing can reach AWS."""
    def never(*_args: Any, **_kwargs: Any) -> Any:
        raise RuntimeError('the stacks were read')

    monkeypatch.setattr(boto3.session, 'Session', _NoAws)
    monkeypatch.setattr(script.m1, 'read_deployment', never)
    monkeypatch.setattr(script.m1, 'checkout_commit', lambda: ('abc1234', True))
    path = tmp_path / f'report-{len(list(tmp_path.iterdir()))}.json'  # main never overwrites a report
    script.main(['run', '--apply', '--hold', '--region', 'us-west-2', '--report', str(path)])
    return json.loads(path.read_text()).get('reason') == script.RUNS_AFTER_M3_2


def _changelog(*sections: str) -> str:
    return '# Changelog\n\n## [Unreleased]\n\n' + ''.join(sections)


NOTE = ("### Upgrade notes\n\n- **Routed MCP tokens lose the agents tools** (question 13): after the move a deployment "
        "token routed into default no longer offers the agents tools; make a token in default for them.\n\n")
BRINGING = '## [7.598.00] - 2026-12-15\n\nAdds `LIFT_UPGRADE_NOTES`.\n\n'


def test_the_release_that_lifts_run_apply_names_its_upgrade_notes(script, monkeypatch, tmp_path):
    missing = script.lift_notes_missing(CHANGELOG.read_text(encoding='utf-8'))
    if _run_apply_refused(script, monkeypatch, tmp_path):
        assert missing == [Q13]  # not lifted yet: no release names it early
    else:
        assert missing == []


def test_a_lift_is_seen_today_refused_and_lifted_when_the_refusal_goes(script, monkeypatch, tmp_path):
    """The check above only bites if it can tell a lift: today the refusal stands; with ``run_apply_refused`` gone (a
    lifted ``run --apply`` goes on to read the stacks) it is seen as lifted."""
    assert _run_apply_refused(script, monkeypatch, tmp_path) is True
    monkeypatch.setattr(script, 'run_apply_refused', lambda _now: script.m1.read_deployment(None, ''))
    assert _run_apply_refused(script, monkeypatch, tmp_path) is False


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
