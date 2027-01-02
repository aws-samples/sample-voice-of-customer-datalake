"""scripts/check_test_imports.py: which test imports of an API module are refused (through ``api.`` in the API's tests,
both ways in one file anywhere) and which are kept."""
from __future__ import annotations

import importlib.util
from pathlib import Path
from textwrap import dedent
from types import ModuleType
from unittest.mock import patch

import pytest

SCRIPT = Path(__file__).resolve().parents[3] / 'scripts' / 'check_test_imports.py'
MODULES = {'projects', 'metrics_handler', 'settings_handler'}


@pytest.fixture(scope='module')
def checker() -> ModuleType:
    spec = importlib.util.spec_from_file_location('check_test_imports', SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _refused(checker: ModuleType, path: str, source: str) -> list[str]:
    return [line.split(' ', 1)[0] for line in checker.refused_imports(path, dedent(source), MODULES)]


@pytest.mark.parametrize('source', [
    'from api.metrics_handler import _matches_query\n',
    'from api import projects\n',
    'import api.settings_handler\n',
    'def test_it():\n    from api.projects import generate_personas\n',
])
def test_an_api_test_importing_an_api_module_through_api_is_refused(checker, source):
    assert len(_refused(checker, 'lambda/api/test/test_x.py', source)) == 1


def test_an_api_test_importing_bare_or_an_api_test_helper_is_kept(checker):
    source = '''
    import projects
    from metrics_handler import _matches_query
    from api.test import persona_fakes
    from api import not_an_api_module
    '''
    assert _refused(checker, 'lambda/api/test/test_x.py', source) == []


def test_elsewhere_the_api_path_is_kept_and_both_ways_in_one_file_refused(checker):
    one_way = 'from api import projects\nfrom api.settings_handler import UPLOAD_URL_TTL_SECONDS\n'
    both = 'import projects\n\ndef test_it():\n    from api.projects import generate_personas\n'
    assert (_refused(checker, 'lambda/jobs/x/test/test_x.py', one_way),
            _refused(checker, 'lambda/jobs/x/test/test_x.py', both)) == ([], ['lambda/jobs/x/test/test_x.py:4'])


def test_an_api_test_patching_an_api_module_through_api_is_refused_and_elsewhere_kept(checker):
    source = "from unittest.mock import patch\n\ndef test_it():\n    with patch('api.settings_handler.get_s3_client'):\n        pass\n"
    kept = "patch('settings_handler.get_s3_client', new=None)\npatch(target='api.test.helper')\nprint('api.unknown.x')\n"
    assert (_refused(checker, 'lambda/api/test/test_x.py', source), _refused(checker, 'lambda/api/test/test_y.py', kept),
            _refused(checker, 'lambda/jobs/x/test/test_x.py', source)) == (['lambda/api/test/test_x.py:4'], [], [])


def _tree(tmp_path: Path, files: dict[str, str]) -> Path:
    for name, source in {'lambda/api/projects.py': '', **files}.items():
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text(source, encoding='utf-8')
    return tmp_path


def test_main_checks_the_test_folders_files_it_is_given_and_says_1_on_a_refusal(checker, tmp_path, capsys):
    bad = 'from api import projects\n'
    both = 'import projects\nfrom api import projects\n'
    root = _tree(tmp_path, {'lambda/api/test/test_a.py': bad, 'lambda/api/test/fakes.py': bad,
                            'lambda/api/handler_like.py': both, 'lambda/api/test/test_b.py': 'import projects\n'})
    clean = checker.main(root, ['lambda/api/test/test_b.py', 'lambda/api/handler_like.py'])
    refused = checker.main(root, ['lambda/api/test/test_a.py', 'lambda/api/test/fakes.py', 'lambda/api/test/test_b.py'])
    why = 'imports projects through api.: import it bare, as the API tests do'
    assert (clean, refused, capsys.readouterr().out.splitlines()) == (
        0, 1, [f'lambda/api/test/test_a.py:1 {why}', f'lambda/api/test/fakes.py:1 {why}'])


def test_a_bare_name_the_test_s_own_lambda_holds_is_its_own_module_not_the_api_s(checker, tmp_path):
    both = 'import projects\nfrom api import projects\n'
    root = _tree(tmp_path, {'lambda/jobs/own/projects.py': '', 'lambda/jobs/own/test/test_own.py': both,
                            'lambda/jobs/other/test/test_other.py': both})
    assert (checker.main(root, ['lambda/jobs/own/test/test_own.py']),
            checker.main(root, ['lambda/jobs/other/test/test_other.py'])) == (0, 1)


def test_main_reads_git_s_list_when_given_none(checker, tmp_path):
    root = _tree(tmp_path, {'lambda/api/test/test_a.py': 'from api import projects\n'})
    with patch.object(checker, 'tracked_python', return_value=['lambda/api/test/test_a.py']) as listed:
        assert (checker.main(root), listed.call_args.args) == (1, (root,))


def test_the_api_modules_are_the_files_of_lambda_api(checker, tmp_path):
    (tmp_path / 'lambda' / 'api' / 'test').mkdir(parents=True)
    for name in ('projects.py', '__init__.py', 'notes.txt', 'test/test_projects.py'):
        (tmp_path / 'lambda' / 'api' / name).write_text('', encoding='utf-8')
    assert checker.api_modules(tmp_path) == {'projects'}
