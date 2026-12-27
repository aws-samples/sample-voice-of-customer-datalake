"""(7.615.00, slice D2a; the models note's section 6, voc-lead's 04:55) Each launchable card's Kiro defaults,
``model.kiro: {main, backup}`` in Kiro's names, by the note's table; the judgement seats on Opus 5.5 then Sonnet 5.5,
never Fable: a seat on Kiro runs Fable through "Use Fable for the judgement seats" (engineering/judgement_fable.py, the
listed Fable; settled 2026-12-26), never by its card. Carried into the role's bundle
record beside its digest, never in it: a deployment's default, not the template's behaviour. A card's Kiro main is
never its backup, and a launchable card names both."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from engineering.orchestration import validate
from engineering.orchestration.compile import compile_bundle, load
from engineering.orchestration.schema import ROOT
from shared import engineering_templates

OPUS, SONNET, HAIKU = 'claude-opus-5.5', 'claude-sonnet-5.5', 'claude-haiku-5.5'
#: The note's table (~/reports/voc-engineering-harnesses-note-2026-12-17.md, section 6), the judgement seats' interim.
TABLE = {
    **dict.fromkeys(('coordinator', 'hunter', 'plan-reviewer', 'commit-reviewer', 'pr-reviewer', 'final-go'),
                    (OPUS, SONNET)),
    **dict.fromkeys(('builder', 'fixer', 'pr-author'), (SONNET, OPUS)),
    **dict.fromkeys(('understander', 'mapper', 'gate-runner', 'committer'), (HAIKU, SONNET)),
}
FIXER_CARD = 'model: {id: global.anthropic.claude-sonnet-5-5, kiro: {main: claude-sonnet-5.5, backup: claude-opus-5.5}}'


@pytest.fixture
def copy(tmp_path: Path) -> Path:
    root = tmp_path / 'orchestration'
    shutil.copytree(ROOT, root)
    return root


def _fixer_model(root: Path, model: str) -> None:
    path = root / 'agents' / 'fixer' / 'agent.yaml'
    text = path.read_text(encoding='utf-8')
    assert FIXER_CARD in text
    path.write_text(text.replace(FIXER_CARD, model, 1), encoding='utf-8')


def _kiro(agents: list[dict]) -> dict[str, tuple[str, str]]:
    return {agent['id']: (agent['kiro']['main'], agent['kiro']['backup']) for agent in agents if agent.get('kiro')}


def test_each_launchable_role_has_the_tables_kiro_main_and_backup():
    assert _kiro(compile_bundle(load())['agents']) == TABLE


@pytest.mark.parametrize('bundle', ['bundle', 'served'])
def test_the_shipped_bundles_hold_the_cards_kiro_defaults(bundle: str):
    path = ROOT / 'bundle.json' if bundle == 'bundle' else engineering_templates.bundle_file()
    assert _kiro(json.loads(path.read_text(encoding='utf-8'))['agents']) == TABLE


def test_the_kiro_defaults_stay_out_of_the_roles_digest(copy: Path):
    """A deployment's default, not the template's behaviour: changing it moves no digest."""
    before = {agent['id']: agent['digest'] for agent in compile_bundle(load(copy))['agents']}
    _fixer_model(copy, 'model: {id: global.anthropic.claude-sonnet-5-5, kiro: {main: claude-opus-5.5, backup: claude-sonnet-5.5}}')
    after = {agent['id']: agent['digest'] for agent in compile_bundle(load(copy))['agents']}
    assert after == before


def test_a_card_whose_kiro_main_is_its_backup_fails_validation_saying_so(copy: Path):
    _fixer_model(copy, 'model: {id: global.anthropic.claude-sonnet-5-5, kiro: {main: claude-opus-5.5, backup: claude-opus-5.5}}')
    found = validate.problems(copy, drift=False)
    assert [line for line in found if 'agents/fixer/agent.yaml' in line and 'its Kiro backup is its main' in line], found


def test_a_launchable_card_naming_no_kiro_defaults_fails_validation_saying_so(copy: Path):
    _fixer_model(copy, 'model: {id: global.anthropic.claude-sonnet-5-5}')
    found = validate.problems(copy, drift=False)
    assert [line for line in found if 'agents/fixer/agent.yaml' in line and 'names no Kiro main and backup' in line], found
