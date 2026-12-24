"""scripts/check_tests_assert.py: which tests count as asserting, through their own helpers and the shared checks they
import from a sibling test module, each name resolved in its own module."""
from __future__ import annotations

import importlib.util
from pathlib import Path
from textwrap import dedent
from types import ModuleType

import pytest

SCRIPT = Path(__file__).resolve().parents[3] / 'scripts' / 'check_tests_assert.py'
#: A sibling test module's shared checks: one asserts (through a helper of its own), one does not, and one calls a
#: helper of its module's that does not (a test module's own asserting helper of that name must not answer for it).
SHARED = dedent('''
    def check_refused(answer):
        _expect_404(answer)

    def _expect_404(answer):
        assert answer == 404

    def log_it(answer):
        print(answer)

    def check_quietly(answer):
        _helper(answer)

    def _helper(answer):
        print(answer)

    def test_shared():
        assert True
''')
SIBLINGS = {'test_shared_checks': SHARED}


@pytest.fixture(scope='module')
def checker() -> ModuleType:
    spec = importlib.util.spec_from_file_location('check_tests_assert', SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _silent(checker: ModuleType, source: str, siblings: dict[str, str] | None = None) -> list[str]:
    return [line.split(' ', 1)[1] for line in checker.silent_tests('t.py', dedent(source), (siblings or {}).get)]


def test_a_test_that_asserts_nothing_is_listed(checker):
    assert _silent(checker, '''
        def test_quiet():
            print('nothing')
    ''') == ['test_quiet']


def test_a_local_helper_that_asserts_counts(checker):
    assert _silent(checker, '''
        def _check(value):
            assert value
        def test_checked():
            _check(1)
    ''') == []


@pytest.mark.parametrize('line', ['from test_shared_checks import check_refused',
                                  'from .test_shared_checks import check_refused'], ids=['absolute', 'relative'])
def test_a_shared_check_imported_from_a_sibling_test_module_counts_through_its_own_helpers(checker, line):
    assert _silent(checker, f'''
        {line}
        def test_refused():
            check_refused(404)
    ''', SIBLINGS) == []


def test_a_module_two_folders_up_is_no_sibling(checker):
    assert _silent(checker, '''
        from ..test_shared_checks import check_refused
        def test_refused():
            check_refused(404)
    ''', SIBLINGS) == ['test_refused']


def test_an_imported_check_counts_by_the_name_it_is_imported_as(checker):
    assert _silent(checker, '''
        from test_shared_checks import check_refused as refused
        def test_refused():
            refused(404)
    ''', SIBLINGS) == []


def test_an_imported_helper_that_asserts_nothing_is_still_listed(checker):
    assert _silent(checker, '''
        from test_shared_checks import log_it
        def test_logged():
            log_it(404)
    ''', SIBLINGS) == ['test_logged']


def test_a_sibling_function_the_test_does_not_import_is_not_its_name(checker):
    """Importing one name from a sibling brings none of its others: a call of ``check_refused`` imported from
    elsewhere (a dotted module) is not the sibling's."""
    assert _silent(checker, '''
        from test_shared_checks import log_it
        from package.test_shared_checks import check_refused
        def test_refused():
            log_it(1)
            check_refused(404)
    ''', SIBLINGS) == ['test_refused']


def test_a_later_import_of_the_name_from_elsewhere_rebinds_it(checker):
    assert _silent(checker, '''
        from test_shared_checks import check_refused
        from package.other import check_refused
        def test_refused():
            check_refused(404)
    ''', SIBLINGS) == ['test_refused']


def test_a_shared_check_s_own_calls_resolve_in_its_module_not_the_test_s(checker):
    """The sibling's ``check_quietly`` calls its module's ``_helper``, which asserts nothing; the test module's own
    asserting ``_helper`` does not answer for it."""
    assert _silent(checker, '''
        from test_shared_checks import check_quietly
        def _helper(answer):
            assert answer
        def test_quiet():
            check_quietly(1)
    ''', SIBLINGS) == ['test_quiet']


def test_a_local_helper_takes_the_place_of_an_imported_one_of_its_name(checker):
    assert _silent(checker, '''
        from test_shared_checks import check_refused
        def check_refused(answer):
            print(answer)
        def test_refused():
            check_refused(404)
    ''', SIBLINGS) == ['test_refused']


@pytest.mark.parametrize('line', [
    'from shared_checks import check_refused',        # not a test module
    'from test_shared_checks import test_shared as check_refused',  # a test function is never a helper
], ids=['not-a-test-module', 'a-test-function'])
def test_only_a_sibling_test_module_s_helpers_are_followed(checker, line):
    siblings = {**SIBLINGS, 'shared_checks': SHARED}
    assert _silent(checker, f'''
        {line}
        def test_refused():
            check_refused(404)
    ''', siblings) == ['test_refused']


def test_a_sibling_is_read_from_the_test_s_own_folder(checker, tmp_path):
    (tmp_path / 'test_shared_checks.py').write_text(SHARED, encoding='utf-8')
    test = tmp_path / 'test_it.py'
    test.write_text(dedent('''
        from test_shared_checks import check_refused, log_it
        def test_refused():
            check_refused(404)
        def test_logged():
            log_it(1)
    '''), encoding='utf-8')
    read = checker._sibling_of(str(test))
    assert read('test_shared_checks') == SHARED
    assert read('test_missing') is None
    assert [line.split(' ', 1)[1] for line in checker.silent_tests(str(test), test.read_text(), read)] == [
        'test_logged']
