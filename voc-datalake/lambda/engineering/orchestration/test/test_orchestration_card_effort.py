"""(7.607.00, the engineering model plan's part A) Each role's model and effort as the owner's plan sets them, and a
card's optional ``model.effort``: one of Claude's levels, carried into the role's ``voc-skill/1`` record (the harness's
``--effort``); a card naming none runs at the model's own level (``effort.CLAUDE_EFFORT``)."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from engineering.orchestration import validate
from engineering.orchestration.compile import compile_bundle, load
from engineering.orchestration.schema import ROOT
from engineering.runtime.harness.effort import claude_effort
from shared import engineering_templates

HAIKU, SONNET, OPUS = ('global.anthropic.claude-haiku-5-5', 'global.anthropic.claude-sonnet-5-5',
                       'global.anthropic.claude-opus-5-5')
#: The plan's table (~/reports/voc-engineering-models-plan-2026-12-14.md, part A): each launchable role's model and
#: the effort it runs at, the card's own or its model's level.
PLAN = {
    'understander': (HAIKU, 'medium'), 'mapper': (HAIKU, 'medium'),
    'coordinator': (OPUS, 'high'), 'hunter': (OPUS, 'high'),
    'builder': (SONNET, 'high'), 'fixer': (SONNET, 'high'),
    'commit-reviewer': (OPUS, 'high'), 'pr-reviewer': (OPUS, 'high'),
    'gate-runner': (HAIKU, 'medium'), 'final-go': (OPUS, 'high'),
    'committer': (HAIKU, 'medium'), 'pr-author': (SONNET, 'high'),
}
# (7.615.00: the card's Kiro defaults beside its model, test_orchestration_card_kiro.py)
BUILDER_CARD = ('model: {id: global.anthropic.claude-sonnet-5-5, kiro: {main: claude-sonnet-5.5, '
                'backup: claude-opus-5.5}}')


@pytest.fixture
def copy(tmp_path: Path) -> Path:
    root = tmp_path / 'orchestration'
    shutil.copytree(ROOT, root)
    return root


def _builder_model(root: Path, model: str) -> None:
    path = root / 'agents' / 'builder' / 'agent.yaml'
    text = path.read_text(encoding='utf-8')
    assert BUILDER_CARD in text
    path.write_text(text.replace(BUILDER_CARD, model, 1), encoding='utf-8')


def test_each_role_runs_the_plans_model_at_the_plans_effort():
    agents = {agent['id']: agent['skill'] for agent in compile_bundle(load())['agents'] if agent.get('skill')}
    assert {role: (record['model'], claude_effort(record['model'], record.get('effort')))
            for role, record in agents.items() if role in PLAN} == PLAN


def test_a_card_naming_an_effort_carries_it_into_its_record(copy: Path):
    _builder_model(copy, 'model: {id: global.anthropic.claude-sonnet-5-5, effort: max}')
    builder = next(agent for agent in compile_bundle(load(copy))['agents'] if agent['id'] == 'builder')
    assert (builder['skill']['effort'], builder['model']) == ('max', SONNET)


def test_a_card_naming_an_effort_outside_claudes_levels_fails_validation_saying_so(copy: Path):
    _builder_model(copy, 'model: {id: global.anthropic.claude-sonnet-5-5, effort: extreme}')
    found = validate.problems(copy, drift=False)
    assert [line for line in found if 'agents/builder/agent.yaml' in line and "'extreme' is not one of" in line], found


def _efforts(bundle: Path) -> dict[str, str]:
    """The efforts the skills of the bundle at ``bundle`` name, by role (a skill naming none left out)."""
    agents = json.loads(bundle.read_text(encoding='utf-8'))['agents']
    return {agent['id']: agent['skill']['effort'] for agent in agents if (agent.get('skill') or {}).get('effort')}


def test_the_shipped_bundle_holds_the_cards_efforts():
    assert _efforts(ROOT / 'bundle.json') == {
        'coordinator': 'high', 'hunter': 'high', 'commit-reviewer': 'high', 'pr-reviewer': 'high',
        'final-go': 'high', 'plan-reviewer': 'high'}


def test_the_bundle_the_lambdas_serve_holds_the_cards_efforts():
    served = engineering_templates.bundle_file()   # (the Lambdas' reader: here the repository's, in a Lambda its copy)
    assert _efforts(served) == {
        'coordinator': 'high', 'hunter': 'high', 'commit-reviewer': 'high', 'pr-reviewer': 'high',
        'final-go': 'high', 'plan-reviewer': 'high'}
