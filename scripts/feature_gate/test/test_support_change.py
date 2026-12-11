"""The support-change record (support_change.py; the owner's (B), 2026-12-10 23:18; voc-eval's five conditions): a
conftest whose only change is one autouse fixture is taken for unchanged by the carry, once a record names it and
another session reviewed it; any second change, an unreviewed or voided record, two recorded conftests in one chain or
any other difference keeps the entry moved, for an evaluator. On test_carry.py's planted repository under git."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from feature_gate import carry, registry, resolve, support_change
from test_carry import ITEM, TEST, TEST_FILE, carry_out, commit_all, entry, git, plant_accepted, run

CONFTEST = 'voc-datalake/lambda/conftest.py'
FIXTURE = 'the_deployment_is_not_frozen'
BLOCK = (f'@pytest.fixture(autouse=True)\ndef {FIXTURE}(monkeypatch):\n'
         "    monkeypatch.setenv('FROZEN', '0')\n\n\n")
BEFORE = 'import pytest\n\n\nLIMIT = 1\n'
AFTER = f'import pytest\n\n\n{BLOCK}LIMIT = 1\n'


# ---- the block and the machine check ----

def test_the_file_minus_the_fixture_block_is_the_file_before_it_was_added():
    assert support_change.without_fixture(AFTER, FIXTURE) == BEFORE
    assert support_change.without_fixture(BEFORE, FIXTURE) == BEFORE   # no such fixture: the file as it is


def test_a_fixture_extended_in_place_leaves_the_same_rest_on_both_sides():
    old = f'import pytest\n\n\n@pytest.fixture(autouse=True)\ndef {FIXTURE}(monkeypatch):\n    pass\n\n\nLIMIT = 1\n'
    assert support_change.without_fixture(old, FIXTURE) == support_change.without_fixture(AFTER, FIXTURE)


def file_entry(before: str = BEFORE, after: str = AFTER, **change: Any) -> dict[str, Any]:
    return {'path': CONFTEST, 'before': support_change.sha256(before), 'after': support_change.sha256(after),
            'fixture': FIXTURE, **change}


def test_one_autouse_fixture_added_passes_the_machine_check():
    assert support_change.machine_problems(file_entry(), BEFORE, AFTER) == []


@pytest.mark.parametrize(('after', 'why'), [
    (AFTER.replace('LIMIT = 1', 'LIMIT = 2'), 'is not the same before and after (a second change)'),
    (AFTER + '\n\ndef helper():\n    return 1\n', 'is not the same before and after (a second change)'),
    (AFTER.replace('(autouse=True)', ''), 'is not one top-level @pytest.fixture(autouse=True)'),
    (AFTER.replace('(autouse=True)', '(autouse=False)'), 'is not one top-level @pytest.fixture(autouse=True)'),
    (AFTER.replace('(autouse=True)', "(autouse=True, scope='session')"),
     'is not one top-level @pytest.fixture(autouse=True)'),
    (AFTER.replace('@pytest.fixture(autouse=True)\n', '@pytest.fixture(autouse=True)\n@pytest.mark.slow\n'),
     'is not one top-level @pytest.fixture(autouse=True)'),
    (AFTER + BLOCK, 'is not the same before and after (a second change)'),   # the fixture twice
    (BEFORE, 'the train did not change it'),
])
def test_any_second_change_fails_the_machine_check(after: str, why: str):
    problems = support_change.machine_problems(file_entry(after=after), BEFORE, after)
    assert any(why in p for p in problems), problems


def test_the_hashes_must_be_the_files_and_only_a_conftest_is_covered():
    assert any("is not the record's before" in p
               for p in support_change.machine_problems(file_entry(before='x\n'), BEFORE, AFTER))
    assert support_change.machine_problems({**file_entry(), 'path': 'voc-datalake/lambda/api/test/support.py'},
                                           BEFORE, AFTER) == [
        'voc-datalake/lambda/api/test/support.py: not a conftest.py (a record covers a conftest only)']


# ---- substitute: one recorded file, nothing else ----

def test_substitute_takes_one_recorded_change_for_none():
    records = {CONFTEST: [{'id': 'r', 'before': 'b', 'after': 'a'}]}
    now: dict[str, str | None] = {CONFTEST: 'a', 'other.py': 'o'}
    assert support_change.substitute({CONFTEST: 'b', 'other.py': 'o'}, now, records) == ('r', [])
    assert now[CONFTEST] == 'b'


def test_substitute_refuses_two_recorded_conftests_in_one_chain():
    other = 'voc-datalake/conftest.py'
    records = {CONFTEST: [{'id': 'r', 'before': 'b', 'after': 'a'}], other: [{'id': 's', 'before': 'b', 'after': 'a'}]}
    now: dict[str, str | None] = {CONFTEST: 'a', other: 'a'}
    rid, why = support_change.substitute({CONFTEST: 'b', other: 'b'}, now, records)
    assert rid is None
    assert 'more than one recorded support change' in why[0]


def test_substitute_takes_nothing_for_a_change_the_record_does_not_name():
    records = {CONFTEST: [{'id': 'r', 'before': 'b', 'after': 'a'}]}
    now: dict[str, str | None] = {CONFTEST: 'c'}
    assert support_change.substitute({CONFTEST: 'b'}, now, records) == (None, [])
    assert now[CONFTEST] == 'c'


# ---- on the planted repository: the carry, check and the revert ----

@pytest.fixture
def trained(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> tuple[Path, str]:
    """The accepted repository, then a train that adds one autouse fixture to the lambda conftest."""
    repo = plant_accepted(tmp_path)
    path = repo / CONFTEST
    path.write_text(path.read_text(encoding='utf-8') + '\n\n' + BLOCK, encoding='utf-8')
    train = commit_all(repo, 'the train: one autouse fixture')
    capsys.readouterr()
    return repo, train


def propose(repo: Path, train: str, *files: str) -> int:
    return run(repo, 'support-change', 'propose', 'm3-2-freeze', '--train', train,
               *[a for f in (files or (f'{CONFTEST}:{FIXTURE}',)) for a in ('--file', f)],
               '--reason', 'pins a production default every test assumed', '--session', 'lead-1/a')


def reviewed(repo: Path, train: str) -> None:
    assert propose(repo, train) == 0
    assert run(repo, 'support-change', 'review', 'm3-2-freeze', '--sha', 'HEAD', '--session', 'eval-2/a') == 0


def carried_and_checked(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """The carry written: the entry carried by the record, and check accepting it."""
    out = carry_out(repo, capsys, '--write')
    assert f'{ITEM}: {TEST}: carried from' in out
    assert entry(repo)[carry.CARRIED_KEY][support_change.CARRIED_SUPPORT_KEY] == 'm3-2-freeze'
    capsys.readouterr()
    assert run(repo, 'check') == 0


def carry_written(repo: Path, train: str, capsys: pytest.CaptureFixture[str]) -> str:
    """The record reviewed, the carry written and committed; the sha it was made at."""
    reviewed(repo, train)
    carry_out(repo, capsys, '--write')
    commit_all(repo, 'the carried records')
    return entry(repo)[carry.CARRIED_KEY]['to']


def record(repo: Path) -> dict[str, Any]:
    return json.loads((repo / support_change.record_path('m3-2-freeze')).read_text(encoding='utf-8'))


def test_without_a_record_the_conftest_change_moves_the_entry(trained: tuple[Path, str],
                                                              capsys: pytest.CaptureFixture[str]):
    repo, _ = trained
    assert f'{CONFTEST} changed' in carry_out(repo, capsys)


def test_an_unreviewed_record_carries_nothing(trained: tuple[Path, str], capsys: pytest.CaptureFixture[str]):
    repo, train = trained
    assert propose(repo, train) == 0
    out = carry_out(repo, capsys)
    assert f'{CONFTEST} changed' in out
    assert 'the support-change record m3-2-freeze carries nothing (not reviewed yet' in out


def test_a_reviewed_record_carries_the_entry_and_check_accepts_it(trained: tuple[Path, str],
                                                                  capsys: pytest.CaptureFixture[str]):
    repo, train = trained
    reviewed(repo, train)
    carried_and_checked(repo, capsys)


def test_its_proposer_cannot_review_it(trained: tuple[Path, str], capsys: pytest.CaptureFixture[str]):
    repo, train = trained
    assert propose(repo, train) == 0
    assert run(repo, 'support-change', 'review', 'm3-2-freeze', '--sha', 'HEAD', '--session', 'lead-1/b') == 2
    assert 'reviewed by its proposer' in capsys.readouterr().err


def test_a_second_change_in_the_conftest_is_refused_at_the_proposal(trained: tuple[Path, str],
                                                                     capsys: pytest.CaptureFixture[str]):
    repo, _ = trained
    path = repo / CONFTEST
    path.write_text(path.read_text(encoding='utf-8') + 'OTHER = 1\n', encoding='utf-8')
    train = commit_all(repo, 'a second change')
    assert propose(repo, train) == 2
    assert 'a second change' in capsys.readouterr().err


def test_another_change_in_the_evidence_still_moves_the_entry(trained: tuple[Path, str],
                                                               capsys: pytest.CaptureFixture[str]):
    repo, train = trained
    reviewed(repo, train)
    path = repo / TEST_FILE
    path.write_text(path.read_text(encoding='utf-8').replace('LIMIT = 2', 'LIMIT = 3'), encoding='utf-8')
    commit_all(repo, 'the test file changed too')
    assert 'changed outside its test functions' in carry_out(repo, capsys)


def test_a_conftest_changed_again_after_the_record_moves_the_entry(trained: tuple[Path, str],
                                                                    capsys: pytest.CaptureFixture[str]):
    repo, train = trained
    reviewed(repo, train)
    path = repo / CONFTEST
    path.write_text(path.read_text(encoding='utf-8') + 'LATER = 1\n', encoding='utf-8')
    commit_all(repo, 'the conftest changed again')
    assert f'{CONFTEST} changed' in carry_out(repo, capsys)


def test_a_revert_voids_the_record_and_moves_every_carry_back(trained: tuple[Path, str],
                                                               capsys: pytest.CaptureFixture[str]):
    repo, train = trained
    carried_at = carry_written(repo, train, capsys)
    capsys.readouterr()
    assert run(repo, 'carry', '--revert', carried_at) == 0
    assert record(repo)['voided_at'] == carried_at
    commit_all(repo, 'the revert')
    reg = registry.load(repo)
    reg_entry = next(e for e in reg.by_id[ITEM]['unit'] if resolve.test_id(e) == TEST)
    reg_entry.pop(carry.CARRIED_KEY)   # even a fresh carry: a voided record carries nothing again
    registry.save(repo, reg)
    out = carry_out(repo, capsys)
    assert f'{CONFTEST} changed' in out
    assert 'the support-change record m3-2-freeze carries nothing (voided at' in out
    capsys.readouterr()   # the same change under a new id is refused at the proposal
    assert run(repo, 'support-change', 'propose', 'm3-2-again', '--train', train, '--file',
               f'{CONFTEST}:{FIXTURE}', '--reason', 'again', '--session', 'lead-1/a') == 2
    assert 'a voided record named this change' in capsys.readouterr().err


def test_a_function_that_was_no_fixture_cannot_become_one_under_a_record():
    old = f'import pytest\n\n\ndef {FIXTURE}(monkeypatch):\n    pass\n\n\nLIMIT = 1\n'
    problems = support_change.machine_problems(file_entry(before=old), old, AFTER)
    assert f'{CONFTEST}: {FIXTURE} was there before and was not an autouse fixture' in problems


def test_a_revert_whose_record_is_gone_still_reverts_every_carry(trained: tuple[Path, str],
                                                                  capsys: pytest.CaptureFixture[str]):
    repo, train = trained
    carried_at = carry_written(repo, train, capsys)
    (repo / support_change.record_path('m3-2-freeze')).unlink()
    capsys.readouterr()
    assert run(repo, 'carry', '--revert', carried_at) == 0
    assert 'could not be voided' in capsys.readouterr().out
    assert entry(repo)[carry.CARRIED_KEY][carry.REVERTED_KEY] == carried_at


def test_check_refuses_a_carry_once_its_record_stops_counting(trained: tuple[Path, str],
                                                               capsys: pytest.CaptureFixture[str]):
    repo, train = trained
    carry_written(repo, train, capsys)
    capsys.readouterr()
    assert run(repo, 'check') == 0
    path = repo / support_change.record_path('m3-2-freeze')
    path.write_text(json.dumps({**record(repo), 'voided_at': train}, indent=2) + '\n', encoding='utf-8')
    capsys.readouterr()
    assert run(repo, 'check') == 1
    out = capsys.readouterr().out
    assert 'carried, but no longer carries' in out
    assert 'the support-change record m3-2-freeze carries nothing (voided at' in out


def test_a_review_on_a_commit_without_the_train_is_refused(trained: tuple[Path, str],
                                                            capsys: pytest.CaptureFixture[str]):
    repo, train = trained
    assert propose(repo, train) == 0
    capsys.readouterr()
    parent = git(repo, 'rev-parse', f'{train}^')
    assert run(repo, 'support-change', 'review', 'm3-2-freeze', '--sha', parent, '--session', 'eval-2/a') == 2
    assert "does not hold the record's train" in capsys.readouterr().err


def test_a_malformed_record_is_refused_at_its_review(trained: tuple[Path, str], capsys: pytest.CaptureFixture[str]):
    repo, train = trained
    assert propose(repo, train) == 0
    (repo / support_change.record_path('m3-2-freeze')).write_text('{not json', encoding='utf-8')
    capsys.readouterr()
    assert run(repo, 'support-change', 'review', 'm3-2-freeze', '--sha', 'HEAD', '--session', 'eval-2/a') == 2
    assert 'cannot be read' in capsys.readouterr().err


def test_product_code_changed_beside_the_recorded_conftest_still_carries_on_the_digest(
        trained: tuple[Path, str], capsys: pytest.CaptureFixture[str]):
    # The digest never covered product code (check kept an acceptance whose product module changed): with the only
    # change to the digest's inputs the recorded conftest, the entry carries as check took it before the change.
    repo, train = trained
    path = repo / 'voc-datalake/lambda/api/widget.py'
    path.write_text(path.read_text(encoding='utf-8').replace('return len(items)', 'return len(list(items))'),
                    encoding='utf-8')
    commit_all(repo, 'the product changed too')
    reviewed(repo, train)
    carried_and_checked(repo, capsys)


def test_a_link_among_the_digests_files_refuses_the_digest_route(trained: tuple[Path, str],
                                                                  capsys: pytest.CaptureFixture[str]):
    repo, train = trained
    reviewed(repo, train)
    support = repo / 'voc-datalake/lambda/api/test/support.py'
    copy = repo / 'voc-datalake/lambda/api/test/support_copy.py'
    copy.write_text(support.read_text(encoding='utf-8'), encoding='utf-8')
    support.unlink()
    support.symlink_to(copy.name)
    commit_all(repo, 'a support module turned into a link')
    out = carry_out(repo, capsys)
    assert f'{ITEM}: {TEST}: moved, for an evaluator' in out   # a link is never read: no route carries it
    assert f'{ITEM}: {TEST}: carried from' not in out


def test_an_acceptance_not_committed_refuses_the_digest_route(trained: tuple[Path, str],
                                                               capsys: pytest.CaptureFixture[str],
                                                               monkeypatch: pytest.MonkeyPatch):
    repo, train = trained
    reviewed(repo, train)
    monkeypatch.setattr(carry, 'recorded_at', lambda *_: None)
    out = carry_out(repo, capsys)
    assert 'the acceptance is not committed' in out
    assert f'{ITEM}: {TEST}: carried from' not in out


def test_a_verdict_edited_after_its_acceptance_refuses_the_digest_route(trained: tuple[Path, str],
                                                                       capsys: pytest.CaptureFixture[str]):
    # The route is bound to the acceptance: the commit that made it gives back the verdict's digest, and the entry's
    # own fields and verdict file are as that commit holds them.
    repo, train = trained
    reviewed(repo, train)
    path = repo / str(entry(repo)['verdict'])
    path.write_text(path.read_text(encoding='utf-8') + '\nA line added after the acceptance.\n', encoding='utf-8')
    commit_all(repo, 'the verdict edited')
    out = carry_out(repo, capsys)
    assert f'{ITEM}: {TEST}: carried from' not in out
    assert f'{ITEM}: {TEST}: moved, for an evaluator' in out
