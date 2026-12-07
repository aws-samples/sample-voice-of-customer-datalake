"""A verdict carried forward with no replay (carry.py): on a real git repository in a temp dir (isolated git config),
an accepted test whose evidence is unchanged since its verdict is carried; any change its evidence depends on refuses
the carry, named, and the entry stays moved for an evaluator. The Mac's 13:39 red-first case: a carry whose break
target changed refuses to carry."""
from __future__ import annotations

import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import planted
import pytest
from feature_gate import carry, cli, gitio, pytest_static, registry, resolve, verdict

ITEM = '7.76.00'
TEST = planted.PYTEST_ID
TEST_FILE = 'voc-datalake/lambda/api/test/test_widget.py'
SUPPORT = 'voc-datalake/lambda/api/test/support.py'
DEEP = 'voc-datalake/lambda/api/test/deep.py'   # reached only through SUPPORT: the closure past resolve's one level
DEEPER = 'voc-datalake/lambda/api/test/deeper.py'   # reached only through DEEP: the closure's own later rounds
NOW = datetime(2026, 12, 7, 14, 0, 0, tzinfo=UTC)
LOCK = 'voc-datalake/package-lock.json'
LOCK_TEXT = ('{\n  "name": "x",\n  "version": "7.76.0",\n  "packages": {"": {"name": "x", "version": "7.76.0"}, '
             '"node_modules/a": {"version": "1.0.0"}}\n}\n')
#: The planted test file, importing a test-support module (so the digest covers it) with a helper and a constant.
TEST_TEXT = '''import pytest

from api.test.support import EXPECTED

LIMIT = 2


def helper():
    return 1


@pytest.fixture
def test_env():
    return 'env'


def test_data():
    return 2


def test_rows():
    return 0


def _build():
    return test_rows()


class TestWidget:
    WIDTH = 3

    def test_counts(self):
        assert helper() + 1 == EXPECTED == test_data() + _build()

    @pytest.mark.skip(reason='later')
    def test_skipped(self):
        assert True


def test_module_level():
    assert [1][0] == 1
'''


# jscpd:ignore-start — the git helpers as test_history.py has them, kept per file (no shared test module here)
@pytest.fixture(autouse=True)
def _isolated_git(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('GIT_CONFIG_GLOBAL', '/dev/null')
    monkeypatch.setenv('GIT_CONFIG_NOSYSTEM', '1')


def git(repo: Path, *args: str) -> str:
    done = subprocess.run(['git', '-C', str(repo), '-c', 'user.name=t', '-c', 'user.email=t@example.com', *args],  # noqa: S603, S607 — git from PATH, fixed words
                          check=True, capture_output=True, text=True)
    return done.stdout.strip()
# jscpd:ignore-end of the restated git helpers


def commit_all(repo: Path, message: str) -> str:
    git(repo, 'add', '-A')
    git(repo, 'commit', '-q', '-m', message)
    return git(repo, 'rev-parse', 'HEAD')


def run(repo: Path, *argv: str) -> int:
    return cli.main(list(argv), root=repo, git=gitio.run_git(repo), now=NOW)


def entry(repo: Path) -> dict[str, Any]:
    return next(e for e in registry.load(repo).by_id[ITEM]['unit'] if resolve.test_id(e) == TEST)


@pytest.fixture
def accepted(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> Path:
    """A planted repository under git: the test registered, its verdict given at commit A, the acceptance recorded at
    commit B (the records commit), the baseline written."""
    repo = plant_accepted(tmp_path)
    capsys.readouterr()
    return repo


def plant_accepted(tmp_path: Path, *, before: bool = False, legacy: bool = False,
                   deeper: bool = False) -> Path:
    """The ``accepted`` repository; ``before``: with a commit of the tree before the release under A (an upstream
    can then branch from it); ``legacy``: the entry without ``judged``; ``deeper``: DEEP imports a support module of
    its own, DEEPER (three imports away from the test)."""
    repo = planted.plant(tmp_path)
    planted.write(repo, TEST_FILE, TEST_TEXT)
    planted.write(repo, SUPPORT, 'from api.test.deep import DEEP  # noqa: F401 — a support module of its own\n\n'
                  'EXPECTED = 2\n')
    if deeper:
        planted.write(repo, DEEP, 'from api.test.deeper import DEEPER  # noqa: F401 — one more level\n\nDEEP = 1\n')
        planted.write(repo, DEEPER, 'DEEPER = 1\n')
    else:
        planted.write(repo, DEEP, 'DEEP = 1\n')
    planted.write(repo, '.nvmrc', '26.13.1\n')
    planted.write(repo, LOCK, LOCK_TEXT)
    git(repo, 'init', '-q', '-b', 'main')
    if before:
        commit_all(repo, 'the tree before the release')
    assert run(repo, 'register', ITEM, TEST, '--session', 'h2/a') == 0
    sha = commit_all(repo, 'the release and its test')
    found = resolve.resolve(repo, entry(repo))
    rel = planted.verdict_file(repo, ITEM, 'pytest', TEST, planted.verdict_text(
        item_id=ITEM, test=TEST, digest=found.digest, command=resolve.command(entry(repo)), sha=sha))
    assert run(repo, 'accept', ITEM, TEST, '--verdict', rel, '--session', 'eval-1/a') == 0
    if legacy:   # accepted before accept recorded what was judged
        reg = registry.load(repo)
        next(e for e in reg.by_id[ITEM]['unit'] if resolve.test_id(e) == TEST).pop(carry.JUDGED_KEY)
        registry.save(repo, reg)
    assert run(repo, 'baseline', '--init') == 0
    commit_all(repo, "the evaluator's records")
    return repo


@pytest.fixture
def legacy(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> Path:
    """The ``accepted`` repository with an acceptance from before ``judged``: the closed fallback (voc-eval's 15:42 (2))."""
    repo = plant_accepted(tmp_path, legacy=True)
    capsys.readouterr()
    return repo


def carry_out(repo: Path, capsys: pytest.CaptureFixture[str], *args: str) -> str:
    capsys.readouterr()
    assert run(repo, 'carry', *args) == 0
    return capsys.readouterr().out


def edit(repo: Path, rel: str, old: str, new: str) -> None:
    path = repo / rel
    text = path.read_text(encoding='utf-8')
    assert old in text
    path.write_text(text.replace(old, new), encoding='utf-8')


def test_only_another_test_added_beside_it_carries_and_check_accepts_it(accepted: Path,
                                                                       capsys: pytest.CaptureFixture[str]):
    edit(accepted, TEST_FILE, 'def test_module_level():', 'def test_added():\n    assert True\n\n\ndef test_module_level():')
    commit_all(accepted, 'another test beside it')
    assert run(accepted, 'check') == 1   # moved: its digest changed
    out = carry_out(accepted, capsys, '--write')
    assert f'{ITEM}: {TEST}: carried from' in out
    got = entry(accepted)[carry.CARRIED_KEY]
    assert got['by'] == carry.CARRY_BY
    assert not set(carry.FINGERPRINT_KEYS) & set(got)   # judged is the copy: the record keeps none
    # What was judged: the test file by its ast, every other file by its bytes, the toolchain as one hash.
    judged = entry(accepted)[carry.JUDGED_KEY]
    assert TEST_FILE not in judged['files_checked']
    assert LOCK not in judged['files_checked']
    assert carry.TOOLCHAIN_KEY in judged['files_checked']
    assert set(judged['test']) == {'own', 'module'}
    for rel in ('voc-datalake/lambda/api/widget.py', SUPPORT, 'voc-datalake/lambda/conftest.py'):
        assert judged['files_checked'][rel] == carry.file_hash(rel, (accepted / rel).read_text())
    capsys.readouterr()
    assert run(accepted, 'check') == 0
    assert '1 accepted carried (not replayed)' in capsys.readouterr().out


@pytest.mark.parametrize(('rel', 'old', 'new', 'reason'), [
    ('voc-datalake/lambda/api/widget.py', 'return len(items)', 'return len(list(items))',
     "the break's target voc-datalake/lambda/api/widget.py changed"),
    (TEST_FILE, 'LIMIT = 2', 'LIMIT = 3', 'changed outside its test functions'),
    (TEST_FILE, 'helper() + 1', 'helper() + 1 + 0', 'test TestWidget::test_counts itself changed'),
    (SUPPORT, 'EXPECTED = 2', 'EXPECTED = 2  # the same\nOTHER = 1', 'a file the test reads ' + SUPPORT + ' changed'),
    (TEST_FILE, 'WIDTH = 3', 'WIDTH = 4', 'changed outside its test functions'),
    (TEST_FILE, '    def test_counts(self):', '    @pytest.mark.slow\n    def test_counts(self):',
     'test TestWidget::test_counts itself changed'),
    (TEST_FILE, "return 'env'", "return 'other'", 'changed outside its test functions'),
    (TEST_FILE, 'return 2', 'return 3', 'changed outside its test functions'),
    (TEST_FILE, 'return 0', 'return 5', 'changed outside its test functions'),
    (TEST_FILE, 'def test_module_level():',
     "@mock.patch('os.getcwd')\ndef test_patching(_cwd):\n    pass\n\n\ndef test_module_level():",
     'changed outside its test functions'),
    (TEST_FILE, 'def test_module_level():', 'def test_defaulted(x=setup()):\n    pass\n\n\ndef test_module_level():',
     'changed outside its test functions'),
    (TEST_FILE, 'def test_module_level():', 'def test_binding(x=(LIMIT := 9)):\n    pass\n\n\ndef test_module_level():',
     'changed outside its test functions'),
    (TEST_FILE, 'def test_module_level():', 'def test_annotated(x: setup() = 1):\n    pass\n\n\ndef test_module_level():',
     'changed outside its test functions'),
    ('voc-datalake/lambda/api/test/deep.py', 'DEEP = 1', 'DEEP = 2',
     'a file the test reads voc-datalake/lambda/api/test/deep.py changed'),
], ids=['break-target', 'module-constant', 'the-test-itself', 'imported-support-module', 'class-attribute',
        'the-tests-own-decorator', 'fixture-named-test-env', 'a-test-named-helper-it-calls',
        'a-test-named-helper-reached-through-a-helper', 'another-test-patching-at-import',
        'another-test-with-a-default-that-calls', 'another-test-with-a-default-that-binds',
        'another-test-with-an-annotation-that-calls', 'support-of-support'])
def test_a_change_the_evidence_depends_on_refuses_the_carry(accepted: Path, capsys: pytest.CaptureFixture[str],
                                                            rel: str, old: str, new: str, reason: str):
    edit(accepted, TEST_FILE, *ADD_TEST)
    edit(accepted, rel, old, new)
    commit_all(accepted, 'a change')
    out = carry_out(accepted, capsys, '--write')
    assert f'{ITEM}: {TEST}: moved, for an evaluator:' in out
    assert reason in out
    assert carry.CARRIED_KEY not in entry(accepted)


def test_a_change_three_support_modules_away_refuses_the_carry(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    """The closure follows a support module's own support modules to the end (voc-eval's 13:50 (1) and 17:41): the
    test imports SUPPORT, SUPPORT imports DEEP, DEEP imports DEEPER, and only DEEPER changes."""
    repo = plant_accepted(tmp_path, deeper=True)
    edit(repo, TEST_FILE, *ADD_TEST)
    edit(repo, DEEPER, 'DEEPER = 1', 'DEEPER = 2')
    commit_all(repo, 'a support module three imports away moves')
    out = carry_out(repo, capsys, '--write')
    assert f'{ITEM}: {TEST}: moved, for an evaluator:' in out
    assert f'a file the test reads {DEEPER} changed' in out
    assert carry.CARRIED_KEY not in entry(repo)


@pytest.mark.parametrize(('old', 'new'), [
    ('return 1', 'return 1  # same value, another body'),
    ("    @pytest.mark.skip(reason='later')", "    @pytest.mark.skip(reason='much later')"),
    ('def test_module_level():', ("@pytest.mark.parametrize('n', [1, 2])\ndef test_cases(n):\n    assert n\n\n\n"
                                  'def test_module_level():')),
    ('def test_module_level():', ('class TestOther:\n    def test_x(self):\n        assert True\n\n\n'
                                  'def test_module_level():')),
], ids=['a-comment', 'another-tests-mark', 'another-test-added-with-a-parametrize-mark', 'another-test-class-added'])
def test_a_change_beside_the_evidence_carries(accepted: Path, capsys: pytest.CaptureFixture[str], old: str, new: str):
    edit(accepted, TEST_FILE, *ADD_TEST)
    edit(accepted, TEST_FILE, old, new)
    commit_all(accepted, 'a change beside it')
    assert f'{ITEM}: {TEST}: carried from' in carry_out(accepted, capsys, '--write')


def test_the_node_must_still_be_one_test(accepted: Path, capsys: pytest.CaptureFixture[str]):
    edit(accepted, TEST_FILE, 'class TestWidget:', 'class TestWidget:\n    def test_counts(self):\n        assert True\n')
    commit_all(accepted, 'a second test of the same name')
    out = carry_out(accepted, capsys, '--write')
    assert 'moved, for an evaluator: the node does not resolve to one test' in out


def test_an_exemption_recorded_since_the_acceptance_refuses_the_carry(accepted: Path,
                                                                     capsys: pytest.CaptureFixture[str]):
    planted.write(accepted, f'docs/test-verdicts/{ITEM}/exemption.md',
                  planted.record_text(item_id=ITEM, change='exemption e2e no-user-flow'))
    edit(accepted, TEST_FILE, 'def test_module_level():', 'def test_added():\n    assert True\n\n\ndef test_module_level():')
    commit_all(accepted, 'an exemption')
    out = carry_out(accepted, capsys, '--write')
    assert f'docs/test-verdicts/{ITEM}/exemption.md changed since' in out


@pytest.mark.parametrize('rel', ['.python-version', 'voc-datalake/frontend/package-lock.json', 'voc-datalake/pytest.ini'])
def test_a_toolchain_or_runner_change_carries_nothing(accepted: Path, capsys: pytest.CaptureFixture[str], rel: str):
    path = accepted / rel
    planted.write(accepted, rel, (path.read_text() if path.exists() else '') + '\n# changed\n')
    edit(accepted, TEST_FILE, 'def test_module_level():', 'def test_added():\n    assert True\n\n\ndef test_module_level():')
    commit_all(accepted, 'the toolchain moves')
    out = carry_out(accepted, capsys, '--write')
    # A pin changed, or a pin the evaluator's tree did not have joined: either way nothing carries.
    assert 'the toolchain changed since' in out
    assert carry.CARRIED_KEY not in entry(accepted)


def test_a_carried_acceptance_stops_carrying_once_its_break_target_changes(accepted: Path,
                                                                          capsys: pytest.CaptureFixture[str]):
    edit(accepted, TEST_FILE, 'def test_module_level():', 'def test_added():\n    assert True\n\n\ndef test_module_level():')
    commit_all(accepted, 'another test')
    carry_out(accepted, capsys, '--write')
    commit_all(accepted, 'the carry')
    edit(accepted, 'voc-datalake/lambda/api/widget.py', 'return len(items)', 'return len(list(items))')
    commit_all(accepted, 'the product moves after the carry')
    capsys.readouterr()
    assert run(accepted, 'check') == 1
    assert "carried, but no longer carries: the break's target voc-datalake/lambda/api/widget.py changed" in \
        capsys.readouterr().out


def test_a_carried_record_written_by_hand_is_refused(accepted: Path, capsys: pytest.CaptureFixture[str]):
    reg = registry.load(accepted)
    target = next(e for e in reg.by_id[ITEM]['unit'] if resolve.test_id(e) == TEST)
    target[carry.CARRIED_KEY] = {'from': 'abc', 'to': 'def', 'since': 'x', 'files_checked': [], 'at': 'x',
                                 'by': 'eval-1/a'}
    registry.save(accepted, reg)
    capsys.readouterr()
    assert run(accepted, 'check') == 1
    out = capsys.readouterr().out
    assert "carried: by 'eval-1/a' is not feature-gate/carry" in out
    assert "carried: from 'abc' is not the verdict's sha" in out


def test_the_audit_picks_a_tenth_at_least_five_and_every_carry_a_week_old():
    seed = 'nonce-a'
    fresh = {'since': '2026-12-07T10:00:00Z', 'at': '2026-12-07T10:00:00Z'}
    old = {'since': '2026-11-29T10:00:00Z', 'at': '2026-12-07T10:00:00Z'}
    many = [(f'test_{n}', fresh) for n in range(60)] + [('test_old', old)]
    picks = carry.audit_picks(many, seed, NOW)
    # A tenth, ceil(61 / 10) = 7, by the seed's hash; then the week-old carry, when the tenth did not take it.
    assert len(picks) == (7 if 'test_old' in picks[:7] else 8)
    assert 'test_old' in picks
    assert carry.audit_picks(many, seed, NOW) == picks   # the seed's pick: anyone with the seed gets the same
    assert carry.audit_picks(many, 'nonce-b', NOW) != picks   # another seed, another pick
    assert len(carry.audit_picks([(f't{n}', fresh) for n in range(3)], seed, NOW)) == 3
    assert len(carry.audit_picks([(f't{n}', fresh) for n in range(20)], seed, NOW)) == 5


ADD_TEST = ('def test_module_level():', 'def test_added():\n    assert True\n\n\ndef test_module_level():')


def test_revert_moves_a_trains_carries_back_and_they_stay_moved(accepted: Path, capsys: pytest.CaptureFixture[str]):
    edit(accepted, TEST_FILE, *ADD_TEST)
    head = commit_all(accepted, 'another test')
    carry_out(accepted, capsys, '--write')
    out = carry_out(accepted, capsys, '--revert', head)
    assert f'moved again, for an evaluator: {TEST}' in out
    assert entry(accepted)[carry.CARRIED_KEY][carry.REVERTED_KEY] == head
    # The next carry does not take it again, and check holds it moved.
    again = carry_out(accepted, capsys, '--write')
    assert f'its carry was reverted at {head}' in again
    capsys.readouterr()
    assert run(accepted, 'check') == 1
    assert 'its carry was reverted at' in capsys.readouterr().out


# jscpd:ignore-start — the carry cases restate the planted repository and its edit-and-carry steps, kept per case so each reads alone
def test_a_replay_accept_drops_the_carried_record(accepted: Path, capsys: pytest.CaptureFixture[str]):
    edit(accepted, TEST_FILE, *ADD_TEST)
    sha = commit_all(accepted, 'another test')
    carry_out(accepted, capsys, '--write')
    found = resolve.resolve(accepted, entry(accepted))
    rel = planted.verdict_file(accepted, ITEM, 'pytest', TEST, planted.verdict_text(
        item_id=ITEM, test=TEST, digest=found.digest, command=resolve.command(entry(accepted)), sha=sha))
    assert run(accepted, 'accept', ITEM, TEST, '--verdict', rel, '--session', 'eval-1/a') == 0
    assert carry.CARRIED_KEY not in entry(accepted)
    capsys.readouterr()
    assert run(accepted, 'check') == 0
# jscpd:ignore-end of the restated carry cases


def test_a_lockfile_whose_only_change_is_the_releases_version_carries(accepted: Path,
                                                                      capsys: pytest.CaptureFixture[str]):
    planted.write(accepted, LOCK, LOCK_TEXT.replace('7.76.0', '7.77.0'))
    edit(accepted, TEST_FILE, *ADD_TEST)
    commit_all(accepted, 'the next release bumps it')
    assert 'carried from' in carry_out(accepted, capsys)
    # A dependency's version moving is a toolchain change: nothing carries.
    planted.write(accepted, LOCK, LOCK_TEXT.replace('7.76.0', '7.77.0').replace('1.0.0', '1.0.1'))
    commit_all(accepted, 'a dependency moves')
    assert 'the toolchain changed since' in carry_out(accepted, capsys)


def test_a_nested_test_named_helper_is_compared_as_the_modules_own(accepted: Path, capsys: pytest.CaptureFixture[str]):
    edit(accepted, TEST_FILE, 'def helper():\n    return 1', 'def helper():\n    def test_inner():\n        return 1\n    return test_inner()')
    sha = commit_all(accepted, 'a nested helper')
    entry_now = entry(accepted)
    found = resolve.resolve(accepted, entry_now)
    rel = planted.verdict_file(accepted, ITEM, 'pytest', TEST, planted.verdict_text(
        item_id=ITEM, test=TEST, digest=found.digest, command=resolve.command(entry_now), sha=sha))
    assert run(accepted, 'accept', ITEM, TEST, '--verdict', rel, '--session', 'eval-1/a') == 0
    commit_all(accepted, 'records again')
    edit(accepted, TEST_FILE, 'return 1\n    return test_inner()', 'return 2\n    return test_inner()')
    commit_all(accepted, 'the nested helper changes')
    out = carry_out(accepted, capsys)
    assert 'changed outside its test functions' in out


def test_the_registry_entry_takes_the_carried_key_only_as_the_tool_writes_it():
    assert set(carry.CARRIED_KEYS) == {'from', 'to', 'trains', 'since', 'base', 'at', 'by'}
    assert set(carry.FINGERPRINT_KEYS) == {'files_checked', 'test', 'records'}
    d = carry.Decision(base='c' * 40, fingerprint={'files_checked': {'x': None}, 'test': {}, 'records': {}})
    got = json.loads(json.dumps(carry.record(None, 'a' * 40, 'b' * 40, d, NOW)))
    assert got['by'] == carry.CARRY_BY
    assert carry.shape_problems(got, 'a' * 40) == []
    assert set(got) == {*carry.CARRIED_KEYS, *carry.FINGERPRINT_KEYS}   # the fallback's record keeps its copy
    d.judged = True
    assert set(carry.record(None, 'a' * 40, 'b' * 40, d, NOW)) == set(carry.CARRIED_KEYS)   # judged is the copy
    half = {**got, 'test': None}
    del half['records']
    assert 'carried: holds files_checked, test but not all of files_checked, test, records' in \
        carry.shape_problems(half, 'a' * 40)


def drop_unreachable(repo: Path) -> None:
    git(repo, 'reflog', 'expire', '--expire=now', '--all')
    git(repo, 'gc', '-q', '--prune=now')


def land_on_a_new_upstream(repo: Path, *, keep_old: bool = False) -> None:
    """A train lands: its commits rebased onto an upstream commit (new shas, the same content), the old ones gone
    (``keep_old``: still held by a branch, as the train's own tree holds them)."""
    if keep_old:
        git(repo, 'branch', 'the-old-train')
    git(repo, 'checkout', '-q', '--orphan', 'upstream')
    git(repo, 'rm', '-r', '-q', '--cached', '.')
    planted.write(repo, 'UPSTREAM.md', 'another train\n')
    git(repo, 'add', 'UPSTREAM.md')
    git(repo, 'commit', '-q', '-m', 'upstream')
    (repo / 'UPSTREAM.md').unlink()
    git(repo, 'checkout', '-q', '-f', 'main')
    git(repo, 'rebase', '-q', '--onto', 'upstream', '--root', 'main')
    drop_unreachable(repo)


def test_a_landed_train_carries_with_the_verdicts_sha_gone(accepted: Path, capsys: pytest.CaptureFixture[str]):
    """voc-eval's 14:06 red test: carried in the train's tree, then landed (every commit rewritten, the verdict's sha
    gone); check still holds the carry when the files match, and refuses it when one does not."""
    edit(accepted, TEST_FILE, *ADD_TEST)
    commit_all(accepted, 'another test')
    assert 'carried from' in carry_out(accepted, capsys, '--write')
    commit_all(accepted, 'the carry')
    sha = entry(accepted)['accepted_at']
    land_on_a_new_upstream(accepted)
    assert not gitio.is_commit(gitio.run_git(accepted), sha)
    capsys.readouterr()
    assert run(accepted, 'check') == 0, capsys.readouterr().out
    edit(accepted, DEEP, 'DEEP = 1', 'DEEP = 2')
    commit_all(accepted, 'the support moves')
    capsys.readouterr()
    assert run(accepted, 'check') == 1
    assert f'carried, but no longer carries: a file the test reads {DEEP} changed' in capsys.readouterr().out


def test_an_older_acceptances_first_carry_needs_the_verdicts_sha(legacy: Path, capsys: pytest.CaptureFixture[str]):
    """voc-eval's 15:42 (2): no `judged`, the verdict's sha gone and no carry made before: nothing says what was
    judged, so it is replayed once."""
    edit(legacy, TEST_FILE, *ADD_TEST)
    commit_all(legacy, 'another test')
    land_on_a_new_upstream(legacy)
    out = carry_out(legacy, capsys, '--write')
    assert 'is not here, the entry records nothing as judged, and no carry record holds it' in out
    assert carry.CARRIED_KEY not in entry(legacy)


def test_an_older_acceptance_carries_from_its_verdicts_sha_and_then_from_its_record(
        legacy: Path, capsys: pytest.CaptureFixture[str]):
    edit(legacy, TEST_FILE, *ADD_TEST)
    commit_all(legacy, 'another test')
    assert 'carried from' in carry_out(legacy, capsys, '--write')
    commit_all(legacy, 'the carry')
    land_on_a_new_upstream(legacy)
    capsys.readouterr()
    assert run(legacy, 'check') == 0, capsys.readouterr().out
    edit(legacy, DEEP, 'DEEP = 1', 'DEEP = 2')
    commit_all(legacy, 'the support moves')
    capsys.readouterr()
    assert run(legacy, 'check') == 1
    assert f'carried, but no longer carries: a file the test reads {DEEP} changed' in capsys.readouterr().out


# jscpd:ignore-start — the carry cases restate the planted repository and its edit-and-carry steps, kept per case so each reads alone
def test_an_older_acceptance_judged_on_a_staged_tree_is_replayed_once(tmp_path: Path,
                                                                      capsys: pytest.CaptureFixture[str]):
    """The fallback takes the verdict's sha as what was judged only when it gives back the verdict's digest."""
    repo = planted.plant(tmp_path)
    planted.write(repo, TEST_FILE, TEST_TEXT)
    planted.write(repo, SUPPORT, 'EXPECTED = 2\n')
    git(repo, 'init', '-q', '-b', 'main')
    assert run(repo, 'register', ITEM, TEST, '--session', 'h2/a') == 0
    t0 = commit_all(repo, 'T0')
    edit(repo, TEST_FILE, '== test_data() + _build()', "== test_data() + _build(), 'counts'")   # T1, staged
    found = resolve.resolve(repo, entry(repo))
    rel = planted.verdict_file(repo, ITEM, 'pytest', TEST, planted.verdict_text(
        item_id=ITEM, test=TEST, digest=found.digest, command=resolve.command(entry(repo)), sha=t0))
    assert run(repo, 'accept', ITEM, TEST, '--verdict', rel, '--session', 'eval-1/a') == 0
    reg = registry.load(repo)
    next(e for e in reg.by_id[ITEM]['unit'] if resolve.test_id(e) == TEST).pop(carry.JUDGED_KEY)
    registry.save(repo, reg)
    assert run(repo, 'baseline', '--init') == 0
    commit_all(repo, "T1 and the evaluator's records")
    edit(repo, TEST_FILE, 'def test_module_level():', 'def test_added():\n    assert True\n\n\ndef test_module_level():')
    commit_all(repo, 'another test')
    assert f"the verdict's sha {t0} does not give back its digest" in carry_out(repo, capsys)


def test_accept_records_what_was_judged_and_an_edit_to_it_is_refused(accepted: Path,
                                                                     capsys: pytest.CaptureFixture[str]):
    judged = entry(accepted)[carry.JUDGED_KEY]
    assert judged['files_checked'][DEEP] == carry.file_hash(DEEP, (accepted / DEEP).read_text())
    assert TEST_FILE not in judged['files_checked']
    assert set(judged['test']) == {'own', 'module'}
    edit(accepted, TEST_FILE, *ADD_TEST)
    edit(accepted, DEEP, 'DEEP = 1', 'DEEP = 2')
    reg = registry.load(accepted)
    e = next(x for x in reg.by_id[ITEM]['unit'] if resolve.test_id(x) == TEST)
    e[carry.JUDGED_KEY]['files_checked'][DEEP] = carry.file_hash(DEEP, 'DEEP = 2\n')   # judged rewritten to fit
    registry.save(accepted, reg)
    commit_all(accepted, 'a change and a judged to fit it')
    assert 'entry.judged changed since the acceptance was recorded' in carry_out(accepted, capsys)
# jscpd:ignore-end of the restated carry cases


# jscpd:ignore-start — the carry cases restate the planted repository and its edit-and-carry steps, kept per case so each reads alone
def test_accept_records_nothing_as_judged_when_the_evidence_cannot_be_compared(tmp_path: Path,
                                                                               capsys: pytest.CaptureFixture[str]):
    repo = planted.plant(tmp_path)
    planted.write(repo, TEST_FILE, TEST_TEXT)
    planted.write(repo, SUPPORT, 'EXPECTED = 2\n')
    git(repo, 'init', '-q', '-b', 'main')
    assert run(repo, 'register', ITEM, TEST, '--session', 'h2/a') == 0
    sha = commit_all(repo, 'the release')
    planted.write(repo, 'voc-datalake/lambda/api/test/conftest.py', 'import pytest\n')   # untracked, in the digest
    found = resolve.resolve(repo, entry(repo))
    rel = planted.verdict_file(repo, ITEM, 'pytest', TEST, planted.verdict_text(
        item_id=ITEM, test=TEST, digest=found.digest, command=resolve.command(entry(repo)), sha=sha))
    capsys.readouterr()
    assert run(repo, 'accept', ITEM, TEST, '--verdict', rel, '--session', 'eval-1/a') == 0
    assert 'nothing recorded as judged' in capsys.readouterr().out
    assert carry.JUDGED_KEY not in entry(repo)
# jscpd:ignore-end of the restated carry cases


def test_an_upstream_change_to_the_break_target_at_landing_is_refused(tmp_path: Path,
                                                                     capsys: pytest.CaptureFixture[str]):
    """quality review, round 2: a train rebased onto an upstream that changed the break's target. The rebased records
    commit holds that change, so the product side is compared with what the verdict's sha held (the record)."""
    repo = plant_accepted(tmp_path, before=True)
    before = git(repo, 'rev-list', '--max-parents=0', 'HEAD')
    edit(repo, TEST_FILE, *ADD_TEST)
    commit_all(repo, 'another test')
    assert 'carried from' in carry_out(repo, capsys, '--write')
    commit_all(repo, 'the carry')
    git(repo, 'checkout', '-q', '-b', 'upstream', before)
    edit(repo, 'voc-datalake/lambda/api/widget.py', 'return len(items)', 'return len(list(items))')
    commit_all(repo, 'upstream moves the product')
    git(repo, 'checkout', '-q', 'main')
    git(repo, 'rebase', '-q', '--onto', 'upstream', before, 'main')
    drop_unreachable(repo)
    capsys.readouterr()
    assert run(repo, 'check') == 1
    assert ("carried, but no longer carries: the break's target voc-datalake/lambda/api/widget.py changed"
            in capsys.readouterr().out)


# jscpd:ignore-start — the carry cases restate the planted repository and its edit-and-carry steps, kept per case so each reads alone
def test_a_first_carry_after_a_landing_whose_upstream_moved_a_deep_support_file_refuses(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    """Round 3's blocker (quality, first-principles): the support file two imports away changed upstream, the train
    rebased onto it, and only then the first carry: `judged` still holds what the evaluator ran."""
    repo = plant_accepted(tmp_path, before=True)
    before = git(repo, 'rev-list', '--max-parents=0', 'HEAD')
    edit(repo, TEST_FILE, *ADD_TEST)
    commit_all(repo, 'another test')
    git(repo, 'checkout', '-q', '-b', 'upstream', before)
    edit(repo, DEEP, 'DEEP = 1', 'DEEP = 2')
    commit_all(repo, 'upstream moves a support module')
    git(repo, 'checkout', '-q', 'main')
    git(repo, 'rebase', '-q', '--onto', 'upstream', before, 'main')
    drop_unreachable(repo)
    out = carry_out(repo, capsys, '--write')
    assert f'{ITEM}: {TEST}: moved, for an evaluator: a file the test reads {DEEP} changed' in out


def test_a_decision_recorded_upstream_and_landed_with_the_train_refuses_the_carry(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    """Quality review (gate round 1): the rebased records commit holds an upstream decision.md; `judged` holds the
    item's records as the evaluator's tree had them."""
    repo = plant_accepted(tmp_path, before=True)
    before = git(repo, 'rev-list', '--max-parents=0', 'HEAD')
    edit(repo, TEST_FILE, *ADD_TEST)
    commit_all(repo, 'another test')
    git(repo, 'checkout', '-q', '-b', 'upstream', before)
    planted.write(repo, f'docs/test-verdicts/{ITEM}/decision.md', planted.record_text(item_id=ITEM, change='kind fix'))
    commit_all(repo, 'upstream records a decision')
    git(repo, 'checkout', '-q', 'main')
    git(repo, 'rebase', '-q', '--onto', 'upstream', before, 'main')
    drop_unreachable(repo)
    out = carry_out(repo, capsys, '--write')
    assert f'docs/test-verdicts/{ITEM}/decision.md changed since the acceptance was recorded' in out
# jscpd:ignore-end of the restated carry cases


def test_an_older_acceptance_refuses_an_upstream_decision_landed_with_its_train(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    """Quality review (gate round 2): no judged, the old train still here, the rebased acceptance commit holds an
    upstream decision.md: the verdict's sha and that commit differ on it, so what was judged is not known."""
    repo = plant_accepted(tmp_path, before=True, legacy=True)
    before = git(repo, 'rev-list', '--max-parents=0', 'HEAD')
    edit(repo, TEST_FILE, *ADD_TEST)
    commit_all(repo, 'another test')
    git(repo, 'branch', 'the-old-train')
    git(repo, 'checkout', '-q', '-b', 'upstream', before)
    planted.write(repo, f'docs/test-verdicts/{ITEM}/decision.md', planted.record_text(item_id=ITEM, change='kind fix'))
    commit_all(repo, 'upstream records a decision')
    git(repo, 'checkout', '-q', 'main')
    git(repo, 'rebase', '-q', '--onto', 'upstream', before, 'main')
    out = carry_out(repo, capsys, '--write')
    assert f'differ on docs/test-verdicts/{ITEM}/decision.md' in out


def test_one_run_reads_each_commits_registry_and_the_toolchain_once(accepted: Path):
    """Quality review (gate rounds 2 and 3): `check` decides every carried entry; the registry at a commit and the
    toolchain list are the same for the whole run, so each is read once, however many entries ask."""
    real = gitio.run_git(accepted)
    calls: list[list[str]] = []

    def counting(args: list[str]) -> str | None:
        calls.append(args)
        return real(args)

    edit(accepted, TEST_FILE, *ADD_TEST)
    commit_all(accepted, 'another test')
    e = entry(accepted)
    item = registry.load(accepted).by_id[ITEM]
    v, error = verdict.read_file(accepted, str(e['verdict']))
    assert v is not None, error
    for _ in range(3):   # three entries' worth of decisions in one run
        assert carry.decide(counting, accepted, item, e, v, resolve.resolve(accepted, e)).carries
    registry_reads = [a for a in calls if a[:1] == ['ls-tree']]
    assert len(registry_reads) == len({tuple(a) for a in registry_reads})   # never the same commit twice
    assert sum(1 for a in calls if 'ls-files' in a and carry.TOOLCHAIN[0] in a) == 1


def test_check_refuses_a_judged_of_the_wrong_shape(accepted: Path, capsys: pytest.CaptureFixture[str]):
    """Commit review (gate round 3): the registry's own shape check names a malformed judged, whatever carries."""
    reg = registry.load(accepted)
    e = next(x for x in reg.by_id[ITEM]['unit'] if resolve.test_id(x) == TEST)
    e[carry.JUDGED_KEY]['records']['entry.accepted_by'] = '0' * 64   # the entry's own fields are never judged's
    registry.save(accepted, reg)
    capsys.readouterr()
    assert run(accepted, 'check') == 1
    assert f'{carry.JUDGED_KEY} is not {{files_checked:' in capsys.readouterr().out


def test_a_reject_drops_the_carry_and_what_was_judged(accepted: Path, capsys: pytest.CaptureFixture[str]):
    edit(accepted, TEST_FILE, *ADD_TEST)
    sha = commit_all(accepted, 'another test')
    carry_out(accepted, capsys, '--write')
    found = resolve.resolve(accepted, entry(accepted))
    rel = verdict.reject_path(ITEM, 'pytest', TEST, 1)
    planted.write(accepted, rel, planted.verdict_text(
        item_id=ITEM, test=TEST, digest=found.digest, command=resolve.command(entry(accepted)), sha=sha,
        outcome='REJECT', evaluator='eval-2/a'))
    assert run(accepted, 'reject', ITEM, TEST, '--verdict', rel, '--session', 'eval-2/a') == 0
    assert carry.CARRIED_KEY not in entry(accepted)
    assert carry.JUDGED_KEY not in entry(accepted)


def test_a_linked_toolchain_pin_carries_nothing(accepted: Path, capsys: pytest.CaptureFixture[str]):
    (accepted / '.nvmrc').unlink()
    planted.write(accepted, 'pins/node', '26.13.1\n')
    (accepted / '.nvmrc').symlink_to('pins/node')
    edit(accepted, TEST_FILE, *ADD_TEST)
    commit_all(accepted, 'the pin becomes a link')
    assert '.nvmrc is a link: nothing carries' in carry_out(accepted, capsys)


def test_an_edit_to_the_verdict_does_not_make_its_commit_the_acceptances(
        accepted: Path, capsys: pytest.CaptureFixture[str]):
    """Security review (gate round 1): a word changed in the verdict and `judged` rewritten in the same commit to
    fit a changed support file. The acceptance's commit is the one that made the acceptance, so the edit is seen."""
    rel = entry(accepted)['verdict']
    edit(accepted, rel, 'It asserts the count the user sees.', 'It asserts the count each user sees.')
    edit(accepted, DEEP, 'DEEP = 1', 'DEEP = 2')
    reg = registry.load(accepted)
    e = next(x for x in reg.by_id[ITEM]['unit'] if resolve.test_id(x) == TEST)
    e[carry.JUDGED_KEY]['files_checked'][DEEP] = carry.file_hash(DEEP, 'DEEP = 2\n')
    registry.save(accepted, reg)
    edit(accepted, TEST_FILE, *ADD_TEST)
    commit_all(accepted, 'a verdict word, and judged made to fit')
    assert 'entry.judged changed since the acceptance was recorded' in carry_out(accepted, capsys)


def squash(repo: Path) -> None:
    git(repo, 'checkout', '-q', '--orphan', 'fresh')
    git(repo, 'commit', '-q', '-m', 'a new train, squashed')
    git(repo, 'branch', '-D', 'main')
    drop_unreachable(repo)


def test_a_squash_over_a_changed_test_file_carries_nothing(accepted: Path, capsys: pytest.CaptureFixture[str]):
    """`judged` is bound to the commit that made the acceptance giving back the verdict's digest (security review):
    a squash folds the later test-file change into that commit, so nothing ties judged to the verdict there."""
    edit(accepted, TEST_FILE, *ADD_TEST)
    commit_all(accepted, 'another test')
    carry_out(accepted, capsys, '--write')
    commit_all(accepted, 'the carry')
    squash(accepted)
    capsys.readouterr()
    run(accepted, 'check')   # the squash's own release history is red here too (one commit)
    assert "carried, but no longer carries: judged does not hold the files the verdict's digest names" in \
        capsys.readouterr().out


def test_a_re_acceptance_with_a_judged_of_another_tree_is_refused(accepted: Path, capsys: pytest.CaptureFixture[str]):
    """Security review (gate round 2): un-accept, then re-accept in a later commit with a judged hashed from a
    weakened tree. The commit that made the acceptance must give back the verdict's digest with judged's hashes."""
    reg = registry.load(accepted)
    e = next(x for x in reg.by_id[ITEM]['unit'] if resolve.test_id(x) == TEST)
    kept = dict(e)
    e['accepted_at'] = None
    registry.save(accepted, reg)
    rel = kept['verdict']
    text = (accepted / rel).read_text()
    (accepted / rel).unlink()
    commit_all(accepted, 'the acceptance taken out')
    edit(accepted, SUPPORT, 'EXPECTED = 2', 'EXPECTED = 3')   # the weakened tree
    reg = registry.load(accepted)
    e = next(x for x in reg.by_id[ITEM]['unit'] if resolve.test_id(x) == TEST)
    e.update(kept)
    e[carry.JUDGED_KEY]['files_checked'][SUPPORT] = carry.file_hash(SUPPORT, (accepted / SUPPORT).read_text())
    registry.save(accepted, reg)
    (accepted / rel).write_text(text)
    commit_all(accepted, 'the same acceptance put back, over another tree')
    assert "judged does not hold the files the verdict's digest names" in carry_out(accepted, capsys)


def test_a_test_not_at_the_top_of_its_module_is_never_compared_as_none():
    """first-principles review, round 2: resolve finds a test under an if; the frame does not, and two Nones are no
    match."""
    text = 'if True:\n    def test_x():\n        assert True\n'
    assert carry.pytest_frame(text, ['test_x'], pytest_static.config(Path('/nonexistent'))) is None
    unread = {'test': {'own': None, 'module': None}, 'files_checked': {}, 'records': {}}
    assert carry._differences(unread, unread, {}, 'test_x', 'b' * 40) == [   # the comparison itself
        (f'the test test_x cannot be found in its file at {"b" * 40} or now (only a test at the top of its module or '
         'class is compared)')]


def test_a_support_module_reached_through_a_link_carries_nothing(accepted: Path, capsys: pytest.CaptureFixture[str]):
    (accepted / DEEP).unlink()
    planted.write(accepted, 'voc-datalake/lambda/api/test/real_deep.py', 'DEEP = 1\n')
    (accepted / DEEP).symlink_to('real_deep.py')
    edit(accepted, TEST_FILE, *ADD_TEST)
    commit_all(accepted, 'a link')
    assert f'imports {DEEP} through a link' in carry_out(accepted, capsys)


def test_a_replayed_acceptance_carries_again(accepted: Path, capsys: pytest.CaptureFixture[str]):
    """A replay's accept rewrites the verdict file in place: its commit is the acceptance's (quality review)."""
    edit(accepted, TEST_FILE, *ADD_TEST)
    sha = commit_all(accepted, 'another test')
    found = resolve.resolve(accepted, entry(accepted))
    rel = planted.verdict_file(accepted, ITEM, 'pytest', TEST, planted.verdict_text(
        item_id=ITEM, test=TEST, digest=found.digest, command=resolve.command(entry(accepted)), sha=sha))
    assert run(accepted, 'accept', ITEM, TEST, '--verdict', rel, '--session', 'eval-1/a') == 0
    commit_all(accepted, "the replay's records")
    edit(accepted, TEST_FILE, 'def test_added():', 'def test_added_again():\n    assert True\n\n\ndef test_added():')
    commit_all(accepted, 'and another test')
    assert f'{ITEM}: {TEST}: carried from {sha}' in carry_out(accepted, capsys, '--write')


def test_a_deleted_toolchain_file_carries_nothing(accepted: Path, capsys: pytest.CaptureFixture[str]):
    (accepted / '.nvmrc').unlink()
    edit(accepted, TEST_FILE, *ADD_TEST)
    commit_all(accepted, 'the pin goes')
    assert 'the toolchain changed since' in carry_out(accepted, capsys)


# jscpd:ignore-start — the carry cases restate the planted repository and its edit-and-carry steps, kept per case so each reads alone
def test_carry_lists_a_carried_entry_that_no_longer_carries(accepted: Path, capsys: pytest.CaptureFixture[str]):
    edit(accepted, TEST_FILE, *ADD_TEST)
    commit_all(accepted, 'another test')
    carry_out(accepted, capsys, '--write')
    commit_all(accepted, 'the carry')
    edit(accepted, 'voc-datalake/lambda/api/widget.py', 'return len(items)', 'return len(list(items))')
    commit_all(accepted, 'the product moves')
    out = carry_out(accepted, capsys, '--write')
    assert f"{ITEM}: {TEST}: moved, for an evaluator: the break's target" in out
    assert '0 carried, 1 moved' in out
# jscpd:ignore-end of the restated carry cases


def test_an_older_acceptances_record_that_does_not_match_its_verdicts_sha_is_refused(
        legacy: Path, capsys: pytest.CaptureFixture[str]):
    edit(legacy, TEST_FILE, *ADD_TEST)
    commit_all(legacy, 'another test')
    carry_out(legacy, capsys, '--write')
    reg = registry.load(legacy)
    target = next(e for e in reg.by_id[ITEM]['unit'] if resolve.test_id(e) == TEST)
    target[carry.CARRIED_KEY]['files_checked'][SUPPORT] = '0' * 64
    registry.save(legacy, reg)
    capsys.readouterr()
    assert run(legacy, 'check') == 1
    assert "the carry record does not match the verdict's sha" in capsys.readouterr().out


def test_a_deleted_conftest_refuses_the_carry(accepted: Path, capsys: pytest.CaptureFixture[str]):
    (accepted / 'voc-datalake/lambda/conftest.py').unlink()
    edit(accepted, TEST_FILE, *ADD_TEST)
    commit_all(accepted, 'the conftest goes')
    # The conftest left the digest: the acceptance's commit no longer gives back the verdict's digest with them.
    assert "judged does not hold the files the verdict's digest names" in carry_out(accepted, capsys)


def test_a_support_closure_past_its_cap_carries_nothing(accepted: Path, capsys: pytest.CaptureFixture[str],
                                                         monkeypatch: pytest.MonkeyPatch):
    edit(accepted, TEST_FILE, *ADD_TEST)
    commit_all(accepted, 'another test')
    monkeypatch.setattr(carry, 'SUPPORT_CAP', 2)   # the test file, its support module, then DEEP: one past it
    assert 'the test-support modules it reaches pass 2 files' in carry_out(accepted, capsys)


def test_a_kind_change_refuses_the_carry(accepted: Path, capsys: pytest.CaptureFixture[str]):
    reg = registry.load(accepted)
    reg.by_id[ITEM]['kind'] = 'fix'
    registry.save(accepted, reg)
    edit(accepted, TEST_FILE, *ADD_TEST)
    commit_all(accepted, 'the kind moves')
    assert 'item.kind changed since the acceptance was recorded' in carry_out(accepted, capsys)


def test_the_staged_tree_is_the_base_so_a_revert_to_the_older_commit_refuses(tmp_path: Path,
                                                                           capsys: pytest.CaptureFixture[str]):
    """The evaluator judged a staged tree (T1) and recorded HEAD (T0) as its sha: the carry compares with T1, the tree
    judged, so the test put back as T0 had it is a change, not a match."""
    repo = planted.plant(tmp_path)
    planted.write(repo, TEST_FILE, TEST_TEXT)
    planted.write(repo, SUPPORT, 'EXPECTED = 2\n')
    git(repo, 'init', '-q', '-b', 'main')
    assert run(repo, 'register', ITEM, TEST, '--session', 'h2/a') == 0
    t0 = commit_all(repo, 'T0')
    edit(repo, TEST_FILE, '== test_data()', "== test_data(), 'counts'")   # T1, staged, not committed
    found = resolve.resolve(repo, entry(repo))
    rel = planted.verdict_file(repo, ITEM, 'pytest', TEST, planted.verdict_text(
        item_id=ITEM, test=TEST, digest=found.digest, command=resolve.command(entry(repo)), sha=t0))
    assert run(repo, 'accept', ITEM, TEST, '--verdict', rel, '--session', 'eval-1/a') == 0
    assert run(repo, 'baseline', '--init') == 0
    t1 = commit_all(repo, "T1 and the evaluator's records")
    edit(repo, TEST_FILE, "== test_data(), 'counts'", '== test_data()')   # back to T0's test
    commit_all(repo, 'the test as T0 had it')
    out = carry_out(repo, capsys)
    assert 'the test TestWidget::test_counts itself changed since what was judged' in out
    assert t1   # the staged tree T1's commit made the acceptance: judged holds T1, not T0


VITEST_GREEN = ' \N{CHECK MARK} src/widget.test.ts > Widget > counts 3ms\n Tests  1 passed | 1 skipped (2)'
VITEST_RED = '```\n\N{MULTIPLICATION SIGN} src/widget.test.ts > Widget > counts\n Tests  1 failed | 1 skipped\n```'


VITEST_CONFIG = 'voc-datalake/frontend/vitest.config.ts'
CONFIG_HELPER = 'voc-datalake/frontend/canvasResolve.ts'


@pytest.mark.parametrize(('rel', 'old', 'new'), [
    (planted.VITEST_ID.partition('::')[0], '// a comment', '//  a comment'),
    (CONFIG_HELPER, "'a'", "'b'"),
], ids=['the-test-file-by-one-byte', 'a-module-the-runner-config-imports'])
def test_a_vitest_test_refuses_on_its_file_or_its_configs_imports(tmp_path: Path, capsys: pytest.CaptureFixture[str],
                                                                  rel: str, old: str, new: str):
    repo = planted.plant(tmp_path)
    planted.write(repo, VITEST_CONFIG, "import { alias } from './canvasResolve'\n\nexport default { alias }\n")
    planted.write(repo, CONFIG_HELPER, "export const alias = 'a'\n")
    git(repo, 'init', '-q', '-b', 'main')
    assert run(repo, 'register', ITEM, planted.VITEST_ID, '--session', 'h2/a') == 0
    sha = commit_all(repo, 'the release and its test')
    e = next(x for x in registry.load(repo).by_id[ITEM]['unit'] if resolve.test_id(x) == planted.VITEST_ID)
    given = planted.verdict_file(repo, ITEM, 'vitest', planted.VITEST_ID, planted.verdict_text(
        item_id=ITEM, test=planted.VITEST_ID, digest=resolve.resolve(repo, e).digest, command=resolve.command(e),
        sha=sha, sections={'Green': '\n'.join(f'Run {n}:\n```\n{VITEST_GREEN}\n```' for n in (1, 2, 3)),
                           'Red': VITEST_RED}))
    assert run(repo, 'accept', ITEM, planted.VITEST_ID, '--verdict', given, '--session', 'eval-1/a') == 0
    assert run(repo, 'baseline', '--init') == 0
    commit_all(repo, "the evaluator's records")
    edit(repo, rel, old, new)
    commit_all(repo, 'one byte')
    # Moved: the train landed, its verdict's sha no longer HEAD's ancestor (a config's import alone does not move the
    # digest); the train's tree still holds the old commits, as the first carry needs.
    land_on_a_new_upstream(repo, keep_old=True)
    assert f'a file the test reads {rel} changed since' in carry_out(repo, capsys)


# jscpd:ignore-start — the carry cases restate the planted repository and its edit-and-carry steps, kept per case so each reads alone
def test_a_later_carry_run_keeps_the_train_that_made_a_carry(accepted: Path, capsys: pytest.CaptureFixture[str]):
    edit(accepted, TEST_FILE, *ADD_TEST)
    first = commit_all(accepted, 'another test')
    carry_out(accepted, capsys, '--write')
    commit_all(accepted, 'the carry')
    planted.write(accepted, 'docs/unrelated.md', 'nothing the test reads\n')
    commit_all(accepted, 'the next train')
    assert 'feature_gate carry: 0 carried, 0 moved' in carry_out(accepted, capsys, '--write')
    assert entry(accepted)[carry.CARRIED_KEY]['to'] == first   # --revert of that train still finds it
    assert f'moved again, for an evaluator: {TEST}' in carry_out(accepted, capsys, '--revert', first)
# jscpd:ignore-end of the restated carry cases


def test_a_file_joining_the_digest_after_a_carry_refuses_it_though_the_record_is_there(
        accepted: Path, capsys: pytest.CaptureFixture[str]):
    edit(accepted, TEST_FILE, *ADD_TEST)
    commit_all(accepted, 'another test')
    carry_out(accepted, capsys, '--write')
    commit_all(accepted, 'the carry')
    planted.write(accepted, 'voc-datalake/lambda/api/test/conftest.py', 'import pytest\n')
    commit_all(accepted, 'a conftest joins')
    capsys.readouterr()
    assert run(accepted, 'check') == 1
    assert ("carried, but no longer carries: judged does not hold the files the verdict's digest names"
            in capsys.readouterr().out)


def test_revert_finds_a_carry_a_later_train_made_again(accepted: Path, capsys: pytest.CaptureFixture[str]):
    edit(accepted, TEST_FILE, *ADD_TEST)
    first = commit_all(accepted, 'another test')
    carry_out(accepted, capsys, '--write')
    commit_all(accepted, 'the carry')
    edit(accepted, TEST_FILE, 'def test_added():', 'def test_added_again():\n    assert True\n\n\ndef test_added():')
    second = commit_all(accepted, 'and another: the digest moves again')
    assert 'carried from' in carry_out(accepted, capsys, '--write')
    assert entry(accepted)[carry.CARRIED_KEY]['trains'] == [first, second]
    assert f'moved again, for an evaluator: {TEST}' in carry_out(accepted, capsys, '--revert', first)


def test_revert_takes_a_full_sha_the_clone_no_longer_holds(accepted: Path, capsys: pytest.CaptureFixture[str]):
    edit(accepted, TEST_FILE, *ADD_TEST)
    commit_all(accepted, 'another test')
    carry_out(accepted, capsys, '--write')
    gone = 'f' * 40
    reg = registry.load(accepted)
    rec = next(e for e in reg.by_id[ITEM]['unit'] if resolve.test_id(e) == TEST)[carry.CARRIED_KEY]
    rec['to'], rec['trains'] = gone, [gone]
    registry.save(accepted, reg)
    assert f'moved again, for an evaluator: {TEST}' in carry_out(accepted, capsys, '--revert', gone)


def test_the_seed_is_refused_outside_the_audit(accepted: Path):
    assert run(accepted, 'carry', '--write', '--seed', 'nonce-1') == 2


def test_revert_of_a_sha_with_no_carries_says_so_and_fails(accepted: Path, capsys: pytest.CaptureFixture[str]):
    head = git(accepted, 'rev-parse', 'HEAD')
    capsys.readouterr()
    assert run(accepted, 'carry', '--revert', head) == 1
    assert '0 carry(ies) reverted' in capsys.readouterr().out


def test_the_audit_takes_the_evaluators_seed(accepted: Path, capsys: pytest.CaptureFixture[str]):
    edit(accepted, TEST_FILE, *ADD_TEST)
    commit_all(accepted, 'another test')
    carry_out(accepted, capsys, '--write')
    out = carry_out(accepted, capsys, '--audit', '--seed', 'nonce-1')
    assert f'replay {ITEM}: {TEST} (carried by ' in out   # the item named: one test can serve two items
    assert 'seed nonce-1' in out
    assert run(accepted, 'carry', '--audit') == 2   # never a seed whoever builds the train could choose


def test_a_since_after_its_at_is_audited():
    fresh = {'since': '2026-12-07T13:00:00Z', 'at': '2026-12-07T13:30:00Z'}
    after_at = {'since': '2026-12-07T13:45:00Z', 'at': '2026-12-07T13:30:00Z'}   # before now, after its at
    many = [(f'test_{n}', fresh) for n in range(60)]
    assert 'test_odd' not in carry.audit_picks([*many, ('test_odd', fresh)], 'seed', NOW)   # not in the tenth
    assert 'test_odd' in carry.audit_picks([*many, ('test_odd', after_at)], 'seed', NOW)
