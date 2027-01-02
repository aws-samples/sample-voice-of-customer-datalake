"""Each pack's test step (after its setup steps), run for real on its passing and failing fixture.

Skipped where the toolchain is absent. The fixtures are copied to a temporary directory first: a build writes
target/ and caches.
"""
from __future__ import annotations

import importlib.util
import os
import re
import shutil
import sys
from pathlib import Path

import pytest

from engineering.quality_gate.checks import run_plan
from engineering.quality_gate.packs import GatePlan, RepoView, detect, load_packs, plan
from engineering.quality_gate.runner import LocalRunner
from engineering.quality_gate.test.gate_fakes import FIXTURES, PACKS_DIR

PACKS = load_packs(PACKS_DIR)


def _run(tmp_path: Path, fixture: str, step_id: str, *, setup: bool = True, step: bool = True
         ) -> list[tuple[str, str]]:
    """The step's setup steps and then the step (either alone with ``step`` or ``setup`` False), in
    ``tmp_path``/repo, copied from the fixture once."""
    work = tmp_path / 'repo'
    if not work.exists():
        shutil.copytree(FIXTURES / fixture, work)
    repo = RepoView.from_dir(work)
    # The test interpreter (with pytest) plays the sandbox's python3 here.
    full = plan(detect(PACKS, repo), repo, python=sys.executable)
    chosen = next(c for c in full.checks if c.step_id == step_id)
    setups = tuple(c for c in full.checks if c.kind == 'setup' and c.language == chosen.language)
    checks = (*(setups if setup else ()), *((chosen,) if step else ()))
    run = run_plan(GatePlan(checks=checks, packs=full.packs), LocalRunner(work))
    return [(r.status, r.reason) for r in run.results]


@pytest.mark.skipif(importlib.util.find_spec('_pytest') is None, reason='pytest is not installed')
@pytest.mark.parametrize(('variant', 'expected'), [('passing', 'pass'), ('failing', 'fail')])
def test_python_pytest(tmp_path, variant, expected):
    assert _run(tmp_path, f'python/{variant}', 'py.test')[-1][0] == expected


@pytest.mark.slow
@pytest.mark.skipif(shutil.which('cargo') is None, reason='cargo is not installed')
@pytest.mark.parametrize(('variant', 'expected'), [('passing', 'pass'), ('failing', 'fail')])
def test_rust_cargo_test(tmp_path, variant, expected):
    fetch, test = _run(tmp_path, f'rust/{variant}', 'rust.test')
    assert fetch == ('pass', 'ok')
    assert test[0] == expected


@pytest.mark.skipif(shutil.which('node') is None or shutil.which('npm') is None, reason='node is not installed')
def test_typescript_npm_test_beside_rust(tmp_path):
    assert _run(tmp_path, 'rust/passing', 'ts.test') == [('pass', 'ok')]


def _maven_repository() -> Path:
    """The local Maven repository the steps use: ``-Dmaven.repo.local`` in ``MAVEN_OPTS`` (the image sets it), else
    Maven's default."""
    given = re.search(r'-Dmaven\.repo\.local=(\S+)', os.environ.get('MAVEN_OPTS', ''))
    return Path(given[1]) if given else Path.home() / '.m2' / 'repository'


def _surefire_provider(work: Path) -> Path:
    """The JUnit Platform provider jar the fixture's Surefire resolves only when its tests run."""
    version = re.search(r'<artifactId>maven-surefire-plugin</artifactId>\s*<version>([^<]+)</version>',
                        (work / 'pom.xml').read_text())
    assert version, 'the fixture pins its maven-surefire-plugin version'
    folder = _maven_repository() / 'org' / 'apache' / 'maven' / 'surefire' / 'surefire-junit-platform' / version[1]
    return folder / f'surefire-junit-platform-{version[1]}.jar'


@pytest.mark.slow
@pytest.mark.skipif(shutil.which('mvn') is None, reason='maven is not installed')
@pytest.mark.parametrize(('variant', 'expected'), [('passing', 'pass'), ('failing', 'fail')])
def test_java_mvn_verify(tmp_path, variant, expected):
    assert _run(tmp_path, f'java/{variant}', 'java.maven', step=False) == [('pass', 'ok')]
    provider = _surefire_provider(tmp_path / 'repo')
    if not provider.is_file():
        # (`dependency:go-offline` never fetches the provider Surefire picks when the tests run, so on an empty Maven
        # repository, a CI runner's, the offline verify fails before any test: the pack's gap,
        # briefs/RECONCILIATION.md, which a pinned `dependency:resolve-plugins` does not close either)
        pytest.skip(f'the local Maven repository has no {provider.name}, which the java pack\'s dependency step '
                    'does not fetch, so its offline `mvn verify` cannot run the tests')
    [verify] = _run(tmp_path, f'java/{variant}', 'java.maven', setup=False)
    assert verify[0] == expected
    assert verify[1].startswith('exit ') or verify == ('pass', 'ok')
