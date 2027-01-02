"""The alarm on a freeze that cannot be read (M3-2, 7.551.00; shared/ops_alerts.py), created at runtime like every
alert once an administrator turns alerting on. Outside a migration any ``DeploymentFreezeUnreadable`` is a fault (a
missing grant or ``WORKSPACES_TABLE`` makes every deployment write 503 from the deploy on), so the alarm fires on any
count in a 5-minute period, summed over the refusing services CDK names (lib/stacks/dlq-alarms.ts
``DEPLOYMENT_FREEZE_API_SERVICES``, held to the template's functions by lib/stacks/api-stack-freeze-read.test.ts), at
most ten metrics an alarm."""
from __future__ import annotations

from typing import Any

import pytest

from shared import ops_alerts
from shared.logging import metrics

TOPIC = 'arn:aws:sns:eu-west-1:210987654321:voc-ops-alarms-b'
DEPLOYMENT = 'b-voc-aggregates-210987654321-eu-west-1'
BASE = {'OPS_ALERTS_ALARM_PREFIX': 'voc-alerts-b', 'OPS_ALERTS_TOPIC_ARN': TOPIC, 'AGGREGATES_TABLE': DEPLOYMENT}


def _alarms(env: dict[str, str]) -> dict[str, dict[str, Any]]:
    """Each alarm alerting would create for ``env``, by its slug (the name less the deployment's prefix)."""
    found = ops_alerts.load_targets(env)
    if found is None:
        pytest.fail('alerting is not configured')
    return {alarm['AlarmName'].split('voc-alerts-b-', 1)[1]: alarm for alarm in ops_alerts.alarm_definitions(found)}


def test_no_alarm_without_the_services() -> None:
    assert [slug for slug in _alarms(BASE) if slug.startswith('deployment-freeze')] == []


def test_one_alarm_sums_the_unreadable_freeze_over_each_service_above_zero() -> None:
    alarm = _alarms({**BASE, 'OPS_ALERTS_FREEZE_SERVICES': 'voc-a,voc-b'})['deployment-freeze-unreadable']
    stats = [metric['MetricStat'] for metric in alarm['Metrics'] if 'MetricStat' in metric]
    assert {(stat['Metric']['Namespace'], stat['Metric']['MetricName']) for stat in stats} == {
        (metrics.namespace, 'DeploymentFreezeUnreadable')}
    by_deployment = {'Name': 'Deployment', 'Value': DEPLOYMENT}
    assert [stat['Metric']['Dimensions'] for stat in stats] == [
        [by_deployment, {'Name': 'service', 'Value': 'voc-a'}], [by_deployment, {'Name': 'service', 'Value': 'voc-b'}]]
    assert (alarm['Metrics'][-1]['Expression'], alarm['Threshold'], alarm['EvaluationPeriods'],
            alarm['AlarmActions'], alarm['TreatMissingData']) == ('SUM([m0,m1])', 0, 1, [TOPIC], 'notBreaching')
    assert 'WORKSPACES_TABLE' in alarm['AlarmDescription']


def test_the_alarms_description_names_a_malformed_mark_too() -> None:
    """The metric also counts a mark that was read but names no workspace (shared/deployment_freeze.py ``FreezeCache``,
    once per container): the description says so, that the alarm may clear while default stays refused, how the logs
    tell it from a failed read, and its fix, within CloudWatch's 1024."""
    from shared import deployment_freeze

    description = _alarms({**BASE, 'OPS_ALERTS_FREEZE_SERVICES': 'voc-a'})['deployment-freeze-unreadable'][
        'AlarmDescription']
    assert all(part in description for part in (
        'once per container', 'return to OK', 'error_type MalformedMark', "migrated_to to default's workspace id",
        'recycle every function'))
    # The phrase the description tells the operator to search the logs for is the cache's own log line's.
    assert '"names no workspace"' in description
    assert 'names no workspace' in deployment_freeze._MARK_MALFORMED
    assert len(description) <= 1024


def test_more_than_ten_services_split_into_further_alarms() -> None:
    services = ','.join(f'voc-s{index}' for index in range(12))
    alarms = _alarms({**BASE, 'OPS_ALERTS_FREEZE_SERVICES': services})
    assert [len([m for m in alarms[slug]['Metrics'] if 'MetricStat' in m])
            for slug in ('deployment-freeze-unreadable', 'deployment-freeze-unreadable-2')] == [10, 2]


def test_the_chat_streams_metric_is_the_alarms():
    """The stream (Node) counts its failed reads in an EMF line of its own: the alarm's namespace and
    metric, under a service the CDK names among the alarm's (lib/stacks/dlq-alarms.ts; api-stack-freeze-read.test.ts
    holds that)."""
    import re

    from shared.test.repo_paths import repo_root

    source = (repo_root() / 'lambda' / 'stream' / 'src' / 'assistant' / 'runtime' / 'deployment-freeze.ts').read_text(
        encoding='utf-8')
    namespace = (repo_root() / 'lambda' / 'stream' / 'src' / 'lib' / 'metric-namespace.ts').read_text(encoding='utf-8')

    def declared(text: str, name: str) -> str:
        found = re.search(rf"^(?:export )?const {name} = '([^']+)';$", text, re.MULTILINE)
        assert found is not None, name
        return found.group(1)

    assert declared(source, 'FREEZE_UNREADABLE_METRIC') == ops_alerts.FREEZE_UNREADABLE_METRIC
    assert declared(namespace, 'METRIC_NAMESPACE') == ops_alerts.FREEZE_METRICS_NAMESPACE
    assert declared(source, 'FREEZE_METRIC_SERVICE') == 'voc-chat-stream'
