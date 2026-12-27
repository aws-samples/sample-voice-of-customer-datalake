"""shared/ops_alerts.py's alarm on a workspace's hard delete that needs an operator (the owner's decision of
2026-12-09 for M4's discard): created at runtime, as every alert, once an admin turns alerting on, on the metric the
job prints when it ends failed with no resume left (shared/workspace_deletes.py ``needs_operator``, which the resume
route prints too), by the job's service."""
from __future__ import annotations

import re
from typing import Any, Final

from shared import ops_alerts, workspace_deletes
from shared.test.repo_paths import repo_root

DEPLOYMENT: Final = 'voc-aggregates-123456789012-us-east-1'
TARGETS: Final = {'OPS_ALERTS_TOPIC_ARN': 'arn:aws:sns:us-east-1:123456789012:voc-ops-alarms',
                  'OPS_ALERTS_ALARM_PREFIX': 'voc-alerts-123456789012-us-east-1', 'AGGREGATES_TABLE': DEPLOYMENT}
SLUG: Final = 'workspace-delete-needs-operator'


def _alarms(env: dict[str, str]) -> dict[str, dict[str, Any]]:
    targets = ops_alerts.load_targets(env)
    assert targets is not None
    prefix = f"{TARGETS['OPS_ALERTS_ALARM_PREFIX']}-"
    return {alarm['AlarmName'].removeprefix(prefix): alarm for alarm in ops_alerts.alarm_definitions(targets)}


def test_no_alarm_without_the_hard_delete():
    assert SLUG not in _alarms(TARGETS)


def test_one_alarm_on_the_metric_the_job_prints_by_its_service_any_in_five_minutes():
    alarm = _alarms({**TARGETS, 'OPS_ALERTS_WORKSPACE_DELETE_SERVICE': workspace_deletes.WORKSPACE_DELETE_SERVICE})[SLUG]
    service = workspace_deletes.WORKSPACE_DELETE_SERVICE
    assert (alarm['Namespace'], alarm['MetricName'], alarm['Dimensions']) == (
        'VoC', 'WorkspaceDeleteNeedsOperator', [{'Name': 'Deployment', 'Value': DEPLOYMENT},
                                                {'Name': 'service', 'Value': service}])
    assert (alarm['Statistic'], alarm['Period'], alarm['Threshold'], alarm['EvaluationPeriods']) == ('Sum', 300, 0, 1)
    assert (alarm['ComparisonOperator'], alarm['TreatMissingData']) == ('GreaterThanThreshold', 'notBreaching')
    # It says what to read and where the manual step is.
    assert 'WSDELETE' in alarm['AlarmDescription']
    assert 'A delete that needs an operator' in alarm['AlarmDescription']


def test_the_service_is_the_delete_jobs_own_name_in_cdk():
    """The metric's service (printed by the job and by the resume route alike) is the job's POWERTOOLS_SERVICE_NAME,
    lib/utils/function-names.ts ``WORKSPACE_DELETE_FUNCTION_BASE_NAME``, which the logs API's alarm reads."""
    names = (repo_root() / 'lib' / 'utils' / 'function-names.ts').read_text(encoding='utf-8')
    found = re.search(r"WORKSPACE_DELETE_FUNCTION_BASE_NAME = '([^']+)'", names)
    assert found is not None
    assert found.group(1) == workspace_deletes.WORKSPACE_DELETE_SERVICE
