"""The code knowledge base in the four engineering images: pinned and hashed wheels, the package without its tests,
the check in every validate hook, the harness's own Python 3.15, and the native binding imported by one module only."""
import ast
import re
import sys
from pathlib import Path

import pytest

from engineering.codekb.languages import LANGUAGES, PACKAGES
from engineering.runtime import unit_runner
from engineering.runtime.egress import REGISTRY_HOSTS
from engineering.runtime.test.test_engineering_images import (
    DATALAKE,
    IMAGES,
    _imports,
    assert_parses_on_the_images_python,
)

#: How the validate hooks run the KB's check: on the harness's own Python, which the binding was installed for.
KB_CHECK = f'{unit_runner.PYTHON} -I /opt/voc/kb.py check'

CODEKB = DATALAKE / 'lambda' / 'engineering' / 'codekb'
KB_DIR = IMAGES / 'common' / 'kb'
REQUIREMENTS = KB_DIR / 'requirements.txt'
#: What the images run of the KB: the package's own modules and the indexer's, the package detector and (8.00.00) the
#: packages' dependency graph, kb.py.
KNOWLEDGE = DATALAKE / 'lambda' / 'engineering' / 'knowledge'
KB_SHIPPED = sorted([*CODEKB.glob('*.py'), *(CODEKB / 'index').glob('*.py'), KNOWLEDGE / 'workspaces.py',
                     KNOWLEDGE / 'package_graph.py', KB_DIR / 'kb.py'])
#: The one module that imports the native binding (kb.py and everything else reach it only through it).
BINDING_MODULE = CODEKB / 'index' / 'grammars.py'
PIN = re.compile(r'^([a-z0-9-]+)==(\S+) \\$')
HASH = re.compile(r'^    --hash=sha256:[0-9a-f]{64}(?: \\)?$')


def _pins() -> dict[str, tuple[str, int]]:
    """requirements.txt's pins: name -> (version, number of hashes)."""
    pins: dict[str, tuple[str, int]] = {}
    current = None
    for line in REQUIREMENTS.read_text().splitlines():
        if not line or line.startswith('#'):
            continue
        pin = PIN.match(line)
        if pin:
            current = pin.group(1)
            pins[current] = (pin.group(2), 0)
            continue
        assert HASH.match(line), line
        assert current is not None
        pins[current] = (pins[current][0], pins[current][1] + 1)
    return pins


def _id(path: Path) -> str:
    return str(path.relative_to(DATALAKE))


@pytest.mark.parametrize('language', sorted(REGISTRY_HOSTS))
def test_each_image_installs_the_kb_wheels_with_their_hashes(language):
    dockerfile = (IMAGES / language / 'Dockerfile').read_text()
    assert ('COPY templates/orchestration/images/common/kb/requirements.txt '
            'templates/orchestration/images/common/kb/install-kb.sh /tmp/kb/') in dockerfile
    assert 'RUN sh /tmp/kb/install-kb.sh /tmp/kb/requirements.txt && rm -rf /tmp/kb' in dockerfile
    install = (KB_DIR / 'install-kb.sh').read_text()
    for flag in ('--require-hashes', '--only-binary=:all:', '--no-deps', '--target "$site"'):
        assert flag in install
    assert f'{unit_runner.PYTHON} -I -m pip install' in install   # the harness's own Python, the one kb.py runs on


@pytest.mark.parametrize('language', sorted(REGISTRY_HOSTS))
def test_each_image_ships_the_kb_package_without_its_tests_and_eval(language):
    dockerfile = (IMAGES / language / 'Dockerfile').read_text()
    for line in ('COPY lambda/engineering/codekb/*.py /opt/voc/engineering/codekb/',
                 'COPY lambda/engineering/codekb/index/*.py /opt/voc/engineering/codekb/index/',
                 'COPY lambda/engineering/codekb/queries/ /opt/voc/engineering/codekb/queries/',
                 ('COPY lambda/engineering/knowledge/__init__.py lambda/engineering/knowledge/workspaces.py '
                  'lambda/engineering/knowledge/globs.py lambda/engineering/knowledge/package_graph.py '
                  'lambda/engineering/knowledge/shards.py '
                  '/opt/voc/engineering/knowledge/'),
                 'COPY templates/orchestration/images/common/kb/kb.py /opt/voc/kb.py'):
        assert line in dockerfile
    assert 'codekb/test' not in dockerfile
    assert 'codekb/eval' not in dockerfile
    assert 'COPY lambda/engineering/codekb/ ' \
        not in dockerfile


@pytest.mark.parametrize('language', sorted(REGISTRY_HOSTS))
def test_each_validate_hook_checks_the_kb_with_the_harness_python(language):
    hook = (IMAGES / language / 'validate.sh').read_text()
    lines = hook.splitlines()
    assert KB_CHECK in lines
    assert lines.index(KB_CHECK) < next(
        i for i, line in enumerate(lines) if line.startswith('exec '))


def test_every_kb_pin_is_exact_and_hashed_for_every_target():
    pins = _pins()
    assert all(re.fullmatch(r'\d+(?:\.\d+){2}', version) for version, _count in pins.values())
    assert pins['tree-sitter'][1] == 3          # cp315 x manylinux aarch64 (the images), x86_64 (CI), macOS arm64
    assert {name: count for name, (_v, count) in pins.items() if name != 'tree-sitter'} == \
        dict.fromkeys(PACKAGES, 3)          # abi3: once per platform


def test_the_grammar_pins_are_exactly_the_languages_wheels():
    assert set(_pins()) == {'tree-sitter', *PACKAGES}
    assert {language.package for language in LANGUAGES} == set(PACKAGES)


def test_the_dev_requirements_pin_the_kb_wheels_the_images_install():
    dev = (DATALAKE / 'requirements-dev.txt').read_text()
    for name, (version, _count) in _pins().items():
        assert re.search(rf'^{re.escape(name)}=={re.escape(version)}\b', dev, re.MULTILINE), name


@pytest.mark.parametrize('path', KB_SHIPPED, ids=_id)
def test_what_the_images_run_of_the_kb_parses_on_the_images_python(path):
    assert_parses_on_the_images_python(path)


def _binding_imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text())
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found |= {alias.name for alias in node.names if alias.name.startswith('tree_sitter')}
        elif isinstance(node, ast.ImportFrom) and (node.module or '').startswith('tree_sitter'):
            found.add(node.module or '')
    return found


def test_only_the_grammars_module_imports_the_native_binding():
    every = [*sorted(CODEKB.rglob('*.py')), KB_DIR / 'kb.py']
    importing = [_id(path) for path in every if _binding_imports(path) and 'test' not in path.parts]
    assert importing == [_id(BINDING_MODULE)]


@pytest.mark.parametrize('path', KB_SHIPPED, ids=_id)
def test_what_the_images_run_of_the_kb_imports_only_the_standard_library_and_the_shipped_modules(path):
    allowed_roots = {*sys.stdlib_module_names, 'engineering'}
    foreign = {name for name in _imports(path) if name.split('.')[0] not in allowed_roots}
    assert foreign == ({'tree_sitter'} if path == BINDING_MODULE else set())
    shipped = {'engineering.codekb', 'engineering.codekb.index', 'engineering.knowledge',
               'engineering.quality_gate'}
    inner = {name for name in _imports(path) if name.startswith('engineering.')}
    assert all(any(name == root or name.startswith(root + '.') for root in shipped) for name in inner), inner


def test_the_query_files_ship_with_their_notice():
    notice = (CODEKB / 'queries' / 'NOTICE').read_text()
    for language in LANGUAGES:
        folder = CODEKB / 'queries' / language.query_dir
        assert (folder / 'tags.scm').is_file()
        assert (folder / 'imports.scm').is_file()
        if (folder / 'tags.scm').read_text().startswith('; Adapted from '):
            assert language.package in notice, language.package
