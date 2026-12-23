"""`scripts/operator_common.py` `stack_output`: the one CloudFormation output lookup the operator scripts share."""
from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from shared.test.repo_paths import load_module_from_path, repo_root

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
