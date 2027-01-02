"""An engineering run's start under the model check (engineering/runtime/model_check_start.py, wired in
runtime/handler.py ``_start_models``): the start judges each native role's model once; a failing one falls to the
newest of its own family that passes and is granted and priced, recorded for the run; nothing of its family passing
refuses the start before anything is written; Kiro's roles are not judged; with no check, as before. The supervisor's
launches read no check: a run keeps the model its start chose."""
from __future__ import annotations

import json
from unittest.mock import patch

import pytest

from engineering.runtime import handler, model_check_start
from engineering.runtime.interface import RuntimeRefused
from engineering.runtime.runs import RunStore
from engineering.runtime.test.conftest import COMMIT
from engineering.runtime.test.test_engineering_run_models import RUN_ID, _start, _table
from shared.model_config import RANKED

OPUS55, OPUS5, OPUS48 = ('global.anthropic.claude-opus-5-5', 'global.anthropic.claude-opus-5',
                         'global.anthropic.claude-opus-4-8')
SONNET55, SONNET5 = 'global.anthropic.claude-sonnet-5-5', 'global.anthropic.claude-sonnet-5'
HAIKU55 = 'global.anthropic.claude-haiku-5-5'
CARDS = {'fixer': SONNET55, 'hunter': OPUS55}
#: The roles a run's choice covers here: the two native ones and one on Kiro.
EVERY_ROLE = frozenset({'fixer', 'hunter', 'mapper'})
LAUNCH = {'action': 'launch', 'run_id': RUN_ID, 'agent_id': 'fixer-1', 'role': 'fixer', 'task_id': 'task-1',
          'language': 'python', 'connection': 'conn-1', 'commit': COMMIT, 'paths': ['src']}


def _family_failing(line: str) -> dict[str, bool]:
    """The check's verdicts with every model of ``line`` (``RANKED``) failing."""
    return {model: False for model, (family, _rank) in RANKED.items() if family == line}


def _judged(choice: str, roles: dict[str, str], verdicts: dict[str, bool] | None,
            enabled: frozenset[str] = frozenset({OPUS55, OPUS5, SONNET55, SONNET5, HAIKU55}),
            native: frozenset[str] = frozenset(CARDS)) -> model_check_start.Judged:
    return model_check_start.judged(choice, roles, native, CARDS, every_role=EVERY_ROLE, verdicts=verdicts,
                                    ranked=RANKED, enabled=enabled)


# -- the rule ----------------------------------------------------------------------------------------------------


def test_with_no_check_yet_every_model_runs_as_chosen():
    assert _judged('opus', {'fixer': 'haiku'}, None) == model_check_start.Judged('opus', {'fixer': 'haiku'}, ())


def test_a_run_choice_the_check_fails_falls_into_each_native_roles_own_and_a_kiro_role_keeps_it():
    # (the run's choice covers every role: cleared, every role keeps it as its own, the native ones their fallen model;
    # mapper, on Kiro, keeps exactly what the person chose)
    judged = _judged('opus', {}, {OPUS55: False})
    assert (judged.choice, judged.roles) == ('', {'fixer': OPUS5, 'hunter': OPUS5, 'mapper': 'opus'})
    assert set(judged.falls) == {model_check_start.Fall('fixer', OPUS55, OPUS5),
                                 model_check_start.Fall('hunter', OPUS55, OPUS5)}


def test_a_start_with_no_native_role_judges_nothing_its_run_choice_kept():
    # (every role on Kiro: Bedrock's check never moves or refuses what Kiro runs)
    assert _judged('opus', {}, {OPUS55: False, OPUS5: False}, native=frozenset()) == model_check_start.Judged(
        'opus', {}, ())


def test_a_run_choice_of_auto_judges_each_native_roles_card_model():
    # (auto on the native harness runs the card's model: that one is judged)
    judged = _judged('auto', {}, {SONNET55: False})
    assert (judged.choice, judged.roles) == ('', {'fixer': SONNET5, 'hunter': 'auto', 'mapper': 'auto'})


def test_a_roles_own_choice_and_a_cards_model_fall_within_their_families():
    judged = _judged('', {'hunter': 'opus'}, {OPUS55: False, SONNET55: False})
    assert (judged.choice, judged.roles, set(judged.falls)) == ('', {'hunter': OPUS5, 'fixer': SONNET5}, {
        model_check_start.Fall('fixer', SONNET55, SONNET5), model_check_start.Fall('hunter', OPUS55, OPUS5)})


def test_a_fall_stays_in_the_models_the_deployment_grants_and_prices():
    # (Opus 5 passes but is not priced here; Opus 4.8 passes and is: the fall skips the one it cannot launch)
    judged = _judged('opus', {}, {OPUS55: False}, enabled=frozenset({OPUS55, OPUS48, SONNET55}))
    assert judged.roles['hunter'] == OPUS48


def test_nothing_of_its_family_passing_refuses_the_start_in_the_checks_words():
    with pytest.raises(RuntimeRefused) as refused:
        _judged('', {}, {SONNET55: False, SONNET5: False}, native=frozenset({'fixer'}))
    assert str(refused.value) == model_check_start.refusal('fixer', SONNET55)
    assert 'No model is available for this right now' in str(refused.value)


def test_a_role_not_on_the_native_harness_is_not_judged():
    assert _judged('', {}, {SONNET55: False, SONNET5: False}, native=frozenset({'hunter'})).falls == ()


# -- the start and its launches ------------------------------------------------------------------------------------


@pytest.fixture
def priced(monkeypatch: pytest.MonkeyPatch) -> None:
    """Opus 5 priced by the deployment's own row (since 8.00.00, G261, it is priced by default too)."""
    monkeypatch.setenv('ENGINEERING_MODEL_PRICES', json.dumps({OPUS5: {'input': '5', 'output': '25'}}))


@pytest.mark.usefixtures('wired', 'priced')
def test_a_start_records_the_fallen_model_and_its_launch_runs_it_reading_no_check():
    with patch('shared.model_config.check_row_verdicts', return_value={OPUS55: False}):
        _start(model_choice='opus')
    run = RunStore(_table()).get(RUN_ID)
    assert run is not None
    assert (run.model_choice, run.role_models.get('fixer')) == ('', OPUS5)
    # (a launch reads no check and no model settings at all: the run keeps its start's model)
    with patch('shared.model_config.check_row_verdicts', side_effect=AssertionError('a launch read the check')), \
            patch('shared.model_config._read_row', side_effect=AssertionError('a launch read the model settings')):
        handler.lambda_handler(LAUNCH, None)
    session = handler._supervisor().sessions.get(RUN_ID, 'fixer-1')
    assert session is not None
    assert session.harness[session.harness.index('--model') + 1] == OPUS5


@pytest.mark.usefixtures('wired')
def test_a_start_with_nothing_of_its_family_passing_is_refused_before_anything_is_written():
    with patch('shared.model_config.check_row_verdicts', return_value=_family_failing('opus')), \
            pytest.raises(RuntimeRefused, match='no model of its family passes the model check'):
        _start(model_choice='opus')   # (Opus 5.5, 5 and 4.8 all fail the check)
    assert RunStore(_table()).get(RUN_ID) is None


@pytest.mark.usefixtures('wired', 'priced')
def test_a_restart_naming_a_model_the_check_fails_runs_its_child_on_its_familys_passing_one(monkeypatch):
    from engineering.runtime.runs import run_pk
    from engineering.runtime.test.test_engineering_child_run import CHILD, PARENT, RESUME, _parent
    from shared import aws as shared_aws
    _parent(monkeypatch)
    _table().update_item(Key={'pk': run_pk(PARENT), 'sk': 'META'}, UpdateExpression='SET model_choice = :m',
                         ExpressionAttributeValues={':m': 'sonnet'})
    monkeypatch.setattr(shared_aws, 'invoke_lambda_async', lambda *_: None)
    monkeypatch.setenv('ENGINEERING_RUNTIME_FUNCTION', 'voc-engineering-runtime')
    with patch('shared.model_config.check_row_verdicts', return_value={OPUS55: False}):
        handler.start_handler({**RESUME, 'model_choice': 'opus'}, None)
    child = RunStore(_table()).get(CHILD)
    assert child is not None
    assert (child.model_choice, child.role_models.get('fixer')) == ('', OPUS5)


@pytest.mark.usefixtures('wired')
def test_a_run_choice_of_auto_never_starts_a_card_model_the_check_fails():
    # (fixer's card runs Sonnet 5.5; every model of its line fails the check: refused, nothing written. Since 8.00.00,
    # G261, every listed model is priced by default, so the check alone decides)
    with patch('shared.model_config.check_row_verdicts', return_value=_family_failing('sonnet')), \
            pytest.raises(RuntimeRefused, match='no model of its family passes the model check'):
        _start(model_choice='auto')
    assert RunStore(_table()).get(RUN_ID) is None


@pytest.mark.usefixtures('wired')
def test_a_start_on_kiro_alone_reads_no_check(monkeypatch):
    for name, value in {'ENGINEERING_HARNESS': 'kiro', 'ENGINEERING_KIRO_KEY_PARAMETER': '/voc/engineering-kiro/api-key'
                        }.items():
        monkeypatch.setenv(name, value)
    with patch('shared.model_config.check_row_verdicts', side_effect=AssertionError('a Kiro start read the check')):
        _start(model_choice='opus')
    run = RunStore(_table()).get(RUN_ID)
    assert run is not None
    assert run.model_choice == 'opus'


@pytest.mark.usefixtures('wired')
def test_a_start_with_no_check_runs_as_before():
    with patch('shared.model_config.check_row_verdicts', return_value=None):
        _start(model_choice='opus')
    run = RunStore(_table()).get(RUN_ID)
    assert run is not None
    assert run.model_choice == 'opus'
