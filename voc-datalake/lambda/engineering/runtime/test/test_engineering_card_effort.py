"""(7.607.00, the engineering model plan's part A) A card's own effort, ``model: {id, effort}``: carried by the role's
``voc-skill/1`` record, passed to the harness as ``--effort``, and sent as Converse's ``output_config.effort`` (Kiro's
``effortLevel``: test_engineering_kiro_harness.py) in place of ``effort.py``'s per-model level, for a model that table
knows (each takes every level). A card naming none, and a stored version, run at the table's level as before."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from engineering.runtime.harness import main as harness_main
from engineering.runtime.harness.converse_loop import model_request_fields
from engineering.runtime.harness.skills import HARNESS_ENTRY, Skill, SkillError, harness_argv

OPUS = 'global.anthropic.claude-opus-5-5'


def _skill(**extra: object) -> Skill:
    fields = {'name': 'coordinator', 'version': 10, 'instructions': 'Coordinate.', 'examples': (),
              'tool_policy': ('finish',), 'model': OPUS, 'harness': 'converse', **extra}
    return Skill(**fields)  # type: ignore[arg-type]


def test_a_skill_with_an_effort_keeps_it_through_its_record():
    record = _skill(effort='high').to_record()
    assert (record['effort'], Skill.from_record(record).effort) == ('high', 'high')


def test_a_skill_without_an_effort_writes_no_effort_into_its_record():
    record = _skill().to_record()
    assert ('effort' in record, Skill.from_record(record).effort) == (False, None)


@pytest.mark.parametrize('level', ['extreme', 'High', ''])
def test_an_effort_outside_claudes_levels_is_refused(level):
    with pytest.raises(SkillError, match='effort is one of'):
        _skill(effort=level)


def test_a_record_naming_a_bad_effort_is_refused():
    record = {**_skill().to_record(), 'effort': 3}
    with pytest.raises(SkillError):
        Skill.from_record(record)


def test_the_launch_argv_carries_the_skills_effort_and_none_without_one():
    assert (harness_argv(_skill(effort='high')), harness_argv(_skill())) == (
        (*HARNESS_ENTRY, '--adapter', 'converse', '--model', OPUS, '--effort', 'high'),
        (*HARNESS_ENTRY, '--adapter', 'converse', '--model', OPUS))


def test_a_cards_effort_replaces_the_models_own_level_on_converse():
    fields = model_request_fields(OPUS, effort='high')['additionalModelRequestFields']
    assert (fields['output_config'], model_request_fields(OPUS)['additionalModelRequestFields']['output_config']) == (
        {'effort': 'high'}, {'effort': 'medium'})


def test_a_cards_effort_is_never_sent_to_a_model_the_table_does_not_know():
    # (a Registry choice may swap in such a model: Opus 5 runs at its own default, and Haiku 4.5 refuses the field)
    assert ('output_config' in model_request_fields('global.anthropic.claude-opus-5', effort='high')[
        'additionalModelRequestFields'], model_request_fields('global.anthropic.claude-haiku-4-5-20251001-v1:0',
                                                              effort='high')) == (False, {})


def test_a_converse_session_asks_bedrock_for_the_cards_effort(tmp_path):
    from engineering.runtime.harness.converse_loop import ConverseAdapter
    from engineering.runtime.test.harness_fakes import FakeBedrock, use, world
    w = world(tmp_path)
    bedrock = FakeBedrock([[use('finish', summary='done')]])
    assert ConverseAdapter(bedrock, OPUS, effort='high').run(w.session) == 'done'
    assert [request['additionalModelRequestFields']['output_config'] for request in bedrock.requests] == [
        {'effort': 'high'}]


def test_the_harness_runs_converse_at_the_effort_its_argv_names(monkeypatch):
    made: list[tuple[str, str | None]] = []

    class Adapter:
        def __init__(self, _client: object, model_id: str, *, effort: str | None = None, **_: object) -> None:
            made.append((model_id, effort))

    monkeypatch.setattr(harness_main, 'ConverseAdapter', Adapter)
    args = harness_main._parser().parse_args(['run', '--adapter', 'converse', '--model', OPUS, '--effort', 'high'])
    harness_main.adapter_for(args, {}, object)
    plain = harness_main._parser().parse_args(['run', '--adapter', 'converse', '--model', OPUS])
    harness_main.adapter_for(plain, {}, object)
    assert made == [(OPUS, 'high'), (OPUS, None)]


def test_the_harness_runs_kiro_at_the_effort_its_argv_names(monkeypatch):
    made: list[str] = []

    class Acp:
        def __init__(self, **kwargs: object) -> None:
            made.append(str(kwargs['effort']))

    monkeypatch.setattr(harness_main, 'KiroAcp', Acp)
    monkeypatch.setattr(harness_main, 'ssm_key', lambda *_args: 'key')
    env = {'HOME': '/home/agent', 'AWS_REGION': 'us-east-1'}
    kiro = ['run', '--adapter', 'kiro', '--model', OPUS, '--kiro-version', '3.12.0', '--kiro-key-parameter',
            '/voc/engineering-kiro/api-key']
    harness_main.adapter_for(harness_main._parser().parse_args([*kiro, '--effort', 'high']), env, object)
    harness_main.adapter_for(harness_main._parser().parse_args(kiro), env, object)
    assert made == ['high', '']


def test_the_harness_refuses_an_effort_outside_claudes_levels(capsys):
    with pytest.raises(SystemExit):
        harness_main._parser().parse_args(['run', '--adapter', 'converse', '--model', OPUS, '--effort', 'extreme'])
    assert "argument --effort: invalid choice: 'extreme'" in capsys.readouterr().err


def test_the_harnesss_levels_are_the_platforms():
    from engineering.runtime.harness.effort import EFFORT_LEVELS
    from shared.model_config import _EVERY_EFFORT
    assert EFFORT_LEVELS == _EVERY_EFFORT
    schema = json.loads((Path(__file__).resolve().parents[4] / 'templates' / 'orchestration' / 'schemas'
                         / 'agent-card.schema.json').read_text())
    assert tuple(schema['properties']['model']['properties']['effort']['enum']) == EFFORT_LEVELS
