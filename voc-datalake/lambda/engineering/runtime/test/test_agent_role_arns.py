"""ENGINEERING_AGENT_ROLES (8.00.00, W7d; launcher.py ``agent_role_arns``): the agent roles' ARN prefix and names, as
lib/stacks/engineering-runtime.ts writes them, give each role's ARN, and anything else is refused, never guessed."""
from __future__ import annotations

import json

import pytest

from engineering.runtime.interface import RuntimeRefused
from engineering.runtime.launcher import agent_role_arns
from engineering.runtime.test.conftest import AGENT_ROLES_ENV, ROLE_ARN_PREFIX, ROLE_ARNS


def test_the_prefix_and_names_give_every_roles_arn():
    assert agent_role_arns(AGENT_ROLES_ENV) == ROLE_ARNS


def test_a_partition_other_than_aws_is_kept():
    raw = json.dumps({'arn_prefix': 'arn:aws-us-gov:iam::111111111111:role/', 'names': {'fixer': 'voc-eng-fixer'}})
    assert agent_role_arns(raw) == {'fixer': 'arn:aws-us-gov:iam::111111111111:role/voc-eng-fixer'}


@pytest.mark.parametrize('raw', [
    '[]',
    json.dumps({'names': {'fixer': 'voc-eng-fixer'}}),
    json.dumps({'arn_prefix': 'arn:aws:iam::111111111111:role/x/', 'names': {}}),
    json.dumps({'arn_prefix': 'arn:aws:s3:::bucket/', 'names': {}}),
    json.dumps({'arn_prefix': ROLE_ARN_PREFIX, 'names': ['voc-eng-fixer']}),
    json.dumps({'arn_prefix': ROLE_ARN_PREFIX, 'names': {'fixer': ''}}),
    json.dumps({'arn_prefix': ROLE_ARN_PREFIX, 'names': {'fixer': 'a/b'}}),
    json.dumps({'arn_prefix': ROLE_ARN_PREFIX, 'names': {'fixer': 'n' * 65}}),
    json.dumps({'arn_prefix': ROLE_ARN_PREFIX, 'names': {'fixer': 7}}),
])
def test_anything_but_a_role_arn_prefix_and_iam_role_names_is_refused(raw: str):
    with pytest.raises(RuntimeRefused, match='ENGINEERING_AGENT_ROLES'):
        agent_role_arns(raw)
