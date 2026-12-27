"""A benchmark session's role session (8.00.00, G249; runtime/launcher.py ``bench_for``): its role's, tagged as every
session of the run, narrowed to Bedrock and the run's objects: no board, broker, bus, queue or parameter (the Kiro key
included)."""
from __future__ import annotations

import json

from engineering.runtime.launcher import BENCH_SESSION_POLICY, Launcher
from engineering.runtime.test.conftest import ROLE_ARNS, RUN, FakeSts


def test_a_benchmark_session_is_its_roles_narrowed_to_models_and_the_runs_objects() -> None:
    sts = FakeSts()
    Launcher(sts, ROLE_ARNS).bench_for(role='fixer', connection='conn-harbor', run_id=RUN, agent_id='fixer-999')
    (call,) = sts.calls
    assert call['RoleArn'] == ROLE_ARNS['fixer']
    assert json.loads(call['Policy']) == BENCH_SESSION_POLICY
    assert {tag['Key']: tag['Value'] for tag in call['Tags']} == {
        'ws': 'default', 'run': RUN, 'agent': 'fixer-999', 'connection': 'conn-harbor'}
    assert call['RoleSessionName'] == f'{RUN}.999'
    [statement] = BENCH_SESSION_POLICY['Statement']
    assert statement['Effect'] == 'Allow'
    assert {action.split(':')[0] for action in statement['Action']} == {'bedrock', 's3', 'kms'}
    assert not any(action.startswith(('ssm:', 'lambda:', 'events:', 'sqs:', 'sts:', 'dynamodb:'))
                   for action in statement['Action'])
    assert 's3:ListBucket' not in statement['Action']
    assert 's3:DeleteObject' not in statement['Action']
