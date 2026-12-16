"""The shipped engineering bundles are their sources compiled (voc-eval's 19:04 gap of 12-14 on train 61's part C): a
rule changed only in ``agents/<role>/SKILL.md`` or ``_shared/PLATFORM_RULES.md`` must never ship unseen.

The build's own compiler (``orchestration/compile.py``) compiles the repository's templates in memory, and each shipped
copy is held to it, byte for byte, in the test function itself:

- the templates' bundle, ``templates/orchestration/bundle.json`` (the web app imports its flows; every image's
  Dockerfile copies it to ``/opt/voc/orchestration/bundle.json``, the harness's first place);
- the Lambdas' copy, ``lambda/shared/orchestration_bundle.json`` (every Lambda that stages ``lambda/`` ships it);
- each launchable role's compiled Kiro agent, ``kiro-agents/<role>.json``, and no other file there.

The gate's ``orchestration: validate`` step checks the same drift as a command; these are the registered tests of it,
and they read the two sources themselves, so a source edited alone is red here, at its own assertion.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

import pytest

from engineering.orchestration.compile import (
    BUNDLE_FILE,
    KIRO_DIR,
    LAMBDA_COPY,
    compile_bundle,
    kiro_files,
    load,
    render,
)
from engineering.orchestration.schema import ROOT

#: The two sources the gap names, as the repository holds them.
PLATFORM_RULES = ROOT / '_shared' / 'PLATFORM_RULES.md'
SKILLS = sorted(ROOT.glob('agents/*/SKILL.md'))


def _shipped(root: Path, lambda_copy: Path) -> dict[str, str]:
    """Every shipped copy under ``root`` (its bundle, the Lambdas' copy at ``lambda_copy``, each Kiro agent), by name."""
    found = {BUNDLE_FILE: (root / BUNDLE_FILE).read_text(encoding='utf-8'),
             'lambda/shared/orchestration_bundle.json': lambda_copy.read_text(encoding='utf-8')}
    found |= {f'{KIRO_DIR}/{path.name}': path.read_text(encoding='utf-8')
              for path in sorted((root / KIRO_DIR).glob('*.json'))}
    return found


def _compiled(root: Path) -> dict[str, str]:
    """What the build's compiler makes of the sources under ``root``, by the same names, in memory."""
    sources = load(root)
    bundle = render(compile_bundle(sources))
    return {BUNDLE_FILE: bundle, 'lambda/shared/orchestration_bundle.json': bundle,
            **{f'{KIRO_DIR}/{name}': text for name, text in kiro_files(sources).items()}}


def _drift(compiled: dict[str, str], shipped: dict[str, str]) -> list[str]:
    """The shipped copies that are not the compile's output, missing or stray, by name."""
    return sorted(name for name in compiled.keys() | shipped.keys() if compiled.get(name) != shipped.get(name))


def test_every_shipped_bundle_is_its_sources_compiled_byte_for_byte() -> None:
    compiled = _compiled(ROOT)
    shipped = _shipped(ROOT, LAMBDA_COPY)
    assert sorted(shipped) == sorted(compiled)   # (no Kiro agent missing, none stray)
    assert _drift(compiled, shipped) == []
    assert len([name for name in compiled if name.startswith(f'{KIRO_DIR}/')]) >= 1


def test_the_platform_rules_and_each_skill_reach_every_shipped_copy_as_written() -> None:
    rules = PLATFORM_RULES.read_text(encoding='utf-8')
    assert SKILLS, 'no agents/<role>/SKILL.md found'
    for name in (BUNDLE_FILE, 'lambda/shared/orchestration_bundle.json'):
        bundle: dict[str, Any] = json.loads(_shipped(ROOT, LAMBDA_COPY)[name])
        # The harness's rules, before every skill's instructions (runtime/harness/skills.py bundled_platform_rules).
        assert bundle['platform_rules']['text'] == rules, name
        # Each SKILL.md's own text, as the source view ships it (compile.py template_sources).
        texts = {entry['path']: entry['text'] for entry in bundle['sources'] if entry['kind'] == 'skill'}
        assert texts == {str(path.relative_to(ROOT)): path.read_text(encoding='utf-8') for path in SKILLS}, name
    # Each role's Kiro agent runs with the platform rules first in its prompt.
    for path in sorted((ROOT / KIRO_DIR).glob('*.json')):
        prompt = json.loads(path.read_text(encoding='utf-8'))['prompt']
        assert prompt.startswith(rules.strip()), path.name


@pytest.mark.parametrize('source', ['_shared/PLATFORM_RULES.md', 'agents/fixer/SKILL.md'])
def test_a_source_changed_without_its_bundles_is_drift_of_every_copy_it_reaches(tmp_path: Path, source: str) -> None:
    """On a copy of the templates and the Lambdas' copy: a rule added to the source alone leaves every shipped copy
    it reaches stale (the platform rules reach every Kiro agent; a role's skill its own)."""
    root = tmp_path / 'orchestration'
    shutil.copytree(ROOT, root)
    lambda_copy = tmp_path / 'orchestration_bundle.json'
    shutil.copyfile(LAMBDA_COPY, lambda_copy)
    assert _drift(_compiled(root), _shipped(root, lambda_copy)) == []
    path = root / source
    path.write_text(path.read_text(encoding='utf-8') + '\n- A rule added to the source alone.\n', encoding='utf-8')
    drift = _drift(_compiled(root), _shipped(root, lambda_copy))
    assert {BUNDLE_FILE, 'lambda/shared/orchestration_bundle.json'} <= set(drift)
    kiro = {name for name in drift if name.startswith(f'{KIRO_DIR}/')}
    if source.startswith('_shared/'):
        assert kiro == {f'{KIRO_DIR}/{p.name}' for p in (root / KIRO_DIR).glob('*.json')}
    else:
        assert kiro == {f'{KIRO_DIR}/fixer.json'}
