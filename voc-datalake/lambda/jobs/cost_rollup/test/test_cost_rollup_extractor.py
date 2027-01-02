"""(8.00.00) voc-cost-rollup reads the product-document extractor's log group too: CloudFormation names it after
VocCoreStack (``SYSTEM_EXTRA_LOG_GROUPS``, as the System logs search reads it), so the ``voc-*`` pattern alone missed
its ``bedrock_usage`` lines and an extraction's model calls counted to no workspace. On moto, in the world of
test_cost_rollup.py."""
from __future__ import annotations

from jobs.cost_rollup.handler import handle_event
from jobs.cost_rollup.test.test_cost_rollup import ACME, GROUPS, YESTERDAY, Logs, by_day, usage
from jobs.cost_rollup.test.test_cost_rollup import world as world  # the shared moto world (a fixture)

EXTRACTOR_PREFIX = 'VocCoreStack-ProductDocExtractorLambdaLogs'
EXTRACTOR_GROUP = f'{EXTRACTOR_PREFIX}A1B2C3D4-xyz'


def _queried(logs: Logs) -> set[str]:
    return {name for query in logs.started for name in query['logGroupNames']}


def test_the_extractors_group_is_read_with_the_lambdas_and_its_calls_counted(world, monkeypatch):
    monkeypatch.setenv('SYSTEM_EXTRA_LOG_GROUPS', f'product-doc-extractor={EXTRACTOR_PREFIX}')
    logs = Logs([*GROUPS, EXTRACTOR_GROUP], by_day({YESTERDAY: [usage(ACME, calls=2)]}))
    outcome = handle_event({'days': [YESTERDAY]}, world.rollup(logs))
    assert _queried(logs) == {*GROUPS, EXTRACTOR_GROUP}
    assert outcome['log_groups'] == len(GROUPS) + 1
    assert [row['totals']['calls'] for row in world.rows(f'WS#{ACME}#COST')] == [2]


def test_without_the_variable_only_the_pattern_is_read(world, monkeypatch):
    monkeypatch.delenv('SYSTEM_EXTRA_LOG_GROUPS', raising=False)
    logs = Logs([*GROUPS, EXTRACTOR_GROUP], by_day({}))
    handle_event({'days': [YESTERDAY]}, world.rollup(logs))
    assert _queried(logs) == set(GROUPS)
