"""A root file a package's mapper read is that package's evidence (the Mac's b- check of 7.223.00, run 01M8V6RF: the
tests mapper's *pytest configuration* cited only `pyproject.toml:1-3`, *running tests* `requirements-dev.txt:1` and
`pyproject.toml:3`; no mapper covers the root, so the package-prefix rule dropped both, and *import of code under
test* lost its `pyproject.toml:2`).

A root file is a top-level path (no ``/``): a package's tooling lives there (its build, its test runner, its
dependencies), so the one exception to 7.223.00's rule is named: such a file, cited by a package's mapper, is that
package's evidence. It never decides where a note goes: a note citing another mapped package's code beside a root file
still moves there, with both citations; a note about a folder with no mapper (``docs/a.md``) is still dropped.
"""
from __future__ import annotations

from engineering.knowledge.notes import Note
from engineering.runtime.test.test_engineering_understand_end import CONN, World, _draft, _key, _meta, _notes, _task
from engineering.runtime.test.test_engineering_understand_end import world as world  # (the moto world, a fixture)
from engineering.runtime.test.test_engineering_understand_routing import _fan_out

CALC, TESTS = 'calculator', 'tests'
PYTEST_CONFIG = Note('ci', TESTS, 'pytest reads its settings from pyproject.toml.', ('pyproject.toml:1',),
                     'pytest configuration')
RUNNING_TESTS = Note('how-we-work', TESTS, 'Install the dev requirements, then run pytest.',
                     ('requirements-dev.txt:1', 'pyproject.toml:3'), 'running tests')
IMPORT = Note('test-strategy', TESTS, 'Tests import the package under test by name.',
              ('tests/test_ops.py:3', 'pyproject.toml:2'), 'import of code under test')


def _cited(world: World, package: str) -> dict[str, tuple[str, ...]]:
    """Each claim of ``package``'s newest draft, with the citations it kept."""
    versions = world.store().versions('default', CONN, package)
    if not versions:
        return {}
    pack = world.store().load('default', CONN, package, versions[-1].version).pack
    return {note.claim: note.citations for notes in pack.documents.values() for note in notes}


def _tests_mapper_wrote(world: World, *notes: Note, packages: tuple[str, ...] = (CALC, TESTS)) -> None:
    """The b- check's run: calculator and tests fanned out, a mapper each; the tests mapper wrote ``notes``."""
    _meta(world)
    _fan_out(world, packages)
    keys = {package: _key(package, f'mapper-{n}') for n, package in enumerate(packages, start=1)}
    for n, package in enumerate(packages, start=1):
        _task(world, f't-{n}', package, (keys[package],), agent=f'mapper-{n}')
    _notes(world, keys[CALC], Note('architecture', CALC, 'Operations live in ops.py.', ('calculator/ops.py:4',),
                                   'module layout'))
    _notes(world, keys[TESTS], *notes)
    if '.' in keys:
        _notes(world, keys['.'], Note('ci', '.', 'CI runs on each push.', ('.github/workflows/ci.yml:3',), 'ci'))
    _draft(world)


def test_the_b_checks_root_file_notes_reach_the_tests_draft(world: World) -> None:
    _tests_mapper_wrote(world, PYTEST_CONFIG, RUNNING_TESTS)
    cited = _cited(world, TESTS)
    assert cited[PYTEST_CONFIG.claim] == ('pyproject.toml:1',)
    assert cited[RUNNING_TESTS.claim] == ('pyproject.toml:3', 'requirements-dev.txt:1')


def test_a_root_file_cited_beside_the_packages_own_code_is_kept(world: World) -> None:
    _tests_mapper_wrote(world, IMPORT)
    assert _cited(world, TESTS)[IMPORT.claim] == ('pyproject.toml:2', 'tests/test_ops.py:3')


def test_a_root_file_never_decides_where_a_note_goes(world: World) -> None:
    # (a note about calculator's code, with the root file it also read, goes to calculator with both citations)
    about_calc = Note('convention', TESTS, 'Operations are imported from calculator.ops.',
                      ('calculator/ops.py:4', 'pyproject.toml:2'), 'imports')
    _tests_mapper_wrote(world, about_calc)
    assert _cited(world, CALC)[about_calc.claim] == ('calculator/ops.py:4', 'pyproject.toml:2')
    assert about_calc.claim not in _cited(world, TESTS)


def test_a_root_file_note_stays_with_its_mappers_package_when_the_root_is_mapped(world: World) -> None:
    _tests_mapper_wrote(world, PYTEST_CONFIG, packages=('.', CALC, TESTS))
    assert PYTEST_CONFIG.claim in _cited(world, TESTS)
    assert PYTEST_CONFIG.claim not in _cited(world, '.')


def test_a_file_in_a_folder_no_mapper_covers_is_still_not_the_packages(world: World) -> None:
    # (only a top-level file is the exception: docs/ may be a package of its own with no mapper, 7.223.00's round 2)
    about_docs = Note('convention', TESTS, 'The docs are written in Markdown.', ('docs/a.md:1',), 'docs')
    _tests_mapper_wrote(world, about_docs, PYTEST_CONFIG)
    assert about_docs.claim not in _cited(world, TESTS) | _cited(world, CALC)
