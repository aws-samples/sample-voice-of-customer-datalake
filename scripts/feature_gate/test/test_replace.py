"""register --replace (an unaccepted, never-rejected entry of the session's own root gives its place to another, its
author kept) and register's refusal of a bare name for a parametrized pytest test (read statically)."""
from __future__ import annotations

import shlex
from pathlib import Path
from typing import Any

import planted
import pytest
from feature_gate import registry, resolve

PARAM_FILE = 'voc-datalake/lambda/api/test/test_cases.py'
PARAM_SOURCE = '''import pytest

ROUTES = {('GET', '/a'): 1, ('PUT', '/a'): 2}


@pytest.mark.parametrize('n', [1, 2])
def test_doubles(n):
    assert n * 2 == n + n


@pytest.mark.parametrize('route', sorted(ROUTES), ids=lambda route: f'{route[0]} {route[1]}')
def test_every_route(route):
    assert ROUTES[route] > 0


@pytest.mark.parametrize('n', [1, 2])
class TestEach:
    def test_positive(self, n):
        assert n > 0
'''
MODULE_MARK_FILE = 'voc-datalake/lambda/api/test/test_module_mark.py'
MODULE_MARK_SOURCE = '''import pytest

pytestmark = [pytest.mark.parametrize('n', [1, 2])]


def test_positive(n):
    assert n > 0
'''
MODULE_ID = 'voc-datalake/lambda/api/test/test_widget.py::test_module_level'
COLLECT = 'bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake'


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ('FEATURE_GATE_SESSION', 'FEATURE_GATE_BASE_REF', 'FEATURE_GATE_ESCALATIONS', 'GITHUB_ACTIONS'):
        monkeypatch.delenv(name, raising=False)


def register(repo: Path, test_id: str, *extra: str, session: str = 'h2/a') -> int:
    return planted.run(repo, 'register', '7.76.00', test_id, '--session', session, *extra)


def units(repo: Path) -> list[dict[str, Any]]:
    return registry.load(repo).by_id['7.76.00']['unit']


def change_entry(repo: Path, **change: Any) -> None:
    reg = registry.load(repo)
    reg.by_id['7.76.00']['unit'][0].update(change)
    registry.save(repo, reg)


def refused_replace(repo: Path, capsys: pytest.CaptureFixture[str], **change: Any) -> str:
    """Registers the planted test, changes its entry, and returns what a replace of it says (it must refuse)."""
    assert register(repo, planted.PYTEST_ID) == 0
    change_entry(repo, **change)
    planted.out_of(capsys)
    assert register(repo, MODULE_ID, '--replace', planted.PYTEST_ID) == 2
    assert [e['node'] for e in units(repo)] == [planted.PYTEST_ID]
    return planted.out_of(capsys)


def test_register_replace_swaps_an_unaccepted_never_rejected_entry(repo: Path, capsys: pytest.CaptureFixture[str]):
    assert register(repo, planted.PYTEST_ID) == 0
    assert register(repo, MODULE_ID, '--replace', planted.PYTEST_ID) == 0
    assert [e['node'] for e in units(repo)] == [MODULE_ID]
    assert f'replaced {planted.PYTEST_ID} (unaccepted, never rejected) with {MODULE_ID}' in planted.out_of(capsys)


def test_register_replace_keeps_the_old_entrys_author(repo: Path):
    assert register(repo, planted.PYTEST_ID, session='h2/a') == 0
    assert register(repo, MODULE_ID, '--replace', planted.PYTEST_ID, session='h2/sub-agent') == 0
    assert [(e['node'], e['written_by']) for e in units(repo)] == [(MODULE_ID, 'h2/a')]


def test_register_replace_refuses_another_roots_test(repo: Path, capsys: pytest.CaptureFixture[str]):
    assert register(repo, planted.PYTEST_ID, session='h2/a') == 0
    assert register(repo, MODULE_ID, '--replace', planted.PYTEST_ID, session='h3/b') == 2
    assert f"{planted.PYTEST_ID} is h2/a's test: only a session of h2 replaces it (not h3/b)" in planted.out_of(capsys)
    assert [(e['node'], e['written_by']) for e in units(repo)] == [(planted.PYTEST_ID, 'h2/a')]


def test_register_replace_refuses_an_entry_with_no_valid_author(repo: Path, capsys: pytest.CaptureFixture[str]):
    out = refused_replace(repo, capsys, written_by=None)
    assert f'{planted.PYTEST_ID} names no author (written_by None is not a session id): it is never replaced' in out


def test_register_refuses_a_second_case_of_a_registered_test_function(repo: Path,
                                                                     capsys: pytest.CaptureFixture[str]):
    planted.write(repo, PARAM_FILE, PARAM_SOURCE)
    first, second = f'{PARAM_FILE}::test_doubles[1]', f'{PARAM_FILE}::test_doubles[2]'
    assert register(repo, first) == 0
    assert register(repo, second) == 2
    assert (f'{second}: names the same test as {first} (one entry per test function in an item: swap the case with '
            f'--replace {first})') in planted.out_of(capsys)
    assert [e['node'] for e in units(repo)] == [first]


def test_register_replace_swaps_one_case_of_a_test_function_for_another(repo: Path):
    planted.write(repo, PARAM_FILE, PARAM_SOURCE)
    first, second = f'{PARAM_FILE}::test_doubles[1]', f'{PARAM_FILE}::test_doubles[2]'
    assert register(repo, first) == 0
    assert register(repo, second, '--replace', first) == 0
    assert [e['node'] for e in units(repo)] == [second]


def test_register_replace_refuses_an_accepted_entry(repo: Path, capsys: pytest.CaptureFixture[str]):
    out = refused_replace(repo, capsys, accepted_by='eval-1/a', accepted_at=planted.SHA, verdict='docs/test-verdicts/x.md')
    assert (f'{planted.PYTEST_ID} is accepted for 7.76.00 (by eval-1/a at {planted.SHA}): an accepted test is never '
            'replaced') in out


def test_register_replace_refuses_an_entry_that_names_only_a_verdict(repo: Path, capsys: pytest.CaptureFixture[str]):
    out = refused_replace(repo, capsys, verdict='docs/test-verdicts/x.md')
    assert f'{planted.PYTEST_ID} is accepted for 7.76.00 (by None at None): an accepted test is never replaced' in out


def test_register_replace_refuses_an_ever_rejected_entry(repo: Path, capsys: pytest.CaptureFixture[str]):
    out = refused_replace(repo, capsys, rejections=[{'by': 'eval-1/a', 'at': planted.SHA, 'digest': 'a' * 64,
                                                     'reasons': 'No break.'}])
    assert (f'{planted.PYTEST_ID} was rejected 1 time(s) for 7.76.00: a rejected test leaves only through a reviewed '
            f'`retire {planted.PYTEST_ID}` record') in out


def test_register_replace_refuses_an_entry_marked_for_a_rewrite(repo: Path, capsys: pytest.CaptureFixture[str]):
    out = refused_replace(repo, capsys, needs_rewrite=True)
    assert f'{planted.PYTEST_ID} was rejected 0 time(s) for 7.76.00' in out


def test_register_replace_refuses_a_test_not_registered(repo: Path, capsys: pytest.CaptureFixture[str]):
    assert register(repo, MODULE_ID, '--replace', planted.PYTEST_ID) == 2
    assert f'{planted.PYTEST_ID} is not registered for 7.76.00: nothing to replace' in planted.out_of(capsys)
    assert units(repo) == []


def test_register_replace_refuses_the_test_itself(repo: Path, capsys: pytest.CaptureFixture[str]):
    assert register(repo, planted.PYTEST_ID) == 0
    assert register(repo, planted.PYTEST_ID, '--replace', planted.PYTEST_ID) == 2
    assert f'--replace names {planted.PYTEST_ID} itself: a test is replaced by another one' in planted.out_of(capsys)


def test_register_replace_keeps_the_entrys_place_among_several(repo: Path):
    planted.write(repo, PARAM_FILE, PARAM_SOURCE)
    first, last = f'{PARAM_FILE}::test_doubles[1]', f'{PARAM_FILE}::test_every_route[GET /a]'
    for test in (first, planted.PYTEST_ID, last):
        assert register(repo, test) == 0
    assert register(repo, MODULE_ID, '--replace', planted.PYTEST_ID) == 0
    assert [e['node'] for e in units(repo)] == [first, MODULE_ID, last]


def test_register_refuses_a_bare_name_for_a_literal_parametrized_test(repo: Path, capsys: pytest.CaptureFixture[str]):
    planted.write(repo, PARAM_FILE, PARAM_SOURCE)
    node = f'{PARAM_FILE}::test_doubles'
    assert register(repo, node) == 2
    assert (f'{node} is parametrized: register one case, {node}[<case>] (list its cases with `{COLLECT} '
            f'-p no:cacheprovider --no-cov --collect-only -q {shlex.quote(node)}`)') in planted.out_of(capsys)
    assert units(repo) == []


def test_register_refuses_a_bare_name_for_a_computed_parametrized_test(repo: Path,
                                                                       capsys: pytest.CaptureFixture[str]):
    planted.write(repo, PARAM_FILE, PARAM_SOURCE)
    assert register(repo, f'{PARAM_FILE}::test_every_route') == 2
    assert f'{PARAM_FILE}::test_every_route is parametrized: register one case' in planted.out_of(capsys)


def test_register_refuses_a_bare_name_under_a_class_level_parametrize(repo: Path, capsys: pytest.CaptureFixture[str]):
    planted.write(repo, PARAM_FILE, PARAM_SOURCE)
    assert register(repo, f'{PARAM_FILE}::TestEach::test_positive') == 2
    assert f'{PARAM_FILE}::TestEach::test_positive is parametrized: register one case' in planted.out_of(capsys)


def test_register_refuses_a_bare_name_under_a_module_pytestmark_parametrize(repo: Path,
                                                                           capsys: pytest.CaptureFixture[str]):
    planted.write(repo, MODULE_MARK_FILE, MODULE_MARK_SOURCE)
    assert register(repo, f'{MODULE_MARK_FILE}::test_positive') == 2
    assert f'{MODULE_MARK_FILE}::test_positive is parametrized: register one case' in planted.out_of(capsys)


def test_register_accepts_a_case_id_of_a_literal_parametrized_test(repo: Path):
    planted.write(repo, PARAM_FILE, PARAM_SOURCE)
    assert register(repo, f'{PARAM_FILE}::test_doubles[2]') == 0
    assert [e['node'] for e in units(repo)] == [f'{PARAM_FILE}::test_doubles[2]']


def test_register_accepts_a_case_id_of_a_computed_parametrized_test(repo: Path):
    planted.write(repo, PARAM_FILE, PARAM_SOURCE)
    assert register(repo, f'{PARAM_FILE}::test_every_route[PUT /a]') == 0
    assert [e['node'] for e in units(repo)] == [f'{PARAM_FILE}::test_every_route[PUT /a]']


def test_register_accepts_a_case_id_that_holds_double_colons(repo: Path):
    planted.write(repo, PARAM_FILE, PARAM_SOURCE)
    node = f'{PARAM_FILE}::test_every_route[GET a::b]'
    assert register(repo, node) == 0
    assert resolve.test_key(units(repo)[0]) == (PARAM_FILE, 'test_every_route')
