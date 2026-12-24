"""`scripts/operator_common.py`: the one CloudFormation output lookup the operator scripts share (`stack_output`), and
the projects table setting a workspace claim is written under (`projects_table_named`)."""
from __future__ import annotations

import os
from unittest.mock import MagicMock

import pytest

from shared.test.repo_paths import load_module_from_path, repo_root
from shared.ws_repo import PROJECTS_TABLE_ENV

common = load_module_from_path('operator_common', repo_root() / 'scripts' / 'operator_common.py')


def _cloudformation(outputs: list[dict] | None) -> MagicMock:
    client = MagicMock()
    stack = {} if outputs is None else {'Outputs': outputs}
    client.describe_stacks.return_value = {'Stacks': [stack]}
    return client


def test_answers_the_named_outputs_value_from_the_named_stack():
    client = _cloudformation([{'OutputKey': 'Other', 'OutputValue': 'x'},
                              {'OutputKey': 'FeedbackTableName', 'OutputValue': 'voc-feedback'}])
    assert common.stack_output(client, 'VocCoreStack', 'FeedbackTableName', 'hint') == 'voc-feedback'
    client.describe_stacks.assert_called_once_with(StackName='VocCoreStack')


@pytest.mark.parametrize('outputs', [
    None,
    [],
    [{'OutputKey': 'Other', 'OutputValue': 'x'}],
    [{'OutputKey': 'FeedbackTableName', 'OutputValue': ''}],
], ids=['no_outputs', 'empty_outputs', 'other_key_only', 'empty_value'])
def test_a_missing_output_exits_naming_the_stack_the_key_and_the_hint(outputs):
    with pytest.raises(SystemExit) as raised:
        common.stack_output(_cloudformation(outputs), 'VocCoreStack', 'FeedbackTableName',
                            'pass the table names explicitly')
    assert str(raised.value) == 'VocCoreStack has no FeedbackTableName output; pass the table names explicitly'


class _Refused(Exception):
    pass


def _refusal(setting: str) -> _Refused:
    return _Refused(f'{setting} names another table')


def test_names_the_table_for_the_write_and_unsets_it_after(monkeypatch):
    monkeypatch.delenv(PROJECTS_TABLE_ENV, raising=False)
    with common.projects_table_named('voc-projects', _refusal):
        assert os.environ[PROJECTS_TABLE_ENV] == 'voc-projects'
    assert PROJECTS_TABLE_ENV not in os.environ


def test_a_setting_already_naming_the_same_table_is_kept_after(monkeypatch):
    monkeypatch.setenv(PROJECTS_TABLE_ENV, 'voc-projects')
    with common.projects_table_named('voc-projects', _refusal):
        assert os.environ[PROJECTS_TABLE_ENV] == 'voc-projects'
    assert os.environ[PROJECTS_TABLE_ENV] == 'voc-projects'


def test_a_setting_naming_another_table_is_refused_before_the_write(monkeypatch):
    monkeypatch.setenv(PROJECTS_TABLE_ENV, 'voc-other')
    ran = []
    with (pytest.raises(_Refused, match=f'^{PROJECTS_TABLE_ENV} names another table$'),
          common.projects_table_named('voc-projects', _refusal)):
        ran.append(True)
    assert (ran, os.environ[PROJECTS_TABLE_ENV]) == ([], 'voc-other')


def _failed_write() -> None:
    raise RuntimeError('the transaction failed')


def test_the_setting_is_unset_after_a_write_that_fails(monkeypatch):
    monkeypatch.delenv(PROJECTS_TABLE_ENV, raising=False)
    with pytest.raises(RuntimeError), common.projects_table_named('voc-projects', _refusal):
        _failed_write()
    assert PROJECTS_TABLE_ENV not in os.environ
