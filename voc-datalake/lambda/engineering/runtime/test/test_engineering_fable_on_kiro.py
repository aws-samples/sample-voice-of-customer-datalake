"""(8.00.00, the owner's 2026-12-26 "allow it") A person's Fable choice for a role on Kiro, a role's (the Registry's) or
a run's: it runs the exact Fable model the scope's Kiro key listing gives (``model_choice.listed_fable``, the judgement
seats' matching), at the save, the start and the launch; refused only while the listing names none. A native role's
Fable is as before, and reads no listing."""
from __future__ import annotations

import json
from typing import Any
from unittest.mock import Mock

import pytest

from engineering import model_choices
from engineering.judgement_fable import Setting, applied
from engineering.runtime import handler, harness_switch
from engineering.runtime.harness import model_choice
from engineering.runtime.harness.skills import HARNESS_ENTRY
from engineering.runtime.interface import RuntimeRefused
from engineering.runtime.runs import Run, RunCaps
from shared.test.deployment_tables import empty_deployment_tables  # noqa: F401 - a fixture, by its name

# (the engineering pickers read the model check's row (engineering/model_choices.py failing_now): the deployment's
# tables under moto, empty, so the read meets no check, never AWS)
pytestmark = pytest.mark.usefixtures('empty_deployment_tables')

FABLE = 'global.anthropic.claude-fable-5-2'
SONNET = 'global.anthropic.claude-sonnet-5-5'
ARGV = (*HARNESS_ENTRY, '--adapter', 'converse', '--model', SONNET)
PARAMETER = '/voc/engineering-kiro/api-key'
KIRO = {'ENGINEERING_HARNESS': 'kiro', 'ENGINEERING_KIRO_KEY_PARAMETER': PARAMETER}
RETAINED = {'ENGINEERING_FABLE_RETENTION': 'aws_review',
            'ENGINEERING_MODEL_PRICES': json.dumps({FABLE: {'input': '8', 'output': '40'}})}
LISTED = ['claude-opus-5.5', 'claude-fable-5.2', 'claude-sonnet-5.5']
UNLISTED = ['claude-opus-5.5', 'claude-sonnet-5.5']


def _unread(*_args: Any) -> list[str]:
    raise AssertionError('the Kiro key listing is read only for a Fable choice on a role on Kiro')


def _set(monkeypatch: pytest.MonkeyPatch, env: dict[str, str]) -> None:
    for name, value in env.items():
        monkeypatch.setenv(name, value)


def test_the_listed_fable_is_the_choice_where_listed_else_the_first_fable_else_none():
    two = ['claude-opus-5.5', 'claude-fable-5.2', 'claude-fable-5.2-preview']
    assert [model_choice.listed_fable(two), model_choice.listed_fable(two, 'claude-fable-5.2-preview'),
            model_choice.listed_fable(two, 'fable'), model_choice.listed_fable(UNLISTED, 'fable'),
            model_choice.listed_fable([], 'fable')] == ['claude-fable-5.2', 'claude-fable-5.2-preview',
                                                        'claude-fable-5.2', None, None]


def test_the_judgement_seats_and_a_persons_choice_match_the_same_name():
    """One matching: the name a seat runs with the setting on is the one a person's Fable on Kiro runs."""
    listed = ['claude-opus-5.5', 'Claude-Fable-5.2-Preview']
    seat = applied(Setting(on=True), KIRO, listed).choices['hunter'].removeprefix(model_choice.KIRO_FABLE)
    assert seat == model_choice.listed_fable(listed, 'fable') == 'Claude-Fable-5.2-Preview'


@pytest.mark.parametrize('choice', ['fable', FABLE, 'claude-fable-5.2', 'fable-5.2'])
def test_a_persons_fable_on_kiro_launches_the_listed_name(choice: str):
    argv, model = harness_switch.with_model(ARGV, 'fixer', KIRO, choice, LISTED)
    assert (model, argv[argv.index('--kiro-model') + 1], argv[argv.index('--adapter') + 1]) == (
        'claude-fable-5.2', 'claude-fable-5.2', 'kiro')


def test_the_listing_is_read_only_for_a_fable_choice_on_a_role_on_kiro():
    assert [harness_switch.reads_listing('fixer', KIRO, 'fable'), harness_switch.reads_listing('fixer', KIRO, 'sol'),
            harness_switch.reads_listing('fixer', KIRO, ''), harness_switch.reads_listing('fixer', RETAINED, 'fable'),
            harness_switch.reads_listing('hunter', KIRO, model_choice.KIRO_FABLE + 'claude-fable-5.2')] == [
        True, False, False, False, False]


def test_the_registry_takes_a_kiro_roles_fable_once_the_listing_names_one():
    assert model_choices.check('fable', ['fixer'], KIRO, lambda: LISTED) == 'fable'
    assert model_choices.check(FABLE, ['fixer'], KIRO, lambda: LISTED) == FABLE
    with pytest.raises(model_choice.ModelChoiceError, match='Refresh models'):
        model_choices.check('fable', ['fixer'], KIRO, lambda: UNLISTED)


def test_a_native_roles_fable_is_unchanged_and_reads_no_listing():
    assert model_choices.check('fable', ['fixer'], RETAINED, _unread) == 'fable'
    with pytest.raises(model_choice.ModelChoiceError, match="Fable needs this account's Bedrock data retention"):
        model_choices.check('fable', ['fixer'], {}, _unread)
    argv, model = harness_switch.with_model(ARGV, 'fixer', RETAINED, 'fable')
    assert (model, argv[-1], '--kiro-model' in argv) == (FABLE, FABLE, False)


def test_the_kiro_listing_reader_reads_once_and_names_none_without_a_table(monkeypatch: pytest.MonkeyPatch):
    from shared import engineering_kiro_key

    reads: list[object] = []

    def stored(table: object) -> dict[str, Any]:
        reads.append(table)
        return {'models': LISTED}

    monkeypatch.setattr(engineering_kiro_key, 'stored_listing', stored)
    read = model_choices.kiro_listing('table')
    assert (read(), read(), reads, model_choices.kiro_listing(None)()) == (tuple(LISTED), tuple(LISTED), ['table'], ())


def test_a_start_takes_a_kiro_roles_fable_once_the_listing_names_one(monkeypatch: pytest.MonkeyPatch):
    _set(monkeypatch, KIRO)
    monkeypatch.setattr(handler, '_kiro_listed', lambda: LISTED)
    handler._refuse_native('fable', {}, '')
    handler._refuse_native('', {'fixer': 'fable'}, '')
    monkeypatch.setattr(handler, '_kiro_listed', lambda: UNLISTED)
    with pytest.raises(RuntimeRefused, match='the builder runs on Kiro: fable names Fable'):
        handler._refuse_native('fable', {}, '')


def test_a_start_with_no_fable_on_kiro_reads_no_listing(monkeypatch: pytest.MonkeyPatch):
    _set(monkeypatch, KIRO)
    listing = Mock(side_effect=_unread)
    monkeypatch.setattr(handler, '_kiro_listed', listing)
    handler._refuse_native('sol', {'fixer': 'opus'}, '')
    listing.assert_not_called()


def test_a_runs_fable_with_roles_on_both_harnesses_needs_both(monkeypatch: pytest.MonkeyPatch):
    """A run's one Fable for every role: its native roles need Fable natively (aws_review), its role on Kiro the
    listed Fable; with both, the start passes."""
    _set(monkeypatch, {**KIRO, 'ENGINEERING_HARNESS': 'kiro:fixer', **RETAINED})
    monkeypatch.setattr(handler, '_kiro_listed', lambda: LISTED)
    handler._refuse_native('fable', {}, '')
    monkeypatch.setenv('ENGINEERING_FABLE_RETENTION', 'inherit')
    with pytest.raises(RuntimeRefused, match='runs on the native harness'):
        handler._refuse_native('fable', {}, '')


def _run(**models: Any) -> Run:
    return Run(run_id='run-1', status='active', started_at=1_766_700_000, caps=RunCaps(max_tasks=4), **models)


def test_a_launch_on_kiro_passes_the_listed_name(monkeypatch: pytest.MonkeyPatch):
    _set(monkeypatch, KIRO)
    asked: list[str] = []

    def listed(again: str) -> list[str]:
        asked.append(again)
        return ['claude-opus-5.5', 'Claude-Fable-5.2-Preview']

    monkeypatch.setattr(handler, '_kiro_listed', listed)
    argv, labels = handler._launch_model(ARGV, {}, 'fixer', _run(role_models={'fixer': 'fable'}))
    assert (argv[argv.index('--kiro-model') + 1], labels, asked) == (
        'Claude-Fable-5.2-Preview', {'model': 'Claude-Fable-5.2-Preview', 'model_choice': 'fable'},
        ['ask for the launch again'])


def test_a_launch_on_kiro_whose_listing_names_no_fable_is_refused(monkeypatch: pytest.MonkeyPatch):
    _set(monkeypatch, KIRO)
    monkeypatch.setattr(handler, '_kiro_listed', lambda _again: UNLISTED)
    with pytest.raises(RuntimeRefused, match="fable names Fable, which a role on Kiro runs as the Fable model"):
        handler._launch_model(ARGV, {}, 'fixer', _run(model_choice='fable'))


def test_a_native_launch_reads_no_listing(monkeypatch: pytest.MonkeyPatch):
    _set(monkeypatch, RETAINED)
    monkeypatch.setattr(handler, '_kiro_listed', _unread)
    argv, labels = handler._launch_model(ARGV, {}, 'fixer', _run(role_models={'fixer': 'fable'}))
    assert (argv[-1], labels) == (FABLE, {'model': FABLE, 'model_choice': 'fable'})


#: (8.00.00, the owner's "kiro has the model listed so we should allow it to work") The account's Bedrock data
#: retention as a reader may find it, never aws_review: switched off (-c engineeringFableRetention=false, the resource
#: only reads), an owner's mode, none recorded, and a record the Agents API could not read.
NOT_RETAINED = [{'ENGINEERING_FABLE_RETENTION': 'inherit', 'ENGINEERING_FABLE_RETENTION_SWITCH': 'off'},
                {'ENGINEERING_FABLE_RETENTION': 'none'}, {},
                {'ENGINEERING_FABLE_RETENTION': model_choice.unreadable('AccessDeniedException')}]
NOT_RETAINED_IDS = ['switched-off', 'owners-none', 'no-record', 'unreadable']
RETENTION_REFUSAL = "Fable needs this account's Bedrock data retention"


@pytest.mark.parametrize('retention', NOT_RETAINED, ids=NOT_RETAINED_IDS)
def test_fable_on_kiro_never_waits_on_the_bedrock_retention(monkeypatch: pytest.MonkeyPatch,
                                                            retention: dict[str, str]):
    """The save, the start, the launch and the judgement seats: Fable on Kiro follows the Kiro key's listing alone."""
    env = {**KIRO, **retention}
    assert model_choices.check('fable', ['fixer'], env, lambda: LISTED) == 'fable'
    argv, model = harness_switch.with_model(ARGV, 'fixer', env, 'fable', LISTED)
    assert (model, argv[argv.index('--kiro-model') + 1]) == ('claude-fable-5.2', 'claude-fable-5.2')
    assert applied(Setting(on=True), env, LISTED).choices['hunter'] == f'{model_choice.KIRO_FABLE}claude-fable-5.2'
    _set(monkeypatch, env)
    monkeypatch.setattr(handler, '_kiro_listed', lambda: LISTED)
    handler._refuse_native('fable', {}, '')


@pytest.mark.parametrize('retention', NOT_RETAINED, ids=NOT_RETAINED_IDS)
def test_native_fable_is_still_refused_by_the_same_retention(monkeypatch: pytest.MonkeyPatch,
                                                             retention: dict[str, str]):
    """The same deployment with the hunter alone on Kiro: the fixer's native Fable waits on aws_review, as before."""
    env = {**KIRO, 'ENGINEERING_HARNESS': 'kiro:hunter', **retention}
    with pytest.raises(model_choice.ModelChoiceError, match=RETENTION_REFUSAL):
        model_choices.check('fable', ['fixer'], env, _unread)
    with pytest.raises(RuntimeRefused, match=RETENTION_REFUSAL):
        harness_switch.with_model(ARGV, 'fixer', env, 'fable')
    _set(monkeypatch, env)
    monkeypatch.setattr(handler, '_kiro_listed', _unread)
    with pytest.raises(RuntimeRefused, match='the fixer runs on the native harness'):
        handler._refuse_native('', {'fixer': 'fable'}, '')
