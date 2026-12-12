"""register --replace (an unaccepted, never-rejected entry of the session's own root gives its place to another, its
author kept) and register's refusal of a bare name for a parametrized pytest test (read statically)."""
from __future__ import annotations

import shlex
from pathlib import Path
from typing import Any

import planted
import pytest
from feature_gate import checks, registry, resolve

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
    assert resolve.test_key(units(repo)[0], None) == (PARAM_FILE, 'test_every_route')


def test_register_refuses_a_case_id_on_a_test_that_is_not_parametrized(repo: Path, capsys: pytest.CaptureFixture[str]):
    node = f'{planted.PYTEST_ID}[1]'
    assert register(repo, node) == 2
    assert (f'{node} names a case, but {planted.PYTEST_ID} is not parametrized (no parametrize mark of its own, its '
            f"classes' or its module's): register {planted.PYTEST_ID}") in planted.out_of(capsys)
    assert units(repo) == []


FIXTURE_FILE = 'voc-datalake/lambda/api/test/test_fixture_cases.py'
FIXTURE_SOURCE = '''import pytest


@pytest.fixture(params=['a', 'b'])
def letter(request):
    return request.param


def test_letter(letter):
    assert letter
'''


def test_register_accepts_a_case_id_given_by_a_fixtures_params(repo: Path):
    planted.write(repo, FIXTURE_FILE, FIXTURE_SOURCE)
    assert register(repo, f'{FIXTURE_FILE}::test_letter[a]') == 0
    assert [e['node'] for e in units(repo)] == [f'{FIXTURE_FILE}::test_letter[a]']


def test_register_refuses_a_case_id_on_a_test_that_takes_no_params_fixture(repo: Path,
                                                                           capsys: pytest.CaptureFixture[str]):
    planted.write(repo, FIXTURE_FILE, FIXTURE_SOURCE + '\n\ndef test_plain():\n    assert True\n')
    planted.write(repo, 'voc-datalake/lambda/api/test/conftest.py',
                  'import pytest\n\n\n@pytest.fixture(params=[1, 2])\ndef number(request):\n    return request.param\n')
    node, bare = f'{FIXTURE_FILE}::test_plain[a]', f'{FIXTURE_FILE}::test_plain'
    assert register(repo, node) == 2
    assert f'{node} names a case, but {bare} is not parametrized' in planted.out_of(capsys)
    assert units(repo) == []


def test_register_accepts_a_case_id_given_by_a_conftests_params_fixture_the_test_takes(repo: Path):
    planted.write(repo, 'voc-datalake/lambda/api/conftest.py',
                  'import pytest\n\n\n@pytest.fixture(params=[1, 2])\ndef number(request):\n    return request.param\n')
    planted.write(repo, FIXTURE_FILE, 'def test_number(number):\n    assert number\n')
    assert register(repo, f'{FIXTURE_FILE}::test_number[1]') == 0
    assert [e['node'] for e in units(repo)] == [f'{FIXTURE_FILE}::test_number[1]']


def test_register_accepts_a_case_id_given_by_a_params_fixture_a_fixture_takes(repo: Path):
    planted.write(repo, FIXTURE_FILE, FIXTURE_SOURCE + '\n\n@pytest.fixture\ndef word(letter):\n    return letter * 2\n'
                                                       '\n\ndef test_word(word):\n    assert word\n')
    assert register(repo, f'{FIXTURE_FILE}::test_word[a]') == 0


def test_register_accepts_a_case_id_given_by_an_autouse_params_fixture(repo: Path):
    planted.write(repo, FIXTURE_FILE, 'import pytest\n\n\n@pytest.fixture(autouse=True, params=[1])\n'
                                      'def each(request):\n    return request.param\n\n\ndef test_x():\n    assert True\n')
    assert register(repo, f'{FIXTURE_FILE}::test_x[1]') == 0


def test_register_accepts_a_case_id_given_by_a_params_fixture_in_the_functions_usefixtures(repo: Path):
    planted.write(repo, FIXTURE_FILE, FIXTURE_SOURCE + '\n\n@pytest.mark.usefixtures("letter")\n'
                                                       'def test_used():\n    assert True\n')
    assert register(repo, f'{FIXTURE_FILE}::test_used[a]') == 0
    assert [e['node'] for e in units(repo)] == [f'{FIXTURE_FILE}::test_used[a]']


def test_register_accepts_a_case_id_given_by_a_params_fixture_in_the_classs_usefixtures(repo: Path):
    planted.write(repo, FIXTURE_FILE, FIXTURE_SOURCE + '\n\n@pytest.mark.usefixtures("letter")\nclass TestUsed:\n'
                                                       '    def test_x(self):\n        assert True\n')
    assert register(repo, f'{FIXTURE_FILE}::TestUsed::test_x[b]') == 0
    assert [e['node'] for e in units(repo)] == [f'{FIXTURE_FILE}::TestUsed::test_x[b]']


def test_register_accepts_a_case_id_given_by_a_params_fixture_in_a_module_pytestmark_usefixtures(repo: Path):
    planted.write(repo, FIXTURE_FILE, FIXTURE_SOURCE + '\n\npytestmark = [pytest.mark.usefixtures("letter")]\n\n\n'
                                                       'def test_used():\n    assert True\n')
    assert register(repo, f'{FIXTURE_FILE}::test_used[a]') == 0
    assert [e['node'] for e in units(repo)] == [f'{FIXTURE_FILE}::test_used[a]']


def test_register_refuses_a_case_id_when_usefixtures_names_a_fixture_without_params(repo: Path,
                                                                                    capsys: pytest.CaptureFixture[str]):
    planted.write(repo, FIXTURE_FILE, FIXTURE_SOURCE + '\n\n@pytest.fixture\ndef plain():\n    return 1\n\n\n'
                                                       '@pytest.mark.usefixtures("plain")\ndef test_used():\n'
                                                       '    assert True\n')
    node, bare = f'{FIXTURE_FILE}::test_used[a]', f'{FIXTURE_FILE}::test_used'
    assert register(repo, node) == 2
    assert f'{node} names a case, but {bare} is not parametrized' in planted.out_of(capsys)
    assert units(repo) == []


def test_register_accepts_a_case_id_a_conftest_hook_may_give(repo: Path):
    planted.write(repo, 'voc-datalake/lambda/api/test/conftest.py',
                  'def pytest_generate_tests(metafunc):\n    metafunc.parametrize("n", [1])\n')
    assert register(repo, f'{MODULE_ID}[1]') == 0
    assert [e['node'] for e in units(repo)] == [f'{MODULE_ID}[1]']


def test_register_refuses_a_case_id_when_a_conftest_above_is_not_utf8(repo: Path,
                                                                        capsys: pytest.CaptureFixture[str]):
    conftest = repo / 'voc-datalake/lambda/api/test/conftest.py'
    conftest.parent.mkdir(parents=True, exist_ok=True)
    conftest.write_bytes(b'# \xff\xfe not utf-8\n')
    assert register(repo, f'{MODULE_ID}[1]') != 0
    assert ('voc-datalake/lambda/api/test/conftest.py is not valid UTF-8: the gate cannot read whether it gives '
            f'{MODULE_ID} cases') in planted.out_of(capsys)


def test_register_accepts_a_case_id_under_a_class_with_a_base(repo: Path):
    planted.write(repo, FIXTURE_FILE, 'class Base:\n    pass\n\n\nclass TestKid(Base):\n    def test_x(self):\n'
                                      '        assert True\n')
    assert register(repo, f'{FIXTURE_FILE}::TestKid::test_x[1]') == 0


def test_register_accepts_a_case_id_under_a_module_pytestmark_parametrize(repo: Path):
    planted.write(repo, MODULE_MARK_FILE, MODULE_MARK_SOURCE)
    assert register(repo, f'{MODULE_MARK_FILE}::test_positive[2]') == 0
    assert [e['node'] for e in units(repo)] == [f'{MODULE_MARK_FILE}::test_positive[2]']


def test_register_replace_records_who_replaced_the_entry_and_what(repo: Path):
    assert register(repo, planted.PYTEST_ID, session='h2/a') == 0
    assert register(repo, MODULE_ID, '--replace', planted.PYTEST_ID, session='h2/sub-agent') == 0
    entry = units(repo)[0]
    assert (entry['written_by'], entry.get('replaced_by'), entry.get('replaces')) == (
        'h2/a', 'h2/sub-agent', planted.PYTEST_ID)
    assert checks._entry_shape('unit', entry) == []


def test_check_refuses_a_replacement_record_that_names_no_session(repo: Path):
    assert register(repo, planted.PYTEST_ID) == 0
    entry = {**units(repo)[0], 'replaced_by': None, 'replaces': planted.VITEST_ID}
    assert checks._entry_shape('unit', entry) == ['replaced_by must be a session id']


def test_check_refuses_a_replacement_record_that_names_no_test(repo: Path):
    assert register(repo, planted.PYTEST_ID) == 0
    entry = {**units(repo)[0], 'replaced_by': 'h2/b', 'replaces': ''}
    assert checks._entry_shape('unit', entry) == ['replaces must be the id of the test it replaced']


def test_register_replace_puts_another_layers_test_at_the_end_of_its_own_layer(repo: Path):
    mock_only = 'voc-datalake/frontend/e2e/tests/widget.spec.ts::Widget page > mock only'
    for test in (planted.VITEST_ID, planted.PYTEST_ID, planted.SPEC_ID):
        assert register(repo, test) == 0
    assert register(repo, mock_only, '--replace', planted.VITEST_ID, session='h2/b') == 0
    item = registry.load(repo).by_id['7.76.00']
    assert [e['node'] for e in item['unit']] == [planted.PYTEST_ID]
    assert [(e['title'], e['written_by']) for e in item['e2e']] == [
        ('Widget page > shows the count', 'h2/a'), ('Widget page > mock only', 'h2/a')]
