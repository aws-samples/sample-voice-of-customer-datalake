"""The CLI end to end on a planted repository: check, baseline, register, brief, accept, reject, the base branch."""
from __future__ import annotations

import hashlib
import io
import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import planted
import pytest
from feature_gate import checks, cli, records, registry, resolve, verdict

REF = planted.REF


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ('FEATURE_GATE_SESSION', 'FEATURE_GATE_BASE_REF', 'FEATURE_GATE_ESCALATIONS', 'GITHUB_ACTIONS',
                 'GITHUB_EVENT_NAME'):
        monkeypatch.delenv(name, raising=False)


run = planted.run
out_of = planted.out_of


def entry_of(repo: Path, item_id: str, layer: str) -> dict[str, Any]:
    return registry.load(repo).by_id[item_id][layer][0]


def set_item(repo: Path, item_id: str, **change: Any) -> None:
    reg = registry.load(repo)
    reg.by_id[item_id].update(change)
    registry.save(repo, reg)


def test_check_fails_before_the_baseline_and_passes_after_it(repo: Path, capsys: pytest.CaptureFixture[str]):
    assert run(repo, 'check') == 1
    out = out_of(capsys)
    assert '6.05.00: new gap unit (register an accepted test or a reviewed exemption)' in out
    assert 'no docs/feature-tests/allowed-gaps.json: run' in out
    assert run(repo, 'baseline', '--init') == 0
    assert 'allowed gaps: 5' in out_of(capsys)
    assert run(repo, 'check') == 0
    assert out_of(capsys).endswith('3 items, 0 tests registered (0 accepted), 5 gaps: ok\n')


def test_baseline_init_runs_once(repo: Path, capsys: pytest.CaptureFixture[str]):
    assert run(repo, 'baseline', '--init') == 0
    assert run(repo, 'baseline', '--init') == 2
    assert 'already exists: the baseline is written once' in out_of(capsys)


def test_a_release_with_no_registry_item_fails_the_check(repo: Path, capsys: pytest.CaptureFixture[str]):
    planted.write_registry(repo, planted.default_items() | {'phase3-switch': []})
    run(repo, 'baseline', '--init')
    assert run(repo, 'check') == 1
    assert '7.76.00: a CHANGELOG release with no registry item' in out_of(capsys)


def test_an_item_in_the_wrong_slice_file_fails(repo: Path, capsys: pytest.CaptureFixture[str]):
    planted.write_registry(repo, planted.default_items() | {'phase3a-4': [planted.item('6.06.00', 'fix')]})
    run(repo, 'baseline', '--init')
    assert run(repo, 'check') == 1
    assert '6.06.00: belongs in docs/feature-tests/phase1-2.json' in out_of(capsys)


def test_a_plans_item_in_its_versions_slice_file_fails(repo: Path, capsys: pytest.CaptureFixture[str]):
    kb = planted.item('7.114.00', 'fix', aliases=['7.114.0', 'KB-1'])
    planted.write_registry(repo, planted.default_items() | {'phase3-switch': [planted.item('7.76.00', 'feature'), kb]})
    run(repo, 'baseline', '--init')
    assert run(repo, 'check') == 1
    assert '7.114.00: belongs in docs/feature-tests/code-kb.json' in out_of(capsys)


def test_a_released_version_cannot_be_planned(repo: Path, capsys: pytest.CaptureFixture[str]):
    run(repo, 'baseline', '--init')
    set_item(repo, '7.76.00', status='planned')
    assert run(repo, 'check') == 1
    assert '7.76.00: a planned item takes a plan id (lowercase words), never a release number' in out_of(capsys)


def test_a_planned_item_never_takes_a_release_number_even_unreleased(repo: Path, capsys: pytest.CaptureFixture[str]):
    planted.write_registry(repo, planted.default_items() | {
        'phase3-switch': [planted.item('7.76.00', 'feature'), planted.item('7.110.00', 'no-behaviour', status='planned')]})
    run(repo, 'baseline', '--init')
    assert run(repo, 'check') == 1
    assert '7.110.00: a planned item takes a plan id (lowercase words), never a release number' in out_of(capsys)


def test_a_release_first_registered_as_planned_takes_the_new_items_floor(repo: Path,
                                                                        capsys: pytest.CaptureFixture[str]):
    """Step 1 landed a planned 7.75.01 of kind no-behaviour; step 2 ships it done with a "Tooling only:" intro."""
    run(repo, 'baseline', '--init')
    base = planted.base_from(repo)
    step1 = planted.default_items() | {'product-7.5x-7.7x': [planted.item('7.75.01', 'no-behaviour', status='planned')]}
    planted.write_registry(repo, step1)
    base['docs/feature-tests/product-7.5x-7.7x.json'] = (repo / 'docs/feature-tests/product-7.5x-7.7x.json').read_text()
    planted.write_registry(repo, planted.default_items())
    out = check_with(repo, planted.FakeGit(base=base), capsys)[1]
    assert '7.75.01: kind feature -> no-behaviour needs a reviewed decision record' in out


def test_seed_adds_the_missing_releases(repo: Path, capsys: pytest.CaptureFixture[str]):
    planted.write_registry(repo, {})
    assert run(repo, 'seed') == 0
    assert 'seeded 3 item(s)' in out_of(capsys)
    assert [it['id'] for it in registry.load(repo).items] == ['6.05.00', '7.75.01', '7.76.00']
    assert run(repo, 'seed') == 0
    assert 'seeded 0 item(s)' in out_of(capsys)


def register(repo: Path, item_id: str, test_id: str, session: str | None = 'h2/a') -> int:
    return run(repo, 'register', item_id, test_id, *(['--session', session] if session else []))


def test_register_records_a_resolved_test_with_its_digest(repo: Path):
    assert register(repo, '7.76.00', planted.PYTEST_ID) == 0
    got = entry_of(repo, '7.76.00', 'unit')
    assert got == {'runner': 'pytest', 'node': planted.PYTEST_ID, 'written_by': 'h2/a', 'accepted_by': None,
                   'accepted_at': None, 'digest': resolve.resolve(repo, got).digest, 'verdict': None, 'rejections': []}
    assert register(repo, '7.76.00', planted.SPEC_ID) == 0
    assert entry_of(repo, '7.76.00', 'e2e')['runner'] == 'playwright'


def test_register_drives_names_the_files_a_test_runs(repo: Path, capsys: pytest.CaptureFixture[str]):
    planted.write(repo, 'voc-datalake/scripts/run_check.sh', 'echo one\n')
    assert run(repo, 'register', '7.76.00', planted.PYTEST_ID, '--session', 'h2/a',
               '--drives', 'voc-datalake/scripts/run_check.sh') == 0, out_of(capsys)
    got = entry_of(repo, '7.76.00', 'unit')
    assert got['drives'] == ['voc-datalake/scripts/run_check.sh']
    assert 'voc-datalake/scripts/run_check.sh' in resolve.resolve(repo, got).files
    assert got['digest'] == resolve.resolve(repo, got).digest
    assert run(repo, 'register', '7.76.00', planted.SPEC_ID, '--session', 'h2/a',
               '--drives', 'voc-datalake/scripts/nowhere.sh') == 2
    assert 'drives voc-datalake/scripts/nowhere.sh, which is no file of the repository' in out_of(capsys)


@pytest.mark.parametrize(('drives', 'problem'), [
    ('voc-datalake/scripts/run_check.sh', 'drives must be a list of repository paths'),
    ([], 'drives must be a list of repository paths'),
    (['voc-datalake/scripts/run_check.sh', 'voc-datalake/scripts/run_check.sh'], 'drives names a path twice'),
])
def test_check_refuses_a_drives_field_that_is_not_a_list_of_paths(drives: Any, problem: str):
    entry = {**resolve.entry_from_id(planted.PYTEST_ID), 'written_by': 'h2/a', 'accepted_by': None,
             'accepted_at': None, 'digest': 'd', 'verdict': None, 'rejections': [], 'drives': drives}
    assert problem in checks._entry_shape('unit', entry)


def test_a_drives_field_of_paths_is_a_known_key():
    entry = {**resolve.entry_from_id(planted.PYTEST_ID), 'written_by': 'h2/a', 'accepted_by': None,
             'accepted_at': None, 'digest': 'd', 'verdict': None, 'rejections': [],
             'drives': ['voc-datalake/scripts/run_check.sh']}
    assert checks._entry_shape('unit', entry) == []


def test_the_session_comes_from_the_environment_when_not_given(repo: Path, monkeypatch: pytest.MonkeyPatch,
                                                               capsys: pytest.CaptureFixture[str]):
    assert register(repo, '7.76.00', planted.PYTEST_ID, session=None) == 2
    assert 'no session: pass --session or set FEATURE_GATE_SESSION' in out_of(capsys)
    monkeypatch.setenv('FEATURE_GATE_SESSION', 'h7/x')
    assert register(repo, '7.76.00', planted.PYTEST_ID, session=None) == 0
    assert entry_of(repo, '7.76.00', 'unit')['written_by'] == 'h7/x'


def test_register_refuses_a_skipped_test_and_a_second_copy(repo: Path, capsys: pytest.CaptureFixture[str]):
    skipped = 'voc-datalake/lambda/api/test/test_widget.py::TestWidget::test_skipped'
    assert register(repo, '7.76.00', skipped) == 2
    assert 'test_skipped is marked skip' in out_of(capsys)
    assert register(repo, '7.76.00', planted.PYTEST_ID) == 0
    assert register(repo, '7.76.00', planted.PYTEST_ID) == 2
    assert 'is already registered for 7.76.00' in out_of(capsys)


def test_brief_gives_the_section_the_test_and_the_command_and_nothing_from_the_author(
        repo: Path, capsys: pytest.CaptureFixture[str]):
    register(repo, '7.76.00', planted.PYTEST_ID, session='author-session-42/x')
    capsys.readouterr()
    assert run(repo, 'brief', '7.76.00', planted.PYTEST_ID) == 0
    out = out_of(capsys)
    for part in ('## [7.76.00] - 2026-11-26', '- The count.', f'Test: {planted.PYTEST_ID}',
                 f'Command (from the repository root): {resolve.command(resolve.entry_from_id(planted.PYTEST_ID))}',
                 'docs/test-verdicts/TEMPLATE.md', f'Verdict file: {verdict.verdict_path("7.76.00", "pytest", planted.PYTEST_ID)}'):
        assert part in out, part
    assert 'author-session-42' not in out


def verdict_for(repo: Path, item_id: str = '7.76.00', test: str = planted.PYTEST_ID, **change: Any) -> str:
    entry = next(e for layer in ('unit', 'e2e') for e in registry.load(repo).by_id[item_id][layer]
                 if resolve.test_id(e) == test)
    args: dict[str, Any] = {'item_id': item_id, 'test': test, 'digest': resolve.resolve(repo, entry).digest,
                            'command': resolve.command(entry)}
    return planted.verdict_file(repo, item_id, entry['runner'], test, planted.verdict_text(**(args | change)))


def accept_setup(repo: Path, **change: Any) -> str:
    """Registers the pytest test as h2/a and writes a verdict for it (ACCEPT unless changed)."""
    register(repo, '7.76.00', planted.PYTEST_ID)
    return verdict_for(repo, **change)


def decide(repo: Path, action: str, path: str, session: str = 'eval-1/a', git: planted.FakeGit | None = None) -> int:
    return run(repo, action, '7.76.00', planted.PYTEST_ID, '--verdict', path, '--session', session, git=git)


def test_accept_records_the_evaluator_the_sha_and_the_verdict(repo: Path):
    path = accept_setup(repo)
    assert decide(repo, 'accept', path) == 0
    got = entry_of(repo, '7.76.00', 'unit')
    assert (got['accepted_by'], got['accepted_at'], got['verdict']) == ('eval-1/a', planted.SHA, path)


@pytest.mark.parametrize(('session', 'change', 'message'), [
    ('h2/a', {'evaluator': 'h2/a'}, "the evaluator h2/a is the author h2/a or the author's own sub-agent"),
    ('h2/sub-agent', {'evaluator': 'h2/sub-agent'}, "the evaluator h2/sub-agent is the author h2/a or the author's own sub-agent"),
    ('eval-2/a', {}, "the verdict's evaluator eval-1/a is not the session eval-2/a"),
    ('eval-1/a', {'author': 'h9/z'}, "the verdict's author h9/z is not the test's author h2/a"),
    ('eval-1/a', {'digest': 'b' * 64}, "the verdict's digest " + 'b' * 64 + " is not the test's"),
    ('eval-1/a', {'outcome': 'REJECT'}, 'the verdict is REJECT; this needs ACCEPT'),
    ('eval-1/a', {'sections': {'Red': ''}}, 'Red: no output of the test failing on the break'),
    ('eval-1/a', {'sha': 'HEAD'}, "sha: 'HEAD' is not a commit sha"),
    ('eval-1/a', {'sha': 'abcdef1'}, 'the sha abcdef1 is not a commit of this repository'),
])
def test_accept_refuses_the_author_and_missing_evidence(repo: Path, capsys: pytest.CaptureFixture[str],
                                                        session: str, change: dict[str, Any], message: str):
    path = accept_setup(repo, **change)
    capsys.readouterr()
    assert decide(repo, 'accept', path, session) == 2
    assert message in out_of(capsys)
    assert entry_of(repo, '7.76.00', 'unit')['accepted_by'] is None


def test_accept_refuses_a_sha_that_is_not_head_or_its_ancestor(repo: Path, capsys: pytest.CaptureFixture[str]):
    path = accept_setup(repo)
    git = planted.FakeGit(base={}, chain=(planted.BASE_SHA, planted.HEAD))
    assert decide(repo, 'accept', path, git=git) == 2
    assert f'the sha {planted.SHA} is not a commit of this repository' in out_of(capsys)


def test_accept_refuses_a_verdict_outside_its_place(repo: Path, capsys: pytest.CaptureFixture[str]):
    path = accept_setup(repo)
    moved = planted.write(repo, 'docs/elsewhere.md', (repo / path).read_text())
    assert decide(repo, 'accept', str(moved.relative_to(repo))) == 2
    assert f'the verdict file must be {path}' in out_of(capsys)


def accepted_and_baselined(repo: Path) -> None:
    assert decide(repo, 'accept', accept_setup(repo)) == 0
    assert run(repo, 'baseline', '--init') == 0


def test_check_holds_an_accepted_test_to_its_verdict_and_its_source(repo: Path, capsys: pytest.CaptureFixture[str]):
    accepted_and_baselined(repo)
    assert run(repo, 'check') == 0
    test_file = repo / 'voc-datalake/lambda/api/test/test_widget.py'
    test_file.write_text(test_file.read_text().replace('1 + 1 == 2', '2 == 2'))
    capsys.readouterr()
    assert run(repo, 'check') == 1
    assert "the verdict's digest" in out_of(capsys)


@pytest.mark.parametrize(('change', 'message'), [
    ({'accepted_by': 'h2/b'}, "the evaluator h2/b is the author h2/a or the author's own sub-agent"),
    ({'accepted_at': 'abcdef1234'}, f"accepted_at abcdef1234 is not the verdict's sha {planted.SHA}"),
    ({'written_by': 'eval-1/z'}, "the evaluator eval-1/a is the author eval-1/z or the author's own sub-agent"),
])
def test_check_catches_an_acceptance_edited_by_hand(repo: Path, capsys: pytest.CaptureFixture[str],
                                                    change: dict[str, Any], message: str):
    accepted_and_baselined(repo)
    reg = registry.load(repo)
    reg.by_id['7.76.00']['unit'][0].update(change)
    registry.save(repo, reg)
    capsys.readouterr()
    assert run(repo, 'check') == 1
    assert message in out_of(capsys)


def test_an_accepted_unit_shrinks_the_gaps(repo: Path, capsys: pytest.CaptureFixture[str]):
    run(repo, 'baseline', '--init')
    decide(repo, 'accept', accept_setup(repo))
    capsys.readouterr()
    assert run(repo, 'check') == 1
    assert '7.76.00: unit is no longer a gap' in out_of(capsys)
    assert run(repo, 'baseline', '--shrink') == 0
    assert 'allowed gaps: 4 (was 5)' in out_of(capsys)
    assert run(repo, 'check') == 0


def reject_file(repo: Path, n: int, **change: Any) -> str:
    """The n-th REJECT verdict of the registered pytest test, at its own path."""
    rel = verdict.reject_path('7.76.00', 'pytest', planted.PYTEST_ID, n)
    entry = entry_of(repo, '7.76.00', 'unit')
    args: dict[str, Any] = {'item_id': '7.76.00', 'test': planted.PYTEST_ID, 'outcome': 'REJECT',
                            'digest': resolve.resolve(repo, entry).digest, 'command': resolve.command(entry)}
    planted.write(repo, rel, planted.verdict_text(**(args | change)))
    return rel


def reject_twice(repo: Path) -> None:
    register(repo, '7.76.00', planted.PYTEST_ID)
    assert decide(repo, 'reject', reject_file(repo, 1, checks={'fails_on_break': False})) == 0
    assert entry_of(repo, '7.76.00', 'unit').get('needs_rewrite') is None
    assert decide(repo, 'reject', reject_file(repo, 2, evaluator='eval-2/b'), 'eval-2/b') == 0


def test_a_reject_goes_to_its_numbered_path(repo: Path, capsys: pytest.CaptureFixture[str]):
    register(repo, '7.76.00', planted.PYTEST_ID)
    wrong = reject_file(repo, 2)
    assert decide(repo, 'reject', wrong) == 2
    assert f'the verdict file must be {verdict.reject_path("7.76.00", "pytest", planted.PYTEST_ID, 1)}' in out_of(capsys)


def test_check_counts_the_reject_files_against_the_rejections(repo: Path, capsys: pytest.CaptureFixture[str]):
    register(repo, '7.76.00', planted.PYTEST_ID)
    decide(repo, 'reject', reject_file(repo, 1))
    run(repo, 'baseline', '--init')
    assert run(repo, 'check') == 0
    reject_file(repo, 2)
    capsys.readouterr()
    assert run(repo, 'check') == 1
    assert f'7.76.00: {planted.PYTEST_ID}: 2 REJECT verdict file(s), 1 rejection(s) recorded' in out_of(capsys)


def test_a_second_reject_asks_for_a_rewrite_and_records_the_escalation(repo: Path, tmp_path_factory: pytest.TempPathFactory,
                                                                       monkeypatch: pytest.MonkeyPatch,
                                                                       capsys: pytest.CaptureFixture[str]):
    ledger = tmp_path_factory.mktemp('briefs') / 'escalations.md'
    monkeypatch.setenv('FEATURE_GATE_ESCALATIONS', str(ledger))
    reject_twice(repo)
    got = entry_of(repo, '7.76.00', 'unit')
    assert [r['by'] for r in got['rejections']] == ['eval-1/a', 'eval-2/b']
    assert got['needs_rewrite'] is True
    line = ('escalate: voc-datalake/lambda/api/test/test_widget.py::TestWidget::test_counts: rejected twice for '
            '7.76.00; a rewrite session makes the code testable')
    assert line in out_of(capsys)
    assert ledger.read_text() == line + '\n'


REWRITE_REL = f'docs/test-verdicts/7.76.00/{records.rewrite_name(planted.PYTEST_ID)}'


def rewrite_reviewed(repo: Path, reviewer: str = 'eval-9/x') -> int:
    assert run(repo, 'propose-change', '7.76.00', '--rewrite', planted.PYTEST_ID, '--reason', 'The code was split.',
               '--session', 'h2/a') == 0
    return run(repo, 'review-change', '7.76.00', '--rewrite', planted.PYTEST_ID, '--sha', planted.SHA, '--tree',
               planted.TREE, '--session', reviewer)


def test_a_test_rejected_twice_is_accepted_only_after_a_reviewed_rewrite(repo: Path, capsys: pytest.CaptureFixture[str]):
    reject_twice(repo)
    # Changing the test (or the code) is not enough: digests say nothing of who judged the rewrite.
    test_file = repo / 'voc-datalake/lambda/api/test/test_widget.py'
    test_file.write_text(test_file.read_text().replace('1 + 1 == 2', '1 + 1 == 2  # rewritten'))
    path = verdict_for(repo, evaluator='eval-3/c')
    capsys.readouterr()
    assert decide(repo, 'accept', path, 'eval-3/c') == 2
    assert (f'{planted.PYTEST_ID} needs a rewrite: a reviewed `rewrite {planted.PYTEST_ID}` record ({REWRITE_REL}) '
            'clears it') in out_of(capsys)
    assert rewrite_reviewed(repo, reviewer='h2/b') == 2
    assert "the reviewer h2/b shares the proposer h2/a's root" in out_of(capsys)
    assert rewrite_reviewed(repo) == 0
    assert decide(repo, 'accept', path, 'eval-3/c') == 0
    assert 'needs_rewrite' not in entry_of(repo, '7.76.00', 'unit')


def test_check_refuses_an_acceptance_after_two_rejects_without_a_reviewed_rewrite(repo: Path,
                                                                                 capsys: pytest.CaptureFixture[str]):
    reject_twice(repo)
    rewrite_reviewed(repo)
    decide(repo, 'accept', verdict_for(repo, evaluator='eval-3/c'), 'eval-3/c')
    run(repo, 'baseline', '--init')
    assert run(repo, 'check') == 0
    (repo / REWRITE_REL).unlink()
    capsys.readouterr()
    assert run(repo, 'check') == 1
    assert (f'7.76.00: {planted.PYTEST_ID}: accepted after 2 REJECTs without a reviewed `rewrite {planted.PYTEST_ID}` '
            f'record ({REWRITE_REL})') in out_of(capsys)


def test_a_rejection_records_who_when_and_on_what(repo: Path):
    reject_twice(repo)
    last = entry_of(repo, '7.76.00', 'unit')['rejections'][-1]
    assert set(last) == {'by', 'at', 'digest', 'reasons'}   # nothing hashed from the break's paths (S-1, Q-5)


def test_reject_refuses_the_author(repo: Path, capsys: pytest.CaptureFixture[str]):
    register(repo, '7.76.00', planted.PYTEST_ID)
    assert decide(repo, 'reject', reject_file(repo, 1, evaluator='h2/b'), 'h2/b') == 2
    assert "the evaluator h2/b is the author h2/a" in out_of(capsys)


def test_the_escalations_file_is_never_reached_through_a_link(repo: Path, tmp_path_factory: pytest.TempPathFactory,
                                                             monkeypatch: pytest.MonkeyPatch,
                                                             capsys: pytest.CaptureFixture[str]):
    folder = tmp_path_factory.mktemp('briefs')
    (folder / 'escalations.md').symlink_to(folder / 'elsewhere.md')
    monkeypatch.setenv('FEATURE_GATE_ESCALATIONS', str(folder / 'escalations.md'))
    reject_twice(repo)
    assert 'cannot append to' in out_of(capsys)
    assert not (folder / 'elsewhere.md').exists()


# ---- the base branch ----

def based(repo: Path) -> planted.FakeGit:
    """Baselined, and the tree as it is now is the base branch's."""
    assert run(repo, 'baseline', '--init') == 0
    return planted.FakeGit(base=planted.base_from(repo))


def check_with(repo: Path, git: planted.FakeGit, capsys: pytest.CaptureFixture[str], *extra: str,
               now: datetime = planted.NOW) -> tuple[int, str]:
    capsys.readouterr()
    code = run(repo, 'check', *extra, git=git, now=now)
    return code, out_of(capsys)


def test_a_missing_base_ref_is_told_apart_from_an_absent_file(repo: Path, capsys: pytest.CaptureFixture[str],
                                                              monkeypatch: pytest.MonkeyPatch):
    run(repo, 'baseline', '--init')
    code, out = check_with(repo, planted.FakeGit(base={}), capsys)
    assert (code, 'WARNING' in out) == (0, False)
    code, out = check_with(repo, planted.FakeGit(base=None), capsys)
    assert code == 0
    assert f'WARNING: the base ref {REF} does not exist here' in out
    code, out = check_with(repo, planted.FakeGit(base=None), capsys, '--strict-base')
    assert code == 1
    assert f'the base ref {REF} does not exist (--strict-base or CI): fetch it' in out
    monkeypatch.setenv('GITHUB_ACTIONS', 'true')
    assert check_with(repo, planted.FakeGit(base=None), capsys)[0] == 1


@pytest.mark.parametrize('ref', ['-x', '--upload-pack=x', 'a b', 'a..b'])
def test_a_base_ref_that_could_be_an_option_is_refused(repo: Path, monkeypatch: pytest.MonkeyPatch,
                                                       capsys: pytest.CaptureFixture[str], ref: str):
    monkeypatch.setenv('FEATURE_GATE_BASE_REF', ref)
    assert run(repo, 'check') == 2
    assert 'is not a branch or ref name' in out_of(capsys)


def decision(repo: Path, item_id: str, change: str, **kw: Any) -> None:
    planted.write(repo, verdict.record_path(item_id, 'decision.md'), planted.record_text(item_id=item_id, change=change, **kw))


def test_a_lower_kind_needs_a_reviewed_decision(repo: Path, capsys: pytest.CaptureFixture[str]):
    git = based(repo)
    set_item(repo, '7.76.00', kind='plumbing')
    code, out = check_with(repo, git, capsys)
    assert code == 1
    assert '7.76.00: kind feature -> plumbing needs a reviewed decision record (docs/test-verdicts/7.76.00/decision.md)' in out
    decision(repo, '7.76.00', 'kind feature -> plumbing', proposed_by='h2/a', reviewer='h2/b')
    assert "the reviewer h2/b shares the proposer h2/a's root" in check_with(repo, git, capsys)[1]
    decision(repo, '7.76.00', 'kind feature -> plumbing')
    code, out = check_with(repo, git, capsys)
    assert 'decision' not in out
    assert '7.76.00: e2e is no longer a gap' in out
    run(repo, 'baseline', '--shrink', git=git)
    assert check_with(repo, git, capsys)[0] == 0


def test_a_higher_kind_needs_no_decision(repo: Path, capsys: pytest.CaptureFixture[str]):
    git = based(repo)
    set_item(repo, '7.75.01', kind='plumbing')
    code, out = check_with(repo, git, capsys)
    assert 'decision' not in out
    assert '7.75.01: new gap unit' in out
    assert code == 1


def test_a_removed_item_needs_a_reviewed_decision(repo: Path, capsys: pytest.CaptureFixture[str]):
    git = based(repo)
    planted.write_registry(repo, planted.default_items() | {'phase1-2': []})
    out = check_with(repo, git, capsys)[1]
    assert '6.05.00: removed needs a reviewed decision record' in out


def test_a_refined_item_carries_its_gaps_to_its_slices(repo: Path, capsys: pytest.CaptureFixture[str]):
    git = based(repo)
    slices = [planted.item('6.05.00/admins', 'feature'), planted.item('6.05.00/group', 'feature')]
    planted.write_registry(repo, planted.default_items() | {'phase1-2': slices})
    code, out = check_with(repo, git, capsys)
    assert code == 1
    assert '6.05.00: refine -> 6.05.00/admins (feature), 6.05.00/group (feature) needs a reviewed decision record' in out
    decision(repo, '6.05.00', 'refine -> 6.05.00/admins (feature), 6.05.00/group (feature)')
    code, out = check_with(repo, git, capsys)
    assert (code, out.splitlines()[-1]) == (0, 'feature_gate check: 4 items, 0 tests registered (0 accepted), 7 gaps: ok')
    assert run(repo, 'baseline', '--shrink', git=git) == 0
    assert set(planted.load_json(repo / 'docs/feature-tests/allowed-gaps.json')['gaps']) == {
        '6.05.00/admins', '6.05.00/group', '7.75.01', '7.76.00'}


def rejected_once_and_based(repo: Path) -> planted.FakeGit:
    register(repo, '7.76.00', planted.PYTEST_ID)
    decide(repo, 'reject', reject_file(repo, 1))
    return based(repo)


def edit_entry(repo: Path, item_id: str = '7.76.00', **change: Any) -> None:
    reg = registry.load(repo)
    reg.by_id[item_id]['unit'][0].update(change)
    registry.save(repo, reg)


@pytest.mark.parametrize(('change', 'message'), [
    ({'rejections': []}, "0 rejection(s), fewer than the base branch's 1"),
    ('reasons', "its rejections are not the base branch's followed by new ones (a REJECT is never rewritten)"),
    ({'written_by': 'h7/z'}, "written_by h7/z is not the base branch's h2/a (the author of a test never changes)"),
])
def test_an_entry_keeps_its_history_against_the_base_branch(repo: Path, capsys: pytest.CaptureFixture[str],
                                                            change: Any, message: str):
    git = rejected_once_and_based(repo)
    if change == 'reasons':
        rejections = entry_of(repo, '7.76.00', 'unit')['rejections']
        change = {'rejections': [rejections[0] | {'reasons': 'Fine after all.'}]}
    edit_entry(repo, **change)
    assert f'7.76.00: {planted.PYTEST_ID}: {message}' in check_with(repo, git, capsys)[1]


def test_a_refined_items_rejections_are_found_in_its_slices(repo: Path, capsys: pytest.CaptureFixture[str]):
    git = rejected_once_and_based(repo)
    entry = entry_of(repo, '7.76.00', 'unit')
    slices = [planted.item('7.76.00/a', 'feature', unit=[entry]), planted.item('7.76.00/b', 'feature')]
    planted.write_registry(repo, planted.default_items() | {'phase3-switch': slices})
    decision(repo, '7.76.00', 'refine -> 7.76.00/a (feature), 7.76.00/b (feature)')
    out = check_with(repo, git, capsys)[1]
    assert 'rejection' not in out
    # A reviewed refine also lets the rejected test go; without that record it is refused.
    slices[0]['unit'] = []
    planted.write_registry(repo, planted.default_items() | {'phase3-switch': slices})
    assert 'rejection' not in check_with(repo, git, capsys)[1]
    (repo / 'docs/test-verdicts/7.76.00/decision.md').unlink()
    out = check_with(repo, git, capsys)[1]
    assert f'7.76.00: {planted.PYTEST_ID}: its 1 rejection(s) left the registry' in out


# ---- the seeded kind ----

def test_a_kind_below_the_seeded_one_needs_a_decision_without_any_base(repo: Path, capsys: pytest.CaptureFixture[str]):
    run(repo, 'baseline', '--init')
    set_item(repo, '7.76.00', kind='plumbing')
    out = check_with(repo, planted.FakeGit(base={}), capsys)[1]
    assert '7.76.00: kind feature -> plumbing needs a reviewed decision record (docs/test-verdicts/7.76.00/decision.md)' in out


def test_a_slice_item_takes_its_versions_seeded_kind(repo: Path, capsys: pytest.CaptureFixture[str]):
    planted.write_registry(repo, planted.default_items() | {'phase1-2': [planted.item('6.05.00/x', 'fix')]})
    run(repo, 'baseline', '--init')
    out = check_with(repo, planted.FakeGit(base={}), capsys)[1]
    assert '6.05.00/x: kind feature -> fix needs a reviewed decision record (docs/test-verdicts/6.05.00/x/decision.md)' in out


def test_a_refine_names_its_slices_kinds_and_covers_them(repo: Path, capsys: pytest.CaptureFixture[str]):
    git = based(repo)
    slices = [planted.item('6.05.00/a', 'feature'), planted.item('6.05.00/b', 'plumbing')]
    planted.write_registry(repo, planted.default_items() | {'phase1-2': slices})
    decision(repo, '6.05.00', 'refine -> 6.05.00/a (feature), 6.05.00/b (feature)')
    out = check_with(repo, git, capsys)[1]
    assert ("6.05.00: refine -> 6.05.00/a (feature), 6.05.00/b (plumbing) needs a reviewed decision record "
            "(docs/test-verdicts/6.05.00/decision.md): the record docs/test-verdicts/6.05.00/decision.md says") in out
    decision(repo, '6.05.00', 'refine -> 6.05.00/a (feature), 6.05.00/b (plumbing)')
    out = check_with(repo, git, capsys)[1]
    assert 'decision' not in out


# ---- propose-change / review-change ----

def propose(repo: Path, change: str = 'kind feature -> plumbing', session: str = 'h2/a') -> int:
    return run(repo, 'propose-change', '7.76.00', '--change', change, '--reason', 'It adds no route.', '--session', session)


def review_change(repo: Path, session: str = 'eval-1/a', sha: str = planted.SHA,
                  git: planted.FakeGit | None = None) -> int:
    return run(repo, 'review-change', '7.76.00', '--sha', sha, '--tree', planted.TREE, '--session', session, git=git)


def test_a_change_is_proposed_by_one_session_and_reviewed_by_another(repo: Path, capsys: pytest.CaptureFixture[str]):
    git = based(repo)
    set_item(repo, '7.76.00', kind='plumbing')
    assert propose(repo) == 0
    record = verdict.parse((repo / 'docs/test-verdicts/7.76.00/decision.md').read_text())
    assert (record.front['change'], record.front['proposed_by'], record.front['reviewer']) == (
        'kind feature -> plumbing', 'h2/a', '')
    assert 'decision' in check_with(repo, git, capsys)[1]   # proposed, not reviewed
    assert review_change(repo, session='h2/b') == 2
    assert "the reviewer h2/b shares the proposer h2/a's root" in out_of(capsys)
    assert review_change(repo) == 0
    assert 'decision' not in check_with(repo, git, capsys)[1]


def proposed_record(repo: Path) -> tuple[planted.FakeGit, Path, str, str]:
    """Based, 7.76.00 lowered to plumbing and that change proposed (unreviewed): the git, the decision record's path,
    its front matter's lines and its body."""
    git = based(repo)
    set_item(repo, '7.76.00', kind='plumbing')
    assert propose(repo) == 0
    rel = repo / 'docs/test-verdicts/7.76.00/decision.md'
    front, body = rel.read_text().split('---\n', 2)[1:]
    return git, rel, front, body


def test_review_change_keeps_every_section_of_the_record(repo: Path, capsys: pytest.CaptureFixture[str]):
    """An evaluator's own section (a ``## Review`` beside the proposer's ``## Reasons``) survives the review that
    signs the record, and the restore of a refused one: the record is written back whole, never as Reasons alone."""
    git, rel, front, body = proposed_record(repo)
    # A note above Reasons, then Reasons, then two sections of the reviewer's own, in that order.
    body = '\n## Context\n\nBefore the proposal.\n' + body + (
        '\n## Review\n\nRe-ran the four seam-off tests on the change: green.\n\n## Seen\n\nThe registry diff.\n')
    rel.write_text(f'---\n{front}---\n{body}')
    before = rel.read_text()
    assert review_change(repo, session='h2/b') == 2   # refused: the record (LF, as the gate writes) is put back as read
    assert rel.read_text() == before
    assert review_change(repo) == 0
    signed = rel.read_text()
    assert signed.split('---\n', 2)[2] == body           # signing rewrites the front matter only
    record = verdict.parse(signed)
    assert (record.front['reviewer'], record.sections.get('Review'), record.sections.get('Reasons')) == (
        'eval-1/a', 'Re-ran the four seam-off tests on the change: green.', 'It adds no route.')
    assert list(record.sections) == ['Context', 'Reasons', 'Review', 'Seen']
    assert 'decision' not in check_with(repo, git, capsys)[1]


def test_review_change_ends_the_front_matter_where_the_parser_does(repo: Path):
    """A closing ``--- `` (a trailing space) ends the front matter for the parser; a later ``---`` rule in the body
    never does, so signing keeps every line after the first closing one, the rule and the sections around it too."""
    _, rel, front, body = proposed_record(repo)
    body = '\n## Context\n\nBefore the rule.\n\n---\n' + body
    rel.write_text(f'---\n{front}--- \n{body}')
    assert review_change(repo) == 0
    signed = rel.read_text()
    assert signed.split('\n', len(front.splitlines()) + 2)[-1] == body
    assert list(verdict.parse(signed).sections) == ['Context', 'Reasons']


def test_a_reviewed_sha_must_descend_from_the_base_branch(repo: Path, capsys: pytest.CaptureFixture[str]):
    old = 'a' * 40
    git = planted.FakeGit(base=planted.base_from(planted.plant(repo)), chain=(old, planted.BASE_SHA, planted.SHA, planted.HEAD))
    run(repo, 'baseline', '--init', git=git)
    set_item(repo, '7.76.00', kind='plumbing')
    propose(repo)
    assert review_change(repo, sha=old, git=git) == 2
    assert f"the sha {old} does not descend from the base branch's commit {planted.BASE_SHA}" in out_of(capsys)


def lowered_and_reviewed(repo: Path) -> planted.FakeGit:
    """Based, 7.76.00 lowered to plumbing, and that change proposed by h2/a and reviewed by eval-1/a."""
    git = based(repo)
    set_item(repo, '7.76.00', kind='plumbing')
    propose(repo)
    review_change(repo)
    return git


def test_a_decision_is_not_reused_after_the_base_moved(repo: Path, capsys: pytest.CaptureFixture[str]):
    git = lowered_and_reviewed(repo)
    assert 'decision' not in check_with(repo, git, capsys)[1]
    # Raised again, which lands as a later base; then lowered once more: the old record no longer holds.
    set_item(repo, '7.76.00', kind='feature')
    newer = 'c' * 40
    moved = planted.FakeGit(base=planted.base_from(repo), chain=(planted.BASE_SHA, planted.SHA, newer, planted.HEAD),
                            ref=newer)
    set_item(repo, '7.76.00', kind='plumbing')
    out = check_with(repo, moved, capsys)[1]
    assert f"the sha {planted.SHA} does not descend from the base branch's commit {newer}" in out


# ---- which base ----

def test_a_base_ref_at_head_compares_against_heads_parent(repo: Path, capsys: pytest.CaptureFixture[str]):
    run(repo, 'baseline', '--init')
    parent = planted.SHA
    before = planted.base_from(repo)
    set_item(repo, '7.75.01', kind='no-behaviour', status='done')
    set_item(repo, '7.76.00', kind='fix')
    # HEAD holds the tree as it is (the change committed, nothing on top), so the check goes through HEAD's parent.
    git = planted.FakeGit(base={}, chain=(planted.BASE_SHA, parent, planted.HEAD), ref=planted.HEAD,
                          files={parent: before, planted.HEAD: planted.base_from(repo)})
    out = check_with(repo, git, capsys)[1]
    assert f"the base ref {REF} is HEAD: comparing against HEAD's first parent {parent}" in out
    assert '7.76.00: kind feature -> fix needs a reviewed decision record' in out
    assert ['show', f'{parent}:docs/feature-tests/phase3-switch.json'] in git.calls


def _base_ref_at_head(repo: Path) -> tuple[planted.FakeGit, str]:
    """The base ref at HEAD, and HEAD holding the registry as it is on disk now (before the change the test makes)."""
    run(repo, 'baseline', '--init')
    at_head = planted.base_from(repo)
    git = planted.FakeGit(base={}, chain=(planted.BASE_SHA, planted.SHA, planted.HEAD), ref=planted.HEAD,
                          files={planted.SHA: at_head, planted.HEAD: at_head})
    return git, planted.SHA


def test_a_change_on_top_of_a_base_ref_at_head_is_compared_against_head(repo: Path,
                                                                        capsys: pytest.CaptureFixture[str]):
    """Locally, with the base ref at HEAD and a change staged on top (the registry differs from HEAD's), the change is
    what is checked: the base is HEAD itself, not its parent, so a release already in HEAD is not read as new."""
    git, _parent = _base_ref_at_head(repo)
    set_item(repo, '7.76.00', kind='fix')   # the change on top of HEAD
    out = check_with(repo, git, capsys)[1]
    assert f"the base ref {REF} is HEAD: comparing against HEAD's first parent" not in out
    assert ['show', f'{planted.HEAD}:docs/feature-tests/phase3-switch.json'] in git.calls
    assert '7.76.00: kind feature -> fix needs a reviewed decision record' in out


def test_in_ci_a_base_ref_at_head_always_compares_through_heads_parent(repo: Path,
                                                                       capsys: pytest.CaptureFixture[str],
                                                                       monkeypatch: pytest.MonkeyPatch):
    """CI checks out a commit, so nothing is ever on top of HEAD there: even if the files on disk read differently
    from HEAD's (an encoding, a checkout filter), the check goes through HEAD's parent and never compares HEAD with
    itself (which would let every change through)."""
    git, parent = _base_ref_at_head(repo)
    set_item(repo, '7.76.00', kind='fix')   # disk now differs from HEAD's files
    monkeypatch.setenv('GITHUB_ACTIONS', 'true')
    out = check_with(repo, git, capsys)[1]
    assert f"the base ref {REF} is HEAD: comparing against HEAD's first parent {parent}" in out


def test_base_takes_a_sha_for_the_batch_gate(repo: Path, capsys: pytest.CaptureFixture[str]):
    run(repo, 'baseline', '--init')
    git = planted.FakeGit(base=None, files={planted.BASE_SHA: planted.base_from(repo)})
    set_item(repo, '7.76.00', kind='fix')
    code, out = check_with(repo, git, capsys, '--base', planted.BASE_SHA)
    assert 'WARNING' not in out
    assert '7.76.00: kind feature -> fix needs a reviewed decision record' in out
    assert code == 1
    assert run(repo, 'check', '--base', 'not-a-sha', git=git) == 2


# ---- exemptions ----

def exempt(repo: Path, kind: str = 'no-user-flow', layer: str = 'e2e', session: str = 'h2/a') -> int:
    return run(repo, 'exempt', '7.76.00', '--layer', layer, '--kind', kind, '--reason', 'No page shows it.',
               '--session', session)


def review(repo: Path, session: str = 'eval-1/a', change: str | None = None, **kw: Any) -> int:
    rel = verdict.record_path('7.76.00', 'exemption.md')
    change = change or records.exemption_change(registry.load(repo).by_id['7.76.00']['exemption'])
    planted.write(repo, rel, planted.record_text(item_id='7.76.00', change=change, reviewer=session, **kw))
    return run(repo, 'review-exemption', '7.76.00', '--record', rel, '--session', session)


def test_an_exemption_counts_once_another_session_reviewed_it(repo: Path, capsys: pytest.CaptureFixture[str]):
    run(repo, 'baseline', '--init')
    assert exempt(repo) == 0
    assert registry.load(repo).by_id['7.76.00']['exemption'] == {
        'layer': 'e2e', 'kind': 'no-user-flow', 'reason': 'No page shows it.', 'proposed_by': 'h2/a',
        'reviewed_by': None, 'reviewed_at': None}
    assert run(repo, 'check') == 0   # proposed only: the gap stays
    assert review(repo, session='h2/b') == 2
    assert "the reviewer h2/b shares the proposer h2/a's root" in out_of(capsys)
    assert review(repo) == 0
    assert registry.load(repo).by_id['7.76.00']['exemption']['reviewed_by'] == 'eval-1/a'
    capsys.readouterr()
    assert run(repo, 'check') == 1
    assert '7.76.00: e2e is no longer a gap' in out_of(capsys)


REASON = hashlib.sha256(b'No page shows it.').hexdigest()[:12]
ANOTHER = hashlib.sha256(b'Another reason.').hexdigest()[:12]


@pytest.mark.parametrize(('field', 'value', 'now'), [
    ('kind', 'live-only', f'exemption e2e live-only {REASON}'),
    ('reason', 'Another reason.', f'exemption e2e no-user-flow {ANOTHER}'),
])
def test_an_exemption_changed_after_its_review_fails(repo: Path, capsys: pytest.CaptureFixture[str],
                                                     field: str, value: str, now: str):
    run(repo, 'baseline', '--init')
    exempt(repo)
    review(repo)
    reg = registry.load(repo)
    reg.by_id['7.76.00']['exemption'][field] = value
    registry.save(repo, reg)
    capsys.readouterr()
    assert run(repo, 'check') == 1
    assert (f"7.76.00: exemption: the record docs/test-verdicts/7.76.00/exemption.md says 'exemption e2e no-user-flow "
            f"{REASON}', not '{now}'") in out_of(capsys)


def test_checked_elsewhere_closes_no_gap_and_is_listed(repo: Path, capsys: pytest.CaptureFixture[str]):
    run(repo, 'baseline', '--init')
    exempt(repo, kind='platform-only', layer='all')
    assert review(repo) == 0
    assert run(repo, 'check') == 0
    capsys.readouterr()
    run(repo, 'stats')
    rows = {line.split()[0]: line.split()[1:] for line in out_of(capsys).splitlines()}
    assert rows['kind'] == ['items', 'proven', 'gaps', 'exempt', 'elsewhere', 'uncertain']
    assert rows['feature'] == ['2', '0', '4', '0', '1', '0']


def test_stats_counts_items_proven_and_gaps_per_kind(repo: Path, capsys: pytest.CaptureFixture[str]):
    assert run(repo, 'stats', '--section', 'docs/feature-tests/phase1-2.json') == 0
    lines = out_of(capsys).splitlines()
    assert lines[1].split() == ['feature', '1', '0', '2', '0', '0', '0']
    assert lines[-1].split() == ['total', '1', '0', '2', '0', '0', '0']


def test_run_is_a_stub_that_says_what_it_would_run(repo: Path, capsys: pytest.CaptureFixture[str]):
    register(repo, '7.76.00', planted.PYTEST_ID)
    assert run(repo, 'run', '--sha', planted.SHA) == 3
    out = out_of(capsys)
    assert 'not built yet' in out
    assert '  pytest: 1\n  vitest: 0\n  playwright: 0' in out


# ---- cycle 2, round 2: the backstop ----

NO_SECTION = 'release {v} has no CHANGELOG section in the form the gate reads'


def with_inserted(repo: Path, text: str) -> None:
    """``text`` placed just above the newest release heading."""
    changelog = repo / 'CHANGELOG.md'
    changelog.write_text(changelog.read_text().replace('## [7.76.00]', f'{text}\n\n## [7.76.00]', 1))


@pytest.mark.parametrize('trick', [
    '  ## [7.80.00] - 2026-11-28\n\nTooling only: hidden.',
    '##  [7.80.00] - 2026-11-28\n\nTooling only: hidden.',
    '[7.80.00] - 2026-11-28\n----------------------\n\nTooling only: hidden.',
    '<h2>[7.80.00] - 2026-11-28</h2>\n\nTooling only: hidden.',
    '- a list\n  ```\n## [7.80.00] - 2026-11-28\n  ```',
    '## v7.80.00 - 2026-11-28\n\nTooling only: hidden.',
    '## _7.80.00_ - 2026-11-28\n\nTooling only: hidden.',
])
def test_a_bumped_release_whose_section_the_reader_cannot_find_fails(repo: Path, capsys: pytest.CaptureFixture[str],
                                                                     trick: str):
    run(repo, 'baseline', '--init')
    with_inserted(repo, trick)
    git = planted.FakeGit(base={}, history=('7.80.0', '7.76.0', '6.5.0'))
    out = check_with(repo, git, capsys)[1]
    assert NO_SECTION.format(v='7.80.00') in out


@pytest.mark.parametrize('top', ['## [Unreleased] (voc-wiki)', '## [Unreleased]\n\n## [7.99.00] - 2026-11-28 (voc-wiki)'])
def test_a_suffix_at_the_top_cannot_switch_the_releases_off(repo: Path, capsys: pytest.CaptureFixture[str], top: str):
    run(repo, 'baseline', '--init')
    changelog = repo / 'CHANGELOG.md'
    changelog.write_text(changelog.read_text().replace('## [Unreleased]', top))
    git = planted.FakeGit(base={}, history=('7.76.0', '6.5.0'))
    code, out = check_with(repo, git, capsys)
    if '7.99.00' in top:   # it ends the line above every section: each bumped release has none
        assert NO_SECTION.format(v='7.76.00') in out
        assert NO_SECTION.format(v='6.05.00') in out
    else:                  # a suffixed [Unreleased] is still skipped: nothing changes
        only_the_pre_gate_history(code, out)


def only_the_pre_gate_history(code: int, out: str) -> None:
    """The planted line's numbers are all before the real gate (7.105.00): its first bump says so, and nothing else."""
    assert code == 1
    assert "is before the gate's (7.105.00)" in out
    assert out.rstrip().endswith('FAILED, 1 problem(s)')


def test_every_bumped_release_has_its_section(repo: Path, capsys: pytest.CaptureFixture[str]):
    run(repo, 'baseline', '--init')
    code, out = check_with(repo, planted.FakeGit(base={}, history=('7.76.0', '7.75.1', '6.5.0', '6.4.8')), capsys)
    only_the_pre_gate_history(code, out)
    assert 'no CHANGELOG section' not in out


def test_a_bump_with_no_section_and_a_skipped_version(repo: Path, capsys: pytest.CaptureFixture[str]):
    run(repo, 'baseline', '--init')
    # 7.77 was bumped and has no section; 7.78 was never bumped, so it is no release at all.
    out = check_with(repo, planted.FakeGit(base={}, history=('7.79.0', '7.77.0', '7.76.0')), capsys)[1]
    assert NO_SECTION.format(v='7.77.00') in out
    assert NO_SECTION.format(v='7.79.00') in out
    assert '7.78.00' not in out


@pytest.mark.parametrize('heading', ['## [7.105.00a] - 2026-11-28', '## [v7.105.00] - 2026-11-28',
                                     '## [7.105.000] - 2026-11-28', '## [07.105.00] - 2026-11-28'])
def test_a_malformed_bracketed_version_is_a_problem_not_a_crash(repo: Path, capsys: pytest.CaptureFixture[str],
                                                                heading: str):
    run(repo, 'baseline', '--init')
    with_inserted(repo, f'{heading}\n\nTooling only: x.')
    out = check_with(repo, planted.FakeGit(base={}), capsys)[1]
    assert f"CHANGELOG.md line 5: {heading!r} is not a release number (MAJOR.MM.PP)" in out


REJECT_REL = verdict.reject_path('7.76.00', 'pytest', planted.PYTEST_ID, 1)


@pytest.mark.parametrize(('where', 'change', 'message'), [
    # the rejection's own shape (q-1)
    ('entry', {'by': 'not a session'}, "rejection 1: by 'not a session' is not a session id"),
    ('entry', {'at': 'yesterday'}, "rejection 1: at 'yesterday' is not a commit sha"),
    ('entry', {'at': 'abc12'}, "rejection 1: at 'abc12' is not a commit sha"),
    ('entry', {'at': 'ABCDEF12'}, "rejection 1: at 'ABCDEF12' is not a commit sha"),
    ('entry', {'digest': 'short'}, "rejection 1: digest 'short' is not a sha256"),
    ('entry', {'code': {'../../etc/passwd': 'x'}}, "rejection 1: unknown key 'code'"),
    # its REJECT file says REJECT and names its by, at and digest (q-2)
    ('file', {'outcome': 'ACCEPT'}, f'{REJECT_REL} says ACCEPT, not REJECT'),
    ('file', {'evaluator': 'eval-7/q'}, f"{REJECT_REL} names the evaluator eval-7/q, not the rejection's eval-1/a"),
    ('file', {'sha': 'abcdef1'}, f"{REJECT_REL} names the sha abcdef1, not the rejection's {planted.SHA}"),
    ('file', {'digest': 'c' * 64}, f"{REJECT_REL} names the digest {'c' * 64}, not the rejection's"),
])
def test_each_rejection_and_its_reject_file_hold(repo: Path, capsys: pytest.CaptureFixture[str], where: str,
                                                 change: dict[str, Any], message: str):
    register(repo, '7.76.00', planted.PYTEST_ID)
    decide(repo, 'reject', reject_file(repo, 1))
    run(repo, 'baseline', '--init')
    if where == 'file':
        reject_file(repo, 1, **change)
    else:
        reg = registry.load(repo)
        reg.by_id['7.76.00']['unit'][0]['rejections'][0].update(change)
        registry.save(repo, reg)
    capsys.readouterr()
    assert run(repo, 'check') == 1
    assert f'7.76.00: {planted.PYTEST_ID}: {message}' in out_of(capsys)


@pytest.mark.parametrize('at', ['abcdef12', 'd' * 40])
def test_a_rejection_at_a_commit_unknown_here_holds(repo: Path, capsys: pytest.CaptureFixture[str], at: str):
    """A REJECT given in a helper's tree, at a commit that never reaches HEAD's line (the carry squashed it): its `at`
    is held to a sha's form only, and its REJECT file still names it."""
    register(repo, '7.76.00', planted.PYTEST_ID)
    decide(repo, 'reject', reject_file(repo, 1))
    run(repo, 'baseline', '--init')
    reject_file(repo, 1, sha=at)
    reg = registry.load(repo)
    reg.by_id['7.76.00']['unit'][0]['rejections'][0]['at'] = at
    registry.save(repo, reg)
    capsys.readouterr()
    code = run(repo, 'check')
    out = out_of(capsys)
    assert 'rejection 1' not in out
    assert code == 0, out
    reject_file(repo, 1, sha=planted.SHA)   # the REJECT file must still name the rejection's own sha
    capsys.readouterr()
    assert run(repo, 'check') == 1
    assert f"{REJECT_REL} names the sha {planted.SHA}, not the rejection's {at}" in out_of(capsys)


# ---- cycle 2, round 2 ----

@pytest.mark.parametrize(('event', 'side'), [('pull_request', 'pr'), ('push', 'HEAD'), (None, 'HEAD')])
def test_the_fork_uses_head2_only_for_a_pull_request(repo: Path, capsys: pytest.CaptureFixture[str],
                                                     monkeypatch: pytest.MonkeyPatch, event: str | None, side: str):
    run(repo, 'baseline', '--init')
    if event:
        monkeypatch.setenv('GITHUB_EVENT_NAME', event)
    pr_head = 'd' * 40
    git = planted.FakeGit(base=planted.base_from(repo), head2=pr_head, forks={pr_head: planted.SHA})
    check_with(repo, git, capsys)
    assert ['merge-base', planted.BASE_SHA, pr_head if side == 'pr' else 'HEAD'] in git.calls


@pytest.mark.parametrize(('files', 'message'), [
    ({'package.json': '{"version": "7.105.0"}\n'},
     f'the base {REF} has no registry, but its package.json version 7.105.0 is not before the gate (7.105.0)'),
    ({'docs/feature-tests/README.md': '# x\n'},
     f'the base {REF} has no registry, but it has docs/feature-tests/ (docs/feature-tests/README.md)'),
])
def test_bootstrap_only_from_a_base_before_the_gate(repo: Path, capsys: pytest.CaptureFixture[str],
                                                    files: dict[str, str], message: str):
    run(repo, 'baseline', '--init')
    code, out = check_with(repo, planted.FakeGit(base=files), capsys)
    assert code == 1
    assert message in out


def test_verdicts_and_records_are_never_read_through_a_link(repo: Path, capsys: pytest.CaptureFixture[str],
                                                            tmp_path_factory: pytest.TempPathFactory):
    path = accept_setup(repo)
    real = tmp_path_factory.mktemp('elsewhere') / 'verdict.md'
    real.write_text((repo / path).read_text())
    (repo / path).unlink()
    (repo / path).symlink_to(real)
    assert decide(repo, 'accept', path) == 2
    assert f'{path} is a link: the gate never reads a verdict or a record through one' in out_of(capsys)


# ---- cycle 2 ----

@pytest.mark.parametrize(('version', 'message'), [
    ('7.77.0', "package.json's version 7.77.00 is not a release of this line's CHANGELOG"),
    ('7.75.1', "package.json's version 7.75.01 is not this line's newest release (7.76.00)"),
    ('7.76', "package.json's version '7.76' is not MAJOR.MINOR.PATCH"),
])
def test_the_package_version_is_the_newest_release(repo: Path, capsys: pytest.CaptureFixture[str], version: str,
                                                   message: str):
    run(repo, 'baseline', '--init')
    planted.write(repo, 'package.json', f'{{"version": "{version}"}}\n')
    capsys.readouterr()
    assert run(repo, 'check') == 1
    assert message in out_of(capsys)


def test_a_release_hidden_from_the_line_fails_on_the_package_version(repo: Path, capsys: pytest.CaptureFixture[str]):
    run(repo, 'baseline', '--init')
    changelog = repo / 'CHANGELOG.md'
    changelog.write_text(changelog.read_text().replace(
        '## [Unreleased]\n', '## [Unreleased]\n\n## [7.77.00] - 2026-11-27 (voc-wiki)\n\nHidden.\n'))
    planted.write(repo, 'package.json', '{"version": "7.77.0"}\n')
    capsys.readouterr()
    assert run(repo, 'check') == 1
    assert "package.json's version 7.77.00 is not a release of this line's CHANGELOG" in out_of(capsys)


def test_a_new_items_lower_seed_needs_a_decision_once_the_base_has_a_registry(repo: Path,
                                                                              capsys: pytest.CaptureFixture[str]):
    run(repo, 'baseline', '--init')
    base = planted.base_from(repo)
    without = planted.default_items() | {'product-7.5x-7.7x': []}
    planted.write_registry(repo, without)
    base['docs/feature-tests/product-7.5x-7.7x.json'] = (repo / 'docs/feature-tests/product-7.5x-7.7x.json').read_text()
    planted.write_registry(repo, planted.default_items())
    out = check_with(repo, planted.FakeGit(base=base), capsys)[1]
    assert ('7.75.01: kind feature -> no-behaviour needs a reviewed decision record '
            '(docs/test-verdicts/7.75.01/decision.md)') in out
    # Bootstrap: a base without a registry yet takes the seeded kinds as they are.
    assert 'decision' not in check_with(repo, planted.FakeGit(base={}), capsys)[1]


def test_a_base_without_a_registry_compares_against_heads_parent_when_it_has_one(repo: Path,
                                                                                 capsys: pytest.CaptureFixture[str]):
    run(repo, 'baseline', '--init')
    git = planted.FakeGit(base={}, files={planted.BASE_SHA: {}, planted.SHA: planted.base_from(repo)})
    set_item(repo, '7.76.00', kind='fix')
    out = check_with(repo, git, capsys)[1]
    assert (f'the base {REF} has no registry yet; comparing against HEAD\'s first parent {planted.SHA}, '
            'which has one') in out
    assert '7.76.00: kind feature -> fix needs a reviewed decision record' in out


@pytest.mark.parametrize(('env', 'strict'), [
    ({'GITHUB_ACTIONS': 'true', 'GITHUB_EVENT_NAME': 'push'}, False),
    ({'GITHUB_ACTIONS': 'true', 'GITHUB_EVENT_NAME': 'pull_request'}, True),
    ({}, False),
])
def test_all_zeros_is_no_base_only_on_a_ci_push(repo: Path, capsys: pytest.CaptureFixture[str],
                                                monkeypatch: pytest.MonkeyPatch, env: dict[str, str], strict: bool):
    run(repo, 'baseline', '--init')
    monkeypatch.setenv('FEATURE_GATE_BASE_REF', '0' * 40)
    for name, value in env.items():
        monkeypatch.setenv(name, value)
    code, out = check_with(repo, planted.FakeGit(base=None), capsys)
    if env.get('GITHUB_EVENT_NAME') == 'push':
        assert (code, 'no base commit (the first push of a new branch)' in out) == (0, True)
    elif strict:
        assert code == 1
        assert 'the base ref is all zeros outside a push: no base to compare against' in out
    else:
        assert code == 0
        assert 'WARNING: the base ref is all zeros outside a push' in out


def test_a_rejected_test_leaves_only_with_a_reviewed_retire_record(repo: Path, capsys: pytest.CaptureFixture[str]):
    git = rejected_once_and_based(repo)
    reg = registry.load(repo)
    reg.by_id['7.76.00']['unit'] = []
    registry.save(repo, reg)
    rel = verdict.record_path('7.76.00', records.retire_name(planted.PYTEST_ID))
    out = check_with(repo, git, capsys)[1]
    assert (f'7.76.00: {planted.PYTEST_ID}: its 1 rejection(s) left the registry: a reviewed '
            f'`retire {planted.PYTEST_ID}` record ({rel}) lets a rejected test go') in out
    planted.write(repo, rel, planted.record_text(item_id='7.76.00', change=f'retire {planted.PYTEST_ID}'))
    out = check_with(repo, git, capsys)[1]
    assert 'rejection' not in out


def test_a_removed_items_decision_lets_its_rejected_tests_go(repo: Path, capsys: pytest.CaptureFixture[str]):
    git = rejected_once_and_based(repo)
    planted.write_registry(repo, planted.default_items() | {'phase3-switch': []})
    decision(repo, '7.76.00', 'removed')
    out = check_with(repo, git, capsys)[1]
    assert 'rejection' not in out


def test_propose_and_review_a_retire(repo: Path):
    rejected_once_and_based(repo)
    assert run(repo, 'propose-change', '7.76.00', '--retire', planted.PYTEST_ID, '--reason', 'Replaced.',
               '--session', 'h2/a') == 0
    rel = verdict.record_path('7.76.00', records.retire_name(planted.PYTEST_ID))
    assert verdict.parse((repo / rel).read_text()).front['change'] == f'retire {planted.PYTEST_ID}'
    assert run(repo, 'review-change', '7.76.00', '--retire', planted.PYTEST_ID, '--sha', planted.SHA, '--tree',
               planted.TREE, '--session', 'eval-1/a') == 0


def test_writes_never_go_through_a_linked_folder(repo: Path, tmp_path_factory: pytest.TempPathFactory):
    elsewhere = tmp_path_factory.mktemp('elsewhere')
    folder = repo / 'docs/test-verdicts/7.76.00'
    folder.parent.mkdir(parents=True, exist_ok=True)
    folder.symlink_to(elsewhere, target_is_directory=True)
    with pytest.raises(ValueError, match='is a link'):
        records.write(repo, 'docs/test-verdicts/7.76.00/decision.md', {'item': '7.76.00'}, 'x')
    assert list(elsewhere.iterdir()) == []


# ---- cycle 3, round 2 ----

def after_the_gate(repo: Path, kind: str = 'no-behaviour') -> None:
    """A 7.106.00 release ("Tooling only:" seeds no-behaviour), its item and package.json at it."""
    with_inserted(repo, '## [7.106.00] - 2026-11-28\n\nTooling only: a release after the gate.')
    planted.write(repo, 'package.json', '{"version": "7.106.0"}\n')
    planted.write_registry(repo, planted.default_items() | {
        'phase3-switch': [planted.item('7.76.00', 'feature'), planted.item('7.106.00', kind)]})


def test_after_the_gate_an_item_takes_the_feature_floor_whatever_the_base(repo: Path, capsys: pytest.CaptureFixture[str]):
    after_the_gate(repo)
    run(repo, 'baseline', '--init')
    pre_gate = planted.FakeGit(base={})   # a base from before the gate: no registry, package.json 7.103.0
    out = check_with(repo, pre_gate, capsys)[1]
    assert '7.106.00: kind feature -> no-behaviour needs a reviewed decision record' in out


def test_after_the_gate_an_item_never_holds_an_allowed_gap(repo: Path, capsys: pytest.CaptureFixture[str]):
    after_the_gate(repo, kind='feature')
    run(repo, 'baseline', '--init')
    out = check_with(repo, planted.FakeGit(base={}), capsys)[1]
    assert ('7.106.00: an item after the gate (7.105.00) never holds an allowed gap (unit, e2e): it lands with its '
            'tests accepted') in out


def test_a_base_with_a_registry_but_no_allowed_list_is_a_problem(repo: Path, capsys: pytest.CaptureFixture[str]):
    run(repo, 'baseline', '--init')
    base = planted.base_from(repo)
    del base['docs/feature-tests/allowed-gaps.json']
    out = check_with(repo, planted.FakeGit(base=base), capsys)[1]
    assert f'the base {REF} has a registry but no docs/feature-tests/allowed-gaps.json' in out


def test_the_lines_bootstrap_commit_is_the_bases(repo: Path, capsys: pytest.CaptureFixture[str]):
    git = based(repo)
    git.boots = {'HEAD': 'a' * 40, planted.BASE_SHA: 'c' * 40}
    out = check_with(repo, git, capsys)[1]
    assert (f"the line's bootstrap commit {'a' * 40} is not the base's ({'c' * 40}): the allowed list was added again "
            'or the line was rewritten') in out


@pytest.mark.parametrize(('event', 'tip'), [('pull_request', 'HEAD^2'), ('push', 'HEAD'), (None, 'HEAD')])
def test_the_history_follows_the_prs_head_only_on_a_pull_request(monkeypatch: pytest.MonkeyPatch, event: str | None,
                                                                 tip: str):
    if event:
        monkeypatch.setenv('GITHUB_EVENT_NAME', event)
    assert checks.history_tip(planted.FakeGit(base={}, head2='d' * 40)) == tip
    assert checks.history_tip(planted.FakeGit(base={})) == 'HEAD'   # no merge ref: HEAD, even on a pull_request


def test_a_history_version_that_is_not_plain_fails_the_check(repo: Path, capsys: pytest.CaptureFixture[str]):
    run(repo, 'baseline', '--init')
    out = check_with(repo, planted.FakeGit(base={}, history=('7.76.0', '7.76.0-hotfix')), capsys)[1]
    assert "package.json's version '7.76.0-hotfix' is not MAJOR.MINOR.PATCH" in out


# ---- cycle 3, round 3 ----

def test_a_line_without_the_bases_bootstrap_commit_is_a_problem(repo: Path, capsys: pytest.CaptureFixture[str]):
    git = based(repo)
    git.boots = {planted.BASE_SHA: 'c' * 40}   # the base has the gate's bootstrap commit; HEAD's line has none
    out = check_with(repo, git, capsys)[1]
    assert f"the line has no bootstrap commit, but the base does ({'c' * 40})" in out


def test_package_json_never_goes_back_below_the_lines_last_release(repo: Path, capsys: pytest.CaptureFixture[str]):
    """7.60.0 after 7.106, with a rewritten 7.60.00 section moved to the top: no release of its own."""
    with_inserted(repo, '## [7.60.00] - 2026-11-28\n\nTooling only: moved to the top.\n\n'
                        '## [7.106.00] - 2026-11-28\n\nTooling only: x.\n\n## [7.105.00] - 2026-11-27\n\nTooling only: y.')
    planted.write(repo, 'package.json', '{"version": "7.60.0"}\n')
    run(repo, 'baseline', '--init')
    out = check_with(repo, planted.FakeGit(base={}, history=('7.106.0', '7.105.0')), capsys)[1]
    assert ("package.json's version 7.60.00 is not above the line's last release 7.106.00: a pushed bump is never "
            'renumbered') in out


def test_a_base_after_the_lines_bootstrap_commit_is_never_pre_gate(repo: Path, capsys: pytest.CaptureFixture[str]):
    run(repo, 'baseline', '--init')
    git = planted.FakeGit(base={})            # no registry, package.json 7.103.0: it would pass for pre-gate
    git.boots = {'HEAD': planted.BASE_SHA}     # but the line's bootstrap commit is the base itself
    out = check_with(repo, git, capsys)[1]
    assert (f"the base {REF} has no registry, but it descends from the line's bootstrap commit {planted.BASE_SHA}: "
            'a base after the gate is never the bootstrap') in out


def test_the_gate_version_is_defined_once():
    from feature_gate import gitio
    derived = gitio.GATE_VERSION
    assert derived == registry.parse_version(registry.GATE)


# ---- cycle 3 ----

def test_the_registry_lock_is_never_taken_through_a_link(repo: Path, tmp_path_factory: pytest.TempPathFactory):
    elsewhere = tmp_path_factory.mktemp('elsewhere')
    (repo / '.cache').symlink_to(elsewhere, target_is_directory=True)
    with pytest.raises(cli.Refused, match='is a link'), cli.registry_lock(repo):
        pass
    assert list(elsewhere.iterdir()) == []


@pytest.mark.parametrize(('command', 'flag'), [('propose-change', '--change'), ('propose-change', '--reason'),
                                               ('review-change', '--tree')])
def test_record_words_take_no_newline_or_control_character(repo: Path, capsys: pytest.CaptureFixture[str],
                                                           command: str, flag: str):
    args = {'propose-change': {'--change': 'kind feature -> plumbing', '--reason': 'It adds no route.'},
            'review-change': {'--sha': planted.SHA, '--tree': planted.TREE}}[command]
    args[flag] = 'x\nreviewer: eval-9/z'
    flat = [word for pair in args.items() for word in pair]
    assert run(repo, command, '7.76.00', *flat, '--session', 'h2/a') == 2
    assert f'{flag} holds a newline or a control character' in out_of(capsys)


def test_propose_change_never_overwrites_a_reviewed_record(repo: Path, capsys: pytest.CaptureFixture[str]):
    git = lowered_and_reviewed(repo)
    assert propose(repo, change='kind feature -> no-behaviour') == 2
    assert ('docs/test-verdicts/7.76.00/decision.md is reviewed: remove it in its own reviewed change (git rm) '
            'before proposing another') in out_of(capsys)
    assert 'decision' not in check_with(repo, git, capsys)[1]


# ---- round 3 ----

def test_a_release_headed_twice_is_a_problem_and_its_first_copy_sets_the_floor(repo: Path,
                                                                               capsys: pytest.CaptureFixture[str]):
    run(repo, 'baseline', '--init')
    changelog = repo / 'CHANGELOG.md'
    changelog.write_text(changelog.read_text().replace(
        '## [6.05.00] - 2026-11-11', '## [7.76.00] - 2026-11-26\n\nTooling only: a planted copy.\n\n## [6.05.00] - 2026-11-11'))
    set_item(repo, '7.76.00', kind='no-behaviour')
    out = check_with(repo, planted.FakeGit(base={}), capsys)[1]
    assert '7.76.00: the CHANGELOG holds 2 headings for this release (the first is read; remove the others)' in out
    assert '7.76.00: kind feature -> no-behaviour needs a reviewed decision record' in out


def test_an_accepted_entrys_digest_must_be_the_tests_current_one(repo: Path, capsys: pytest.CaptureFixture[str]):
    accepted_and_baselined(repo)
    edit_entry(repo, digest='d' * 64)
    capsys.readouterr()
    assert run(repo, 'check') == 1
    assert f"7.76.00: {planted.PYTEST_ID}: the entry's digest {'d' * 64} is not the test's current one" in out_of(capsys)


def test_two_entries_naming_the_same_test_are_refused(repo: Path, capsys: pytest.CaptureFixture[str]):
    register(repo, '7.76.00', planted.PYTEST_ID)
    other = 'voc-datalake/lambda/api/test/test_widget.py::TestWidget::test_counts[x]'
    reg = registry.load(repo)
    reg.by_id['7.76.00']['unit'].append(dict(reg.by_id['7.76.00']['unit'][0], node=other))
    registry.save(repo, reg)
    run(repo, 'baseline', '--init')
    capsys.readouterr()
    assert run(repo, 'check') == 1
    assert f'7.76.00: {other}: names the same test as {planted.PYTEST_ID}' in out_of(capsys)


def test_a_record_descends_from_where_the_branch_left_the_base_not_its_newest_commit(
        repo: Path, capsys: pytest.CaptureFixture[str]):
    # The branch left the base at BASE_SHA and reviewed its change at SHA; the base moved on to `tip` meanwhile.
    tip = 'c' * 40
    branch = planted.FakeGit(base=planted.base_from(repo), chain=(planted.BASE_SHA, planted.SHA, planted.HEAD),
                             ref=tip, forks={tip: planted.BASE_SHA})
    run(repo, 'baseline', '--init', git=branch)
    branch.files = {tip: planted.base_from(repo)}
    set_item(repo, '7.76.00', kind='plumbing')
    propose(repo)
    assert review_change(repo, git=branch) == 0
    assert 'decision' not in check_with(repo, branch, capsys)[1]


def test_a_base_at_head_without_a_parent_is_loud_and_fails_strict(repo: Path, capsys: pytest.CaptureFixture[str]):
    run(repo, 'baseline', '--init')
    # The tree is HEAD itself (a shallow clone's checkout: nothing on top), so the check looks for HEAD's parent.
    lonely = planted.FakeGit(base={}, chain=(planted.HEAD,), ref=planted.HEAD,
                             files={planted.HEAD: planted.base_from(repo)})
    code, out = check_with(repo, lonely, capsys)
    assert code == 0
    assert f'WARNING: the base ref {REF} is HEAD and HEAD has no parent here (a shallow clone?)' in out
    code, out = check_with(repo, lonely, capsys, '--strict-base')
    assert code == 1
    assert f'the base ref {REF} is HEAD and HEAD has no parent here (a shallow clone?)' in out


def test_an_exemption_review_descends_from_the_base_branch(repo: Path, capsys: pytest.CaptureFixture[str]):
    old = 'a' * 40
    git = planted.FakeGit(base=planted.base_from(repo), chain=(old, planted.BASE_SHA, planted.SHA, planted.HEAD))
    run(repo, 'baseline', '--init', git=git)
    exempt(repo)
    rel = verdict.record_path('7.76.00', 'exemption.md')
    change = records.exemption_change(registry.load(repo).by_id['7.76.00']['exemption'])
    planted.write(repo, rel, planted.record_text(item_id='7.76.00', change=change, sha=old))
    assert run(repo, 'review-exemption', '7.76.00', '--record', rel, '--session', 'eval-1/a', git=git) == 2
    assert f"the sha {old} does not descend from the base branch's commit {planted.BASE_SHA}" in out_of(capsys)


WIDGET = 'voc-datalake/lambda/api/widget.py'
NOT_THERE = f'Break: {WIDGET} does not exist at {planted.SHA}, nor in the index as a regular file'


def test_every_break_file_exists_at_the_verdicts_sha_or_in_the_index(repo: Path, capsys: pytest.CaptureFixture[str]):
    # In no commit and not staged. widget.py is in the planted working folder, so this is also the untracked case:
    # a file only in the working folder never counts (CI holds the tracked files alone).
    path = accept_setup(repo)
    assert (repo / WIDGET).is_file()
    git = planted.FakeGit(base={}, missing=(WIDGET,))
    assert decide(repo, 'accept', path, git=git) == 2
    assert NOT_THERE in out_of(capsys)


def test_a_break_in_a_staged_file_the_sha_lacks_is_accepted(repo: Path, capsys: pytest.CaptureFixture[str]):
    # A release that adds a module: the evaluator breaks the new file in a scratch of the sha plus the release's
    # files, and the record stays at the sha (an origin commit), where the file is not yet; the release stages it.
    path = accept_setup(repo)
    git = planted.FakeGit(base={}, missing=(WIDGET,), staged={WIDGET: '100644'})
    assert decide(repo, 'accept', path, git=git) == 0, out_of(capsys)


def test_a_staged_link_is_no_break_file(repo: Path, capsys: pytest.CaptureFixture[str]):
    path = accept_setup(repo)
    git = planted.FakeGit(base={}, missing=(WIDGET,), staged={WIDGET: '120000'})   # the break would name a link
    assert decide(repo, 'accept', path, git=git) == 2
    assert NOT_THERE in out_of(capsys)


def test_a_conflicted_index_entry_is_no_break_file(repo: Path, capsys: pytest.CaptureFixture[str]):
    path = accept_setup(repo)
    rows = ''.join(f'100644 {"0" * 40} {stage}\t{WIDGET}\n' for stage in (1, 2, 3))   # a merge left unresolved
    git = planted.FakeGit(base={}, missing=(WIDGET,), staged={WIDGET: rows})
    assert decide(repo, 'accept', path, git=git) == 2
    assert NOT_THERE in out_of(capsys)


def test_a_lone_unmerged_index_row_is_no_break_file(repo: Path, capsys: pytest.CaptureFixture[str]):
    # One row at stage 2 (a conflict "added by us": no stage 1 or 3 beside it): only a stage-0 row is staged.
    path = accept_setup(repo)
    git = planted.FakeGit(base={}, missing=(WIDGET,), staged={WIDGET: f'100644 {"0" * 40} 2\t{WIDGET}\n'})
    assert decide(repo, 'accept', path, git=git) == 2
    assert NOT_THERE in out_of(capsys)


def test_an_index_row_of_another_path_is_no_break_file(repo: Path, capsys: pytest.CaptureFixture[str]):
    path = accept_setup(repo)
    git = planted.FakeGit(base={}, missing=(WIDGET,), staged={WIDGET: f'100644 {"0" * 40} 0\t{WIDGET}.bak\n'})
    assert decide(repo, 'accept', path, git=git) == 2
    assert NOT_THERE in out_of(capsys)


def test_an_executable_staged_file_is_a_regular_file(repo: Path, capsys: pytest.CaptureFixture[str]):
    path = accept_setup(repo)
    git = planted.FakeGit(base={}, missing=(WIDGET,), staged={WIDGET: '100755'})
    assert decide(repo, 'accept', path, git=git) == 0, out_of(capsys)


def test_the_registry_and_records_are_never_written_through_a_link(repo: Path, tmp_path_factory: pytest.TempPathFactory):
    target = tmp_path_factory.mktemp('elsewhere') / 'x.json'
    slice_file = repo / 'docs/feature-tests/phase1-2.json'
    slice_file.unlink()
    slice_file.symlink_to(target)
    with pytest.raises(ValueError, match='is a link'):
        registry.save(repo, registry.load(repo))
    assert not target.exists()
    record = repo / 'docs/test-verdicts/7.76.00/decision.md'
    record.parent.mkdir(parents=True)
    record.symlink_to(target)
    with pytest.raises(ValueError, match='is a link'):
        records.write(repo, 'docs/test-verdicts/7.76.00/decision.md', {'item': '7.76.00'}, 'x')
    assert not target.exists()


def test_review_change_refuses_an_item_id_that_is_not_one(repo: Path, capsys: pytest.CaptureFixture[str]):
    assert run(repo, 'review-change', '../../x', '--sha', planted.SHA, '--tree', planted.TREE,
               '--session', 'eval-1/a') == 2
    assert "'../../x' is not an item id" in out_of(capsys)


def test_a_write_holds_the_registry_lock(repo: Path):
    with cli.registry_lock(repo):
        assert (repo / '.cache/feature-gate/registry.lock').exists()
    assert json.loads((repo / 'docs/feature-tests/phase1-2.json').read_text())['slice'] == 'phase1-2'


# ---- live verdicts: a reviewed live-only exemption's e2e layer, closed by the release's live check ----

LIVE_REL = verdict.record_path('7.76.00', records.LIVE_VERDICT)
SHRUNK = '7.76.00: e2e is no longer a gap; run'


def live_only(repo: Path, kind: str = 'live-only', layer: str = 'e2e', reviewed: bool = True) -> str:
    """Baselined, 7.76.00 exempted (live-only of the e2e layer unless told), reviewed unless told not, and the live
    run's evidence in the tree: the exemption's change words."""
    assert run(repo, 'baseline', '--init') == 0
    assert exempt(repo, kind=kind, layer=layer) == 0
    if reviewed:
        assert review(repo) == 0
    planted.write(repo, planted.LIVE_EVIDENCE, f'b-live-41 on {planted.BASE_SHA}: the 7.76.00 flow passed on the '
                                               'deployed stack\n')
    return records.exemption_change(registry.load(repo).by_id['7.76.00']['exemption'])


def live_file(repo: Path, change: str, **front: str) -> None:
    planted.write(repo, LIVE_REL, planted.live_text(item_id='7.76.00', change=change, **front))


def record_live(repo: Path, session: str = 'live-b/1', **over: str) -> int:
    args = {'--item': '7.76.00', '--run': 'b-live-41', '--sha': planted.BASE_SHA, '--time': planted.LIVE_TIME,
            '--evidence': planted.LIVE_EVIDENCE, '--reason': 'The b- live check passed.'}
    args |= {f'--{key}': value for key, value in over.items()}
    return run(repo, 'live-verdict', *[word for pair in args.items() for word in pair], '--session', session)


def assert_shrinks_to_unit(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """With 7.76.00's e2e layer closed: baseline --shrink keeps only its unit gap, and check then passes."""
    assert run(repo, 'baseline', '--shrink') == 0
    assert planted.load_json(repo / 'docs/feature-tests/allowed-gaps.json')['gaps']['7.76.00'] == ['unit']
    capsys.readouterr()
    assert run(repo, 'check') == 0, out_of(capsys)


def edit_and_review_the_exemption(repo: Path) -> str:
    """7.76.00's exemption's reason edited after its record was written, then reviewed again: its new change words."""
    reg = registry.load(repo)
    reg.by_id['7.76.00']['exemption']['reason'] = 'Another reason.'
    registry.save(repo, reg)
    assert review(repo) == 0
    return records.exemption_change(registry.load(repo).by_id['7.76.00']['exemption'])


# The exemptions beside which neither a live verdict nor an owner gap closes anything (kind, layer).
OTHER_EXEMPTIONS = [('platform-only', 'all'), ('platform-only', 'e2e'), ('live-only', 'unit'), ('no-user-flow', 'e2e')]


def test_a_live_verdict_closes_the_e2e_gap_of_a_reviewed_live_only_exemption(repo: Path,
                                                                             capsys: pytest.CaptureFixture[str]):
    change = live_only(repo)
    assert run(repo, 'check') == 0   # reviewed, no live verdict yet: checked elsewhere, the gap stays
    live_file(repo, change)
    capsys.readouterr()
    assert run(repo, 'check') == 1
    assert SHRUNK in out_of(capsys)
    assert_shrinks_to_unit(repo, capsys)


def test_a_live_verdict_of_an_all_layers_exemption_closes_only_e2e(repo: Path, capsys: pytest.CaptureFixture[str]):
    live_file(repo, live_only(repo, layer='all'))
    capsys.readouterr()
    assert run(repo, 'check') == 1
    out = out_of(capsys)
    assert SHRUNK in out
    assert '7.76.00: unit is no longer a gap' not in out


def test_a_live_verdict_without_the_exemptions_review_closes_nothing(repo: Path, capsys: pytest.CaptureFixture[str]):
    live_file(repo, live_only(repo, reviewed=False))
    capsys.readouterr()
    assert run(repo, 'check') == 1
    out = out_of(capsys)
    assert ("7.76.00: live verdict: 7.76.00's live-only exemption is not reviewed, or its review does not hold: it "
            'closes nothing until another session reviews it (review-exemption)') in out
    assert SHRUNK not in out


@pytest.mark.parametrize(('kind', 'layer'), OTHER_EXEMPTIONS)
def test_a_live_verdict_beside_another_exemption_is_a_problem_and_closes_nothing(
        repo: Path, capsys: pytest.CaptureFixture[str], kind: str, layer: str):
    live_file(repo, live_only(repo, kind=kind, layer=layer))
    capsys.readouterr()
    assert run(repo, 'check') == 1
    out = out_of(capsys)
    assert ('7.76.00: live verdict: a live verdict closes only a reviewed live-only exemption of the e2e layer (or '
            f'all); 7.76.00 has exemption {layer} {kind}') in out
    if kind != 'no-user-flow':   # (a reviewed no-user-flow closes e2e on its own)
        assert SHRUNK not in out


def test_a_live_verdict_with_no_exemption_is_a_problem(repo: Path, capsys: pytest.CaptureFixture[str]):
    run(repo, 'baseline', '--init')
    live_file(repo, 'exemption e2e live-only 000000000000')
    capsys.readouterr()
    assert run(repo, 'check') == 1
    assert ('7.76.00: live verdict: a live verdict closes only a reviewed live-only exemption of the e2e layer (or '
            'all); 7.76.00 has no exemption') in out_of(capsys)


def test_a_live_verdict_holds_for_the_exemption_it_was_recorded_for(repo: Path, capsys: pytest.CaptureFixture[str]):
    old = live_only(repo)
    live_file(repo, old)
    new = edit_and_review_the_exemption(repo)   # edited after the live check, then reviewed again
    capsys.readouterr()
    assert run(repo, 'check') == 1
    out = out_of(capsys)
    assert (f"7.76.00: live verdict: the record {LIVE_REL} says {old!r}, not {new!r}: it holds for the exemption it "
            'was recorded for (run the live check again and record it)') in out
    assert SHRUNK not in out


@pytest.mark.parametrize(('front', 'message'), [
    ({'sha': 'abc1234'}, "the sha 'abc1234' is not a full commit sha (40 hex digits: the deployed commit)"),
    ({'sha': 'a' * 40}, f"the sha {'a' * 40} is not a commit of this repository (fetch the deployed commit)"),
    ({'time': '2026-11-30 08:15'}, "the time '2026-11-30 08:15' is not an ISO-8601 UTC time (YYYY-MM-DDTHH:MM:SSZ)"),
    ({'time': '2026-11-30T08:15:00+01:00'},
     "the time '2026-11-30T08:15:00+01:00' is not an ISO-8601 UTC time (YYYY-MM-DDTHH:MM:SSZ)"),
    ({'time': '2026-13-01T00:00:00Z'}, "the time '2026-13-01T00:00:00Z' is not an ISO-8601 UTC time"),
    ({'evidence': 'docs/live-checks/7.76.00/missing.txt'},
     ('the evidence docs/live-checks/7.76.00/missing.txt is not a file of the tree that git holds as a regular file '
      '(track or stage it)')),
    ({'evidence': 'CHANGELOG.md'},
     "the evidence CHANGELOG.md is not under docs/live-checks/7.76.00/ (keep the run's output with the item)"),
    ({'run': 'b-live-99'},
     ("the evidence docs/live-checks/7.76.00/run-41.txt does not name the run b-live-99 (it must be the run's own "
      'output)')),
    ({'evidence': '../outside/run-41.txt'},
     "the evidence '../outside/run-41.txt' is not a repository path (relative, no .., ./, // or leading /)"),
    ({'evidence': '/tmp/run-41.txt'},  # noqa: S108 — a path the record names, never read
     "the evidence '/tmp/run-41.txt' is not a repository path (relative, no .., ./, // or leading /)"),
    ({'result': 'fail'}, "the result is 'fail': only a passing live check (result: pass) closes the e2e layer"),
    ({'recorded_by': 'not a session'}, "recorded_by 'not a session' is not a session id"),
    ({'run': ''}, f'{LIVE_REL}: missing run'),
    ({'item': '7.75.01'}, f'the record {LIVE_REL} names 7.75.01, not 7.76.00'),
    ({'reasons': ''}, f'{LIVE_REL}: Reasons: empty'),
])
def test_a_live_verdict_that_does_not_hold_is_a_problem_and_closes_nothing(
        repo: Path, capsys: pytest.CaptureFixture[str], front: dict[str, str], message: str):
    live_file(repo, live_only(repo), **front)
    capsys.readouterr()
    assert run(repo, 'check') == 1
    out = out_of(capsys)
    assert f'7.76.00: live verdict: {message}' in out
    assert SHRUNK not in out


def test_a_live_verdicts_sha_may_be_off_heads_line(repo: Path, capsys: pytest.CaptureFixture[str]):
    """The deploy may be of the landing branch: its commit is known here, not an ancestor of HEAD."""
    landing = 'c' * 40
    live_file(repo, live_only(repo), sha=landing)
    planted.write(repo, planted.LIVE_EVIDENCE, f'b-live-41 on {landing}: the flow passed\n')
    code, out = check_with(repo, planted.FakeGit(base={}, forks={landing: planted.BASE_SHA}), capsys)
    assert (code, SHRUNK in out, 'live verdict' in out) == (1, True, False)


def test_a_live_verdicts_evidence_must_name_the_deployed_sha(repo: Path, capsys: pytest.CaptureFixture[str]):
    """The run's output names the commit it ran on: evidence of another deploy is no evidence of this one."""
    landing = 'c' * 40
    live_file(repo, live_only(repo), sha=landing)   # the planted evidence names BASE_SHA, not this one
    code, out = check_with(repo, planted.FakeGit(base={}, forks={landing: planted.BASE_SHA}), capsys)
    assert code == 1
    assert (f"live verdict: the evidence docs/live-checks/7.76.00/run-41.txt does not name the sha {landing} (it must "
            "be the run's own output)") in out
    assert SHRUNK not in out


def assert_evidence_not_a_file_of_the_tree(repo: Path, capsys: pytest.CaptureFixture[str], mode: str) -> None:
    """check, with the index holding the planted evidence as ``mode``, refuses it as no file of the tree."""
    code, out = check_with(repo, planted.FakeGit(base={}, staged={planted.LIVE_EVIDENCE: mode}), capsys)
    assert (code, SHRUNK in out) == (1, False)
    assert 'live verdict: the evidence docs/live-checks/7.76.00/run-41.txt is not a file of the tree' in out


def test_a_live_verdicts_evidence_must_be_on_disk_and_never_a_staged_link(repo: Path,
                                                                           capsys: pytest.CaptureFixture[str]):
    """Its text is read from the tree, so a file only in the index (deleted on disk) counts for nothing, and neither
    does one the index holds as a link."""
    live_file(repo, live_only(repo))
    assert_evidence_not_a_file_of_the_tree(repo, capsys, '120000')
    (repo / planted.LIVE_EVIDENCE).unlink()
    assert_evidence_not_a_file_of_the_tree(repo, capsys, '100644')


def test_a_live_verdicts_untracked_evidence_never_counts(repo: Path, capsys: pytest.CaptureFixture[str]):
    """An evidence file present in the working tree but not in git's index would pass here and fail on a clean
    checkout: it is no evidence."""
    live_file(repo, live_only(repo))
    assert (repo / planted.LIVE_EVIDENCE).is_file()
    code, out = check_with(repo, planted.FakeGit(base={}, staged={}), capsys)
    assert code == 1
    assert ('live verdict: the evidence docs/live-checks/7.76.00/run-41.txt is not a file of the tree that git holds as '
            'a regular file (track or stage it)') in out
    assert SHRUNK not in out


def test_a_live_verdicts_evidence_staged_as_a_file_but_a_link_on_disk_never_counts(
        repo: Path, capsys: pytest.CaptureFixture[str], tmp_path_factory: pytest.TempPathFactory):
    """The index says a regular file, but the working tree now holds a link (to a file outside the repository): the
    index alone would pass it, so the link on disk is refused."""
    live_file(repo, live_only(repo))
    outside = tmp_path_factory.mktemp('elsewhere') / 'run-41.txt'
    # It names the run and the sha, so only the link check can refuse it.
    outside.write_text(f'b-live-41 on {planted.BASE_SHA}: a run log kept outside the repository\n')
    evidence = repo / planted.LIVE_EVIDENCE
    evidence.unlink()
    evidence.symlink_to(outside)
    code, out = check_with(repo, planted.FakeGit(base={}, staged={planted.LIVE_EVIDENCE: '100644'}), capsys)
    assert code == 1
    assert ('live verdict: the evidence docs/live-checks/7.76.00/run-41.txt is not a file of the tree that git holds '
            'as a regular file (track or stage it)') in out
    assert SHRUNK not in out


def test_a_live_verdicts_evidence_that_is_a_folder_is_not_a_file_of_the_tree(repo: Path,
                                                                             capsys: pytest.CaptureFixture[str]):
    """A folder where the index says a file: refused by name, never an error out of check."""
    live_file(repo, live_only(repo))
    evidence = repo / planted.LIVE_EVIDENCE
    evidence.unlink()
    evidence.mkdir()
    assert_evidence_not_a_file_of_the_tree(repo, capsys, '100644')


def test_a_live_verdicts_evidence_that_cannot_be_read_is_a_problem_not_a_crash(
        repo: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch):
    """A regular file of the tree whose read fails (its permissions, a race): reported on the item, never an error
    out of check."""
    live_file(repo, live_only(repo))
    real_read = Path.read_text

    def refuse_the_evidence(self: Path, *args: object, **kwargs: object) -> str:
        if self.as_posix().endswith(planted.LIVE_EVIDENCE):
            raise PermissionError(13, 'Permission denied')
        return real_read(self, *args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(Path, 'read_text', refuse_the_evidence)
    escaped: OSError | None = None
    try:
        code, out = check_with(repo, planted.FakeGit(base={}), capsys)
    except OSError as err:   # the read's error out of check is the very thing this test refuses
        escaped, code, out = err, -1, ''
    assert escaped is None, f'check stopped on the unreadable evidence: {escaped!r}'
    assert (code, SHRUNK in out) == (1, False)
    assert ('live verdict: the evidence docs/live-checks/7.76.00/run-41.txt could not be read (Permission denied)'
            in out)


def test_a_live_verdicts_run_is_matched_as_a_whole_id(repo: Path, capsys: pytest.CaptureFixture[str]):
    """Evidence of run b-live-41 is no evidence of run b-live-4: `-`, `_` and `.` are part of an id, never a boundary."""
    live_file(repo, live_only(repo), run='b-live-4')
    code, out = check_with(repo, planted.FakeGit(base={}), capsys)
    assert (code, SHRUNK in out) == (1, False)
    assert ("live verdict: the evidence docs/live-checks/7.76.00/run-41.txt does not name the run b-live-4 (it must be "
            "the run's own output)") in out
    for text in ('b-live-4.1', 'b-live-4_x', 'xb-live-4', 'b-live-4-retry'):
        planted.write(repo, planted.LIVE_EVIDENCE, f'{text} on {planted.BASE_SHA}: passed\n')
        assert 'does not name the run b-live-4' in check_with(repo, planted.FakeGit(base={}), capsys)[1], text
    for text in ('b-live-4 on', '(b-live-4)', 'run: b-live-4\n', '"b-live-4",', 'passed on b-live-4.'):
        planted.write(repo, planted.LIVE_EVIDENCE, f'{text} {planted.BASE_SHA}: passed\n')
        code, out = check_with(repo, planted.FakeGit(base={}), capsys)
        assert (code, SHRUNK in out, 'live verdict' in out) == (1, True, False), text


@pytest.mark.parametrize('recorded_by', ['h2/a', 'h2/sub-1', 'h2'])
def test_a_live_verdict_recorded_by_the_exemptions_proposer_is_a_problem(
        repo: Path, capsys: pytest.CaptureFixture[str], recorded_by: str):
    """The exemption's proposer (h2/a) or its own sub-agent never records the live verdict that closes it."""
    live_file(repo, live_only(repo), recorded_by=recorded_by)
    code, out = check_with(repo, planted.FakeGit(base={}), capsys)
    assert (code, SHRUNK in out) == (1, False)
    assert (f"7.76.00: live verdict: recorded_by {recorded_by} shares its root with the exemption's proposer h2/a: "
            'another session records the live verdict') in out


@pytest.mark.parametrize('session', ['h2/a', 'h2/sub-1'])
def test_live_verdict_refuses_the_exemptions_proposer(repo: Path, capsys: pytest.CaptureFixture[str], session: str):
    live_only(repo)
    assert record_live(repo, session=session) == 2
    assert (f"recorded_by {session} shares its root with the exemption's proposer h2/a: another session records the "
            'live verdict') in out_of(capsys)
    assert not (repo / LIVE_REL).exists()
    assert record_live(repo, session='h3/a') == 0   # another session


FENCED_7_76 = planted.BEFORE_7_76.replace('## [7.75.01]', '```\n## [7.76.00] - 2026-11-26\n```\n\n## [7.75.01]')


@pytest.mark.parametrize(('where', 'before'), [('older', planted.BEFORE_7_76), ('off the line', planted.BEFORE_7_76),
                                               ('older', FENCED_7_76), ('older', '')])
def test_a_live_verdicts_sha_must_hold_the_items_release(repo: Path, capsys: pytest.CaptureFixture[str], where: str,
                                                         before: str):
    """The deployed commit holds the release: its own CHANGELOG.md heads 7.76.00 (outside a code fence). A deploy from
    before the release, on HEAD's line or off it, never ran the item's flow."""
    deployed = planted.BASE_SHA if where == 'older' else 'c' * 40
    live_file(repo, live_only(repo), sha=deployed)
    planted.write(repo, planted.LIVE_EVIDENCE, f'b-live-41 on {deployed}: the flow passed\n')
    git = planted.FakeGit(base={}, forks={'c' * 40: planted.BASE_SHA}, changelogs={deployed: before})
    code, out = check_with(repo, git, capsys)
    assert (code, SHRUNK in out) == (1, False)
    assert (f'7.76.00: live verdict: the deployed sha {deployed} does not hold the release 7.76.00 (its CHANGELOG.md '
            'has no section for it): deploy a commit that holds the release, run the live check on it and record '
            'that run') in out
    git = planted.FakeGit(base={}, forks={'c' * 40: planted.BASE_SHA})   # the same commit, once it holds the release
    code, out = check_with(repo, git, capsys)
    assert (code, SHRUNK in out, 'live verdict' in out) == (1, True, False)


def test_a_landing_branchs_deploy_holds_the_release_under_a_suffixed_heading(repo: Path,
                                                                             capsys: pytest.CaptureFixture[str]):
    """The landing branch merged this line: its CHANGELOG keeps 7.76.00 under a heading suffixed with the line."""
    landing = 'c' * 40
    live_file(repo, live_only(repo), sha=landing)
    planted.write(repo, planted.LIVE_EVIDENCE, f'b-live-41 on {landing}: the flow passed\n')
    theirs = planted.CHANGELOG.replace('## [7.76.00] - 2026-11-26', '## [7.80.00] - 2026-11-28\n\nTheirs.\n\n'
                                       '## [7.76.00] - 2026-11-26 (voc-multiplayer)')
    git = planted.FakeGit(base={}, forks={landing: planted.BASE_SHA}, changelogs={landing: theirs})
    code, out = check_with(repo, git, capsys)
    assert (code, SHRUNK in out, 'live verdict' in out) == (1, True, False)


def test_another_lines_release_of_the_same_number_is_not_this_one(repo: Path, capsys: pytest.CaptureFixture[str]):
    """Version numbers repeat across lines: a deploy whose CHANGELOG heads 7.76.00 only for another line (voc-wiki)
    never held this line's 7.76.00."""
    other = 'c' * 40
    live_file(repo, live_only(repo), sha=other)
    planted.write(repo, planted.LIVE_EVIDENCE, f'b-live-41 on {other}: the flow passed\n')
    theirs = planted.CHANGELOG.replace('## [7.76.00] - 2026-11-26', '## [7.80.00] - 2026-11-28\n\nTheirs.\n\n'
                                       '## [7.76.00] - 2026-11-26 (voc-wiki)')
    git = planted.FakeGit(base={}, forks={other: planted.BASE_SHA}, changelogs={other: theirs})
    code, out = check_with(repo, git, capsys)
    assert (code, SHRUNK in out) == (1, False)
    assert f'live verdict: the deployed sha {other} does not hold the release 7.76.00' in out


def test_a_plan_has_no_release_for_a_live_verdict(repo: Path):
    ctx = checks.Ctx(repo, planted.FakeGit(base={}), io.StringIO(), io.StringIO())
    assert checks._release_problems(ctx, 'widgets', planted.BASE_SHA) == [
        'widgets is a plan, not a release: a live verdict holds only for the deploy of a release']
    assert checks._release_problems(ctx, '7.76.00/a', planted.BASE_SHA) == []


def test_live_verdict_refuses_a_deploy_without_the_release(repo: Path, capsys: pytest.CaptureFixture[str]):
    live_only(repo)
    git = planted.FakeGit(base={}, changelogs={planted.BASE_SHA: planted.BEFORE_7_76})
    args = ['live-verdict', '--item', '7.76.00', '--run', 'b-live-41', '--sha', planted.BASE_SHA, '--time',
            planted.LIVE_TIME, '--evidence', planted.LIVE_EVIDENCE, '--reason', 'Passed.', '--session', 'live-b/1']
    assert run(repo, *args, git=git) == 2
    assert f'the deployed sha {planted.BASE_SHA} does not hold the release 7.76.00' in out_of(capsys)
    assert not (repo / LIVE_REL).exists()


def test_a_live_verdict_is_never_read_through_a_link(repo: Path, capsys: pytest.CaptureFixture[str],
                                                     tmp_path_factory: pytest.TempPathFactory):
    change = live_only(repo)
    real = tmp_path_factory.mktemp('elsewhere') / 'live-verdict.md'
    real.write_text(planted.live_text(item_id='7.76.00', change=change))
    (repo / LIVE_REL).parent.mkdir(parents=True, exist_ok=True)
    (repo / LIVE_REL).symlink_to(real)
    capsys.readouterr()
    assert run(repo, 'check') == 1
    assert f'7.76.00: live verdict: {LIVE_REL} is a link' in out_of(capsys)


def test_live_verdict_writes_the_record_and_the_ratchet_reports_the_gap_closed(repo: Path,
                                                                               capsys: pytest.CaptureFixture[str]):
    change = live_only(repo)
    assert record_live(repo) == 0
    assert f'recorded the live verdict of run b-live-41 on {planted.BASE_SHA} for 7.76.00 ({LIVE_REL})' in out_of(capsys)
    written = verdict.parse((repo / LIVE_REL).read_text())
    assert written.front == {'item': '7.76.00', 'change': change, 'run': 'b-live-41', 'sha': planted.BASE_SHA,
                             'time': planted.LIVE_TIME, 'evidence': planted.LIVE_EVIDENCE, 'result': 'pass',
                             'recorded_by': 'live-b/1'}
    assert written.sections['Reasons'] == 'The b- live check passed.'
    assert run(repo, 'check') == 1
    assert SHRUNK in out_of(capsys)


def test_live_verdict_takes_the_session_from_the_environment(repo: Path, monkeypatch: pytest.MonkeyPatch):
    live_only(repo)
    monkeypatch.setenv('FEATURE_GATE_SESSION', 'live-b/env')
    args = ['live-verdict', '--item', '7.76.00', '--run', 'b-live-41', '--sha', planted.BASE_SHA, '--time',
            planted.LIVE_TIME, '--evidence', planted.LIVE_EVIDENCE, '--reason', 'Passed.']
    assert run(repo, *args) == 0
    assert verdict.parse((repo / LIVE_REL).read_text()).front['recorded_by'] == 'live-b/env'


def test_live_verdict_refuses_without_a_reviewed_live_only_exemption(repo: Path, capsys: pytest.CaptureFixture[str]):
    live_only(repo, reviewed=False)
    assert record_live(repo) == 2
    assert ("7.76.00's live-only exemption is not reviewed, or its review does not hold: another session reviews it "
            'first (review-exemption)') in out_of(capsys)
    assert not (repo / LIVE_REL).exists()


@pytest.mark.parametrize(('kind', 'layer'), [('platform-only', 'all'), ('live-only', 'unit'), ('no-user-flow', 'e2e')])
def test_live_verdict_refuses_beside_another_exemption(repo: Path, capsys: pytest.CaptureFixture[str], kind: str,
                                                       layer: str):
    live_only(repo, kind=kind, layer=layer)
    assert record_live(repo) == 2
    assert '7.76.00 has no live-only exemption of the e2e layer (or all): a live verdict closes only that' in out_of(
        capsys)
    assert not (repo / LIVE_REL).exists()


def test_live_verdict_refuses_an_item_with_no_exemption(repo: Path, capsys: pytest.CaptureFixture[str]):
    assert record_live(repo) == 2
    assert '7.76.00 has no live-only exemption of the e2e layer (or all)' in out_of(capsys)
    assert record_live(repo, item='../../x') == 2
    assert "'../../x' is not an item id" in out_of(capsys)


@pytest.mark.parametrize(('over', 'message'), [
    ({'sha': 'a' * 40}, f"the sha {'a' * 40} is not a commit of this repository"),
    ({'sha': 'HEAD'}, "the sha 'HEAD' is not a full commit sha"),
    ({'time': 'yesterday'}, "the time 'yesterday' is not an ISO-8601 UTC time"),
    ({'evidence': '../x.txt'}, "the evidence '../x.txt' is not a repository path"),
    ({'evidence': 'docs/live-checks/none.txt'},
     'the evidence docs/live-checks/none.txt is not under docs/live-checks/7.76.00/'),
    ({'evidence': 'docs/live-checks/7.76.00/none.txt'},
     'the evidence docs/live-checks/7.76.00/none.txt is not a file of the tree'),
    ({'run': ''}, f'{LIVE_REL}: missing run'),
    ({'reason': ' '}, f'{LIVE_REL}: Reasons: empty'),
])
def test_live_verdict_refuses_a_record_that_would_not_hold(repo: Path, capsys: pytest.CaptureFixture[str],
                                                           over: dict[str, str], message: str):
    live_only(repo)
    assert record_live(repo, **over) == 2
    out = out_of(capsys)
    assert 'the live verdict does not hold:' in out
    assert message in out
    assert not (repo / LIVE_REL).exists()


@pytest.mark.parametrize('flag', ['run', 'time', 'evidence', 'reason'])
def test_live_verdict_words_take_no_newline_or_control_character(repo: Path, capsys: pytest.CaptureFixture[str],
                                                                 flag: str):
    live_only(repo)
    assert record_live(repo, **{flag: 'x\nresult: pass'}) == 2
    assert f'--{flag} holds a newline or a control character' in out_of(capsys)
    assert not (repo / LIVE_REL).exists()


def test_stats_counts_a_live_only_item_closed_by_its_verdict_as_exempt(repo: Path, capsys: pytest.CaptureFixture[str]):
    live_only(repo)
    capsys.readouterr()
    run(repo, 'stats')
    rows = {line.split()[0]: line.split()[1:] for line in out_of(capsys).splitlines()}
    assert rows['feature'] == ['2', '0', '4', '0', '1', '0']   # checked elsewhere while it has no live verdict
    assert record_live(repo) == 0
    capsys.readouterr()
    run(repo, 'stats')
    rows = {line.split()[0]: line.split()[1:] for line in out_of(capsys).splitlines()}
    assert rows['feature'] == ['2', '0', '3', '1', '0', '0']   # its e2e closed: exempt, not elsewhere


# ---- an owner-approved gap: a reviewed live-only exemption's e2e layer, until its live verdict can be recorded ----

GAP_REL = verdict.record_path('7.76.00', 'owner-gap.md')


def gap_file(repo: Path, change: str, **front: str) -> None:
    planted.write(repo, GAP_REL, planted.gap_text(item_id='7.76.00', change=change, **front))


def gate(repo: Path, *argv: str, git: planted.FakeGit | None = None) -> int:
    """The CLI, an argparse refusal (an unknown command or option: exit 2) read as the exit code it is."""
    try:
        return run(repo, *argv, git=git)
    except SystemExit as stop:
        return int(stop.code or 0)


def propose_gap(repo: Path, session: str = 'coord/1', **over: str) -> int:
    args = {'--item': '7.76.00', '--approved': planted.GAP_APPROVED, '--reason': planted.GAP_REASONS} | {
        f'--{key}': value for key, value in over.items()}
    return gate(repo, 'propose-gap', *[word for pair in args.items() for word in pair], '--session', session)


def review_gap(repo: Path, session: str = 'eval-2/a', sha: str = planted.SHA, git: planted.FakeGit | None = None) -> int:
    return gate(repo, 'review-change', '7.76.00', '--gap', '--sha', sha, '--tree', planted.TREE, '--session',
                session, git=git)


def assert_the_gap_closes_e2e(repo: Path, capsys: pytest.CaptureFixture[str], now: datetime = planted.NOW) -> None:
    """check, at the clock ``now``: 7.76.00's e2e gap closed by its owner gap, and nothing said against the gap."""
    code, out = check_with(repo, planted.FakeGit(base={}), capsys, now=now)
    assert (code, SHRUNK in out, 'owner gap' in out) == (1, True, False)


def test_an_owner_gap_closes_the_e2e_gap_of_a_reviewed_live_only_exemption(repo: Path,
                                                                           capsys: pytest.CaptureFixture[str]):
    gap_file(repo, live_only(repo))
    code, out = check_with(repo, planted.FakeGit(base={}), capsys)
    assert SHRUNK in out
    assert (code, 'owner gap' in out) == (1, False)
    assert_shrinks_to_unit(repo, capsys)


def test_an_owner_gap_of_an_all_layers_exemption_closes_only_e2e(repo: Path, capsys: pytest.CaptureFixture[str]):
    gap_file(repo, live_only(repo, layer='all'))
    out = check_with(repo, planted.FakeGit(base={}), capsys)[1]
    assert SHRUNK in out
    assert '7.76.00: unit is no longer a gap' not in out


def test_an_owner_gap_without_the_exemptions_review_closes_nothing(repo: Path, capsys: pytest.CaptureFixture[str]):
    gap_file(repo, live_only(repo, reviewed=False))
    code, out = check_with(repo, planted.FakeGit(base={}), capsys)
    assert ("7.76.00: owner gap: 7.76.00's live-only exemption is not reviewed, or its review does not hold: the owner "
            'gap closes nothing until another session reviews it (review-exemption)') in out
    assert (code, SHRUNK in out) == (1, False)


@pytest.mark.parametrize(('kind', 'layer'), OTHER_EXEMPTIONS)
def test_an_owner_gap_beside_another_exemption_is_a_problem_and_closes_nothing(
        repo: Path, capsys: pytest.CaptureFixture[str], kind: str, layer: str):
    gap_file(repo, live_only(repo, kind=kind, layer=layer))
    code, out = check_with(repo, planted.FakeGit(base={}), capsys)
    assert ('7.76.00: owner gap: an owner gap closes only the e2e layer of a reviewed live-only exemption of the e2e '
            f'layer (or all); 7.76.00 has exemption {layer} {kind}: remove {GAP_REL}') in out
    assert code == 1
    if kind != 'no-user-flow':   # (a reviewed no-user-flow closes e2e on its own)
        assert SHRUNK not in out


def test_an_owner_gap_with_no_exemption_is_a_problem(repo: Path, capsys: pytest.CaptureFixture[str]):
    run(repo, 'baseline', '--init')
    gap_file(repo, 'exemption e2e live-only 000000000000')
    code, out = check_with(repo, planted.FakeGit(base={}), capsys)
    assert ('7.76.00: owner gap: an owner gap closes only the e2e layer of a reviewed live-only exemption of the e2e '
            'layer (or all); 7.76.00 has no exemption') in out
    assert code == 1


def test_an_owner_gap_holds_only_for_the_exemption_it_names(repo: Path, capsys: pytest.CaptureFixture[str]):
    """Its change line is the exemption's own words: an exemption edited (and reviewed again) after the owner's
    approval is a new one, which the old approval does not cover."""
    old = live_only(repo)
    gap_file(repo, old)
    new = edit_and_review_the_exemption(repo)
    code, out = check_with(repo, planted.FakeGit(base={}), capsys)
    assert f'7.76.00: owner gap: the record {GAP_REL} says {old!r}, not {new!r}' in out
    assert (code, SHRUNK in out) == (1, False)


@pytest.mark.parametrize(('proposer', 'reviewer'), [('coord/1', 'coord/2'), ('coord', 'coord/sub-1'),
                                                    ('coord/sub-1', 'coord')])
def test_an_owner_gap_reviewed_by_its_proposers_root_is_a_problem(repo: Path, capsys: pytest.CaptureFixture[str],
                                                                  proposer: str, reviewer: str):
    gap_file(repo, live_only(repo), proposed_by=proposer, reviewer=reviewer)
    code, out = check_with(repo, planted.FakeGit(base={}), capsys)
    assert (f"7.76.00: owner gap: the reviewer {reviewer} shares the proposer {proposer}'s root: another session "
            'reviews it') in out
    assert (code, SHRUNK in out) == (1, False)


@pytest.mark.parametrize(('field', 'session'), [('proposed_by', 'h2/a'), ('proposed_by', 'h2/sub-1'),
                                                ('proposed_by', 'h2'), ('reviewer', 'h2/b'), ('reviewer', 'h2')])
def test_an_owner_gap_by_the_exemptions_proposer_is_a_problem(repo: Path, capsys: pytest.CaptureFixture[str],
                                                              field: str, session: str):
    """The exemption's proposer (h2/a) or its own sub-agent never proposes or reviews the gap that closes its layer,
    as it never records the live verdict that would."""
    gap_file(repo, live_only(repo), **{field: session})
    code, out = check_with(repo, planted.FakeGit(base={}), capsys)
    assert (f"7.76.00: owner gap: {field} {session} shares its root with the exemption's proposer h2/a: another "
            'session proposes and reviews the owner gap') in out
    assert (code, SHRUNK in out) == (1, False)


def test_propose_gap_refuses_the_exemptions_proposer(repo: Path, capsys: pytest.CaptureFixture[str]):
    live_only(repo)
    assert propose_gap(repo, session='h2/sub-1') == 2
    assert ("proposed_by h2/sub-1 shares its root with the exemption's proposer h2/a: another session proposes and "
            'reviews the owner gap') in out_of(capsys)
    assert not (repo / GAP_REL).exists()


@pytest.mark.parametrize('approved', ['2026-11-17T12:00:00Z', '2026-11-20T00:00:00Z', '2026-12-01T12:00:00Z'])
def test_an_owner_gap_holds_within_14_days_of_its_approval(repo: Path, capsys: pytest.CaptureFixture[str],
                                                           approved: str):
    """The planted clock reads 2026-12-01T12:00:00Z: an approval exactly 14 days before it, or since, still holds."""
    gap_file(repo, live_only(repo), approved=approved)
    assert_the_gap_closes_e2e(repo, capsys)


def test_an_owner_gap_expires_14_days_after_its_approval(repo: Path, capsys: pytest.CaptureFixture[str]):
    gap_file(repo, live_only(repo), approved='2026-11-17T11:59:59Z')   # 14 days and a second before the clock
    code, out = check_with(repo, planted.FakeGit(base={}), capsys)
    assert ('7.76.00: owner gap: the owner gap expired on 2026-12-01T11:59:59Z: record the live verdict, or ask the '
            'owner again') in out
    assert (code, SHRUNK in out) == (1, False)


def test_the_same_owner_gap_expires_as_the_clock_moves(repo: Path, capsys: pytest.CaptureFixture[str]):
    """The record approved at 2026-12-01T09:30:00Z holds to the second 14 days later, and not a second after."""
    gap_file(repo, live_only(repo))
    last = datetime(2026, 12, 15, 9, 30, 0, tzinfo=planted.NOW.tzinfo)
    assert_the_gap_closes_e2e(repo, capsys, now=last)
    code, out = check_with(repo, planted.FakeGit(base={}), capsys, now=last + timedelta(seconds=1))
    assert ('7.76.00: owner gap: the owner gap expired on 2026-12-15T09:30:00Z: record the live verdict, or ask the '
            'owner again') in out
    assert (code, SHRUNK in out) == (1, False)


def test_an_owner_gap_approved_in_the_future_is_a_problem(repo: Path, capsys: pytest.CaptureFixture[str]):
    gap_file(repo, live_only(repo), approved='2026-12-01T12:00:01Z')   # a second after the clock
    code, out = check_with(repo, planted.FakeGit(base={}), capsys)
    assert ("7.76.00: owner gap: the approved time 2026-12-01T12:00:01Z is in the future (the gate's clock reads "
            '2026-12-01T12:00:00Z): record the owner\'s approval once it is given') in out
    assert (code, SHRUNK in out) == (1, False)


@pytest.mark.parametrize(('front', 'message'), [
    ({'layer': 'unit'}, "the layer is 'unit': an owner gap allows only the e2e layer (layer: e2e)"),
    ({'layer': ''}, f'{GAP_REL}: missing layer'),
    ({'approved': '2026-12-01 09:30'},
     ("the approved time '2026-12-01 09:30' is not an ISO-8601 UTC time (YYYY-MM-DDTHH:MM:SSZ: when the owner approved "
      'it)')),
    ({'approved': ''}, f'{GAP_REL}: missing approved'),
    ({'reviewer': '', 'sha': '', 'tree': ''}, f'{GAP_REL}: missing reviewer'),   # proposed, not reviewed
    ({'sha': 'a' * 40}, f"the sha {'a' * 40} is not a commit of this repository"),
    ({'item': '7.75.01'}, f'the record {GAP_REL} names 7.75.01, not 7.76.00'),
    ({'reasons': ''}, f'{GAP_REL}: Reasons: empty'),
    ({'reasons': 'The pre-landing live check b-live-7 passed.'},
     (f"{GAP_REL}: Reasons: quote the owner's approval (\"…\" or a > line) and say, in words of your own, what the "
      'pre-landing live check showed')),
    ({'reasons': '"land it now"'},
     (f"{GAP_REL}: Reasons: quote the owner's approval (\"…\" or a > line) and say, in words of your own, what the "
      'pre-landing live check showed')),
])
def test_an_owner_gap_that_does_not_hold_is_a_problem_and_closes_nothing(
        repo: Path, capsys: pytest.CaptureFixture[str], front: dict[str, str], message: str):
    gap_file(repo, live_only(repo), **front)
    code, out = check_with(repo, planted.FakeGit(base={}), capsys)
    assert f'7.76.00: owner gap: {message}' in out
    assert (code, SHRUNK in out) == (1, False)


def test_an_owner_gaps_review_is_of_a_commit_head_descends_from(repo: Path, capsys: pytest.CaptureFixture[str]):
    """As for a decision record: a commit known here but off HEAD's line (another branch's) is no review of this one."""
    other = 'c' * 40
    gap_file(repo, live_only(repo), sha=other)
    code, out = check_with(repo, planted.FakeGit(base={}, forks={other: planted.BASE_SHA}), capsys)
    assert f'7.76.00: owner gap: the sha {other} is not HEAD or an ancestor of it' in out
    assert (code, SHRUNK in out) == (1, False)


def test_an_owner_gaps_reasons_may_quote_the_owner_in_a_block(repo: Path, capsys: pytest.CaptureFixture[str]):
    gap_file(repo, live_only(repo), reasons='> Land it now; the next deploy records its live verdict.\n\nThe live '
                                            'check b-live-7 passed on the candidate patch.')
    assert_the_gap_closes_e2e(repo, capsys)


def test_an_owner_gap_ends_when_its_live_verdict_holds(repo: Path, capsys: pytest.CaptureFixture[str]):
    """The gap ends when the live verdict holds: from then on, the remaining owner-gap.md is a
    problem (the e2e layer stays closed, by the live verdict)."""
    change = live_only(repo)
    gap_file(repo, change)
    live_file(repo, change)
    code, out = check_with(repo, planted.FakeGit(base={}), capsys)
    assert f'7.76.00: owner gap: its live verdict holds: remove owner-gap.md ({GAP_REL})' in out
    assert (code, SHRUNK in out) == (1, True)
    (repo / GAP_REL).unlink()
    assert 'owner gap' not in check_with(repo, planted.FakeGit(base={}), capsys)[1]


def test_an_owner_gap_is_never_read_through_a_link(repo: Path, capsys: pytest.CaptureFixture[str],
                                                   tmp_path_factory: pytest.TempPathFactory):
    change = live_only(repo)
    real = tmp_path_factory.mktemp('elsewhere') / 'owner-gap.md'
    real.write_text(planted.gap_text(item_id='7.76.00', change=change))
    (repo / GAP_REL).parent.mkdir(parents=True, exist_ok=True)
    (repo / GAP_REL).symlink_to(real)
    code, out = check_with(repo, planted.FakeGit(base={}), capsys)
    assert f'7.76.00: owner gap: {GAP_REL} is a link' in out
    assert (code, SHRUNK in out) == (1, False)


def test_propose_gap_writes_the_record_and_review_change_gap_signs_it(repo: Path, capsys: pytest.CaptureFixture[str]):
    change = live_only(repo)
    assert propose_gap(repo) == 0, out_of(capsys)
    assert f'proposed the owner gap of {change} for 7.76.00 ({GAP_REL})' in out_of(capsys)
    written = verdict.parse((repo / GAP_REL).read_text())
    assert written.front == {'item': '7.76.00', 'change': change, 'layer': 'e2e', 'approved': planted.GAP_APPROVED,
                             'proposed_by': 'coord/1', 'reviewer': '', 'sha': '', 'tree': ''}
    assert written.sections['Reasons'] == planted.GAP_REASONS
    code, out = check_with(repo, planted.FakeGit(base={}), capsys)
    assert (f'7.76.00: owner gap: {GAP_REL}: missing reviewer' in out, SHRUNK in out) == (True, False)   # proposed only
    assert review_gap(repo) == 0, out_of(capsys)
    assert verdict.parse((repo / GAP_REL).read_text()).front == {
        'item': '7.76.00', 'change': change, 'layer': 'e2e', 'approved': planted.GAP_APPROVED, 'proposed_by': 'coord/1',
        'reviewer': 'eval-2/a', 'sha': planted.SHA, 'tree': planted.TREE}
    code, out = check_with(repo, planted.FakeGit(base={}), capsys)
    assert (code, SHRUNK in out, 'owner gap' in out) == (1, True, False)


def test_propose_gap_takes_the_session_from_the_environment(repo: Path, monkeypatch: pytest.MonkeyPatch):
    live_only(repo)
    monkeypatch.setenv('FEATURE_GATE_SESSION', 'coord/env')
    assert gate(repo, 'propose-gap', '--item', '7.76.00', '--approved', planted.GAP_APPROVED, '--reason',
               planted.GAP_REASONS) == 0
    assert verdict.parse((repo / GAP_REL).read_text()).front['proposed_by'] == 'coord/env'


def test_propose_gap_refuses_without_a_reviewed_live_only_exemption(repo: Path, capsys: pytest.CaptureFixture[str]):
    live_only(repo, reviewed=False)
    assert propose_gap(repo) == 2
    assert ("7.76.00's live-only exemption is not reviewed, or its review does not hold: another session reviews it "
            'first (review-exemption)') in out_of(capsys)
    assert not (repo / GAP_REL).exists()


@pytest.mark.parametrize(('kind', 'layer'), OTHER_EXEMPTIONS)
def test_propose_gap_refuses_beside_another_exemption(repo: Path, capsys: pytest.CaptureFixture[str], kind: str,
                                                      layer: str):
    live_only(repo, kind=kind, layer=layer)
    assert propose_gap(repo) == 2
    assert ('7.76.00 has no live-only exemption of the e2e layer (or all): an owner gap closes only its e2e layer'
            in out_of(capsys))
    assert not (repo / GAP_REL).exists()


def test_propose_gap_refuses_an_item_with_no_exemption(repo: Path, capsys: pytest.CaptureFixture[str]):
    assert propose_gap(repo) == 2
    assert '7.76.00 has no live-only exemption of the e2e layer (or all)' in out_of(capsys)
    assert not (repo / GAP_REL).exists()
    assert propose_gap(repo, item='../../x') == 2
    assert "'../../x' is not an item id" in out_of(capsys)


@pytest.mark.parametrize(('over', 'message'), [
    ({'approved': 'today'}, "the approved time 'today' is not an ISO-8601 UTC time"),
    ({'approved': '2026-12-01T12:00:01Z'}, 'the approved time 2026-12-01T12:00:01Z is in the future'),
    ({'approved': '2026-11-01T00:00:00Z'}, 'the owner gap expired on 2026-11-15T00:00:00Z'),
    ({'reason': 'The live check passed.'}, "Reasons: quote the owner's approval"),
    ({'reason': 'x\nreviewer: eval-2/a'}, '--reason holds a newline or a control character'),
    ({'approved': f'{planted.GAP_APPROVED}\nsha: {planted.SHA}'}, '--approved holds a newline or a control character'),
])
def test_propose_gap_refuses_a_record_that_would_not_hold(repo: Path, capsys: pytest.CaptureFixture[str],
                                                          over: dict[str, str], message: str):
    live_only(repo)
    assert propose_gap(repo, **over) == 2
    assert message in out_of(capsys)
    assert not (repo / GAP_REL).exists()


def test_propose_gap_refuses_once_the_live_verdict_holds_and_never_overwrites_a_reviewed_record(
        repo: Path, capsys: pytest.CaptureFixture[str]):
    change = live_only(repo)
    gap_file(repo, change)
    before = (repo / GAP_REL).read_text()
    assert propose_gap(repo, session='coord/2') == 2
    assert (f'{GAP_REL} is reviewed: to propose another, delete it first (git rm {GAP_REL}: removing an owner gap '
            'takes no record) and propose again') in out_of(capsys)
    assert (repo / GAP_REL).read_text() == before
    (repo / GAP_REL).unlink()
    live_file(repo, change)
    assert propose_gap(repo) == 2
    assert "7.76.00's live verdict holds: its e2e layer is closed, so there is no gap to allow" in out_of(capsys)
    assert not (repo / GAP_REL).exists()


def test_review_change_gap_keeps_every_section_of_the_record(repo: Path, capsys: pytest.CaptureFixture[str]):
    """Signing owner-gap.md rewrites its front matter only, with its own fields (layer, approved) kept, and leaves
    every section as written, the proposer's Reasons and a reviewer's own Review alike; a refused review puts it back."""
    live_only(repo)
    assert propose_gap(repo) == 0
    rel = repo / GAP_REL
    front, body = rel.read_text().split('---\n', 2)[1:]
    body = '\n## Context\n\nThe candidate patch.\n' + body + '\n## Review\n\nRead the run log of b-live-7: green.\n'
    rel.write_text(f'---\n{front}---\n{body}')
    before = rel.read_text()
    assert review_gap(repo, session='coord/2') == 2   # the proposer's own root
    assert "the reviewer coord/2 shares the proposer coord/1's root" in out_of(capsys)
    assert rel.read_text() == before
    assert review_gap(repo) == 0, out_of(capsys)
    signed = rel.read_text()
    assert signed.split('---\n', 2)[2] == body
    record = verdict.parse(signed)
    assert (record.front['layer'], record.front['approved'], record.front['reviewer']) == (
        'e2e', planted.GAP_APPROVED, 'eval-2/a')
    assert list(record.sections) == ['Context', 'Reasons', 'Review']
    assert 'owner gap' not in check_with(repo, planted.FakeGit(base={}), capsys)[1]


def test_review_change_gap_refuses_a_record_that_does_not_hold(repo: Path, capsys: pytest.CaptureFixture[str]):
    """The review is check's rule for the record, before it is signed for good: here the exemption it names was
    edited after the proposal."""
    live_only(repo)
    assert propose_gap(repo) == 0
    edit_and_review_the_exemption(repo)
    before = (repo / GAP_REL).read_text()
    assert review_gap(repo) == 2
    out = out_of(capsys)
    assert 'the review does not hold:' in out
    assert f'the record {GAP_REL} says' in out
    assert (repo / GAP_REL).read_text() == before


def test_review_change_gap_refuses_a_sha_before_the_base_branchs_commit(repo: Path,
                                                                        capsys: pytest.CaptureFixture[str]):
    """As for every record, the review is of this change: its sha descends from where HEAD left the base branch."""
    live_only(repo)
    assert propose_gap(repo) == 0
    old = 'a' * 40
    git = planted.FakeGit(base=planted.base_from(repo), chain=(old, planted.BASE_SHA, planted.SHA, planted.HEAD))
    before = (repo / GAP_REL).read_text()
    assert review_gap(repo, sha=old, git=git) == 2
    assert f"the sha {old} does not descend from the base branch's commit {planted.BASE_SHA}" in out_of(capsys)
    assert (repo / GAP_REL).read_text() == before
    assert review_gap(repo, git=git) == 0, out_of(capsys)


def test_review_change_takes_one_record(repo: Path, capsys: pytest.CaptureFixture[str]):
    live_only(repo)
    assert gate(repo, 'review-change', '7.76.00', '--gap', '--retire', planted.PYTEST_ID, '--sha', planted.SHA,
               '--tree', planted.TREE, '--session', 'eval-2/a') == 2
    assert 'a record is one of --retire, --rewrite or --gap' in out_of(capsys)
    assert review_gap(repo) == 2
    assert f'no owner gap {GAP_REL} to review (propose-gap first)' in out_of(capsys)


def test_stats_counts_an_item_closed_by_its_owner_gap_as_exempt_with_a_note(repo: Path,
                                                                             capsys: pytest.CaptureFixture[str]):
    gap_file(repo, live_only(repo))
    capsys.readouterr()
    run(repo, 'stats')
    out = out_of(capsys)
    rows = {line.split()[0]: line.split()[1:] for line in out.splitlines()}
    assert rows['feature'] == ['2', '0', '3', '1', '0', '0']   # its e2e closed by the owner's gap: exempt
    assert ("note: 7.76.00 is exempt by an owner-approved gap (owner-gap.md): its e2e layer stays closed only until "
            'its live verdict is recorded') in out
