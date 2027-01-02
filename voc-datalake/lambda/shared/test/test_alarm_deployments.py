"""(8.00.00) Alerting's alarms that read a count by a function's service read its deployment too, and the three
alarms 8.00.00 adds (shared/ops_alerts.py).

The Powertools service names are the same in every deployment (``voc-retention``, ``voc-mcp-global-api``, …), so
until 8.00.00 two deployments in one account and region (a ``deploymentPrefix`` beside another) wrote one series and
fired each other's alarms. Every such count now carries ``Deployment`` (shared/model_pick.py ``deployment_of``: the
aggregates table's name, or on a function without it the same name its own name tells), and every such alarm reads it.
"""
from __future__ import annotations

from typing import Any, Final

import pytest

from shared import model_pick, ops_alerts

DEPLOYMENT_A: Final = 'voc-aggregates-123456789012-us-east-1'
DEPLOYMENT_B: Final = 'b-voc-aggregates-123456789012-us-east-1'
TOPIC: Final = 'arn:aws:sns:us-east-1:123456789012:voc-ops-alarms-123456789012-us-east-1'
EVERY_SERVICE: Final = {
    'OPS_ALERTS_MCP_SERVICE': 'voc-mcp-global-api',
    'OPS_ALERTS_ENGINEERING_SERVICES': 'voc-agents-api,voc-engineering-board',
    'OPS_ALERTS_RETENTION_SERVICE': 'voc-retention',
    'OPS_ALERTS_WORKSPACE_DELETE_SERVICE': 'voc-workspace-delete',
    'OPS_ALERTS_FREEZE_SERVICES': 'voc-settings-api,voc-chat-stream',
    'OPS_ALERTS_ENGINEERING_BROKER_SERVICE': 'voc-engineering-broker',
    'OPS_ALERTS_INGESTION_SERVICE': 'voc-ingestion',
}


def _alarms(deployment: str, **extra: str) -> dict[str, dict[str, Any]]:
    prefix = f'voc-alerts-{deployment}'
    targets = ops_alerts.load_targets({'OPS_ALERTS_TOPIC_ARN': TOPIC, 'OPS_ALERTS_ALARM_PREFIX': prefix,
                                       'AGGREGATES_TABLE': deployment, **EVERY_SERVICE, **extra})
    assert targets is not None
    return {alarm['AlarmName'].removeprefix(f'{prefix}-'): alarm for alarm in ops_alerts.alarm_definitions(targets)}


def _service_metrics(alarm: dict[str, Any]) -> list[list[dict[str, str]]]:
    """Every metric's dimensions an alarm reads (a single metric's, or each of a math alarm's)."""
    if 'Metrics' not in alarm:
        return [alarm['Dimensions']]
    return [metric['MetricStat']['Metric']['Dimensions'] for metric in alarm['Metrics'] if 'MetricStat' in metric]


SERVICE_ALARMS: Final = (
    'mcp-auth-denied', 'mcp-tool-denied', 'mcp-tool-failed', 'mcp-rate-limited', 'engineering-denied-reads',
    'retention-runs', 'migration-hold-past-max', 'workspace-delete-needs-operator', 'deployment-freeze-unreadable',
    'engineering-pull-request-unrecorded', 'plugin-secrets-refused',
)


@pytest.mark.parametrize('slug', SERVICE_ALARMS)
def test_every_alarm_on_a_service_reads_its_own_deployment_beside_the_service(slug):
    for dimensions in _service_metrics(_alarms(DEPLOYMENT_A)[slug]):
        assert [dimension['Name'] for dimension in dimensions] == ['Deployment', 'service']
        assert dimensions[0]['Value'] == DEPLOYMENT_A


def test_two_deployments_in_one_account_and_region_read_different_series():
    a, b = _alarms(DEPLOYMENT_A), _alarms(DEPLOYMENT_B)
    for slug in SERVICE_ALARMS:
        assert _service_metrics(a[slug]) != _service_metrics(b[slug]), slug


def _function(name: str, service: str) -> dict[str, str]:
    return {'AWS_LAMBDA_FUNCTION_NAME': name, 'POWERTOOLS_SERVICE_NAME': service}


def test_the_deployment_is_the_aggregates_table_else_the_one_its_own_name_tells():
    named = _function('b-voc-chat-api-123456789012-us-east-1', 'voc-chat-api')
    assert model_pick.deployment_of({'AGGREGATES_TABLE': DEPLOYMENT_A, **named}) == DEPLOYMENT_A
    # A function that names no aggregates table: its own name, its service swapped for the table's base name.
    assert model_pick.deployment_of(_function('voc-chat-api-123456789012-us-east-1', 'voc-chat-api')) == DEPLOYMENT_A
    assert model_pick.deployment_of(_function('b-voc-engineering-runtime-123456789012-us-east-1',
                                              'voc-engineering-runtime')) == DEPLOYMENT_B
    assert model_pick.deployment_dimensions(_function('b-voc-mcp-tokens-api-123456789012-us-east-1',
                                                      'voc-mcp-tokens-api')) == {'Deployment': DEPLOYMENT_B}


@pytest.mark.parametrize('env', [
    {},
    {'AWS_LAMBDA_FUNCTION_NAME': 'voc-chat-api-123456789012-us-east-1'},
    _function('voc-projects-assist-123456789012-us-east-1', 'voc-projects-api'),   # not named after its service
    _function('xvoc-chat-api-123456789012-us-east-1', 'voc-chat-api'),            # the service inside another word
], ids=['nothing', 'no-service', 'another-name', 'not-a-word'])
def test_a_name_that_tells_no_deployment_is_unknown_never_a_guess(env):
    assert model_pick.deployment_of(env) == model_pick.UNKNOWN_DEPLOYMENT


def test_every_powertools_metric_carries_the_deployment_as_a_default_dimension():
    from shared.logging import metrics

    assert model_pick.DEPLOYMENT_DIMENSION in metrics.default_dimensions


class TestTheAlarmsAdded:
    def test_a_pull_request_the_broker_could_not_record(self):
        alarm = _alarms(DEPLOYMENT_A)['engineering-pull-request-unrecorded']
        assert (alarm['Namespace'], alarm['MetricName'], alarm['Statistic'], alarm['Threshold']) == (
            'VoC', 'EngineeringPullRequestUnrecorded', 'Sum', 0)
        assert alarm['Dimensions'][1] == {'Name': 'service', 'Value': 'voc-engineering-broker'}

    def test_a_plugin_secret_a_run_could_not_read(self):
        alarm = _alarms(DEPLOYMENT_A)['plugin-secrets-refused']
        assert (alarm['Namespace'], alarm['MetricName'], alarm['Threshold'], alarm['TreatMissingData']) == (
            'VoC', ops_alerts.PLUGIN_SECRETS_REFUSED_METRIC, 0, 'notBreaching')
        assert 'Refusing to load plugin secrets' in alarm['AlarmDescription']

    def test_the_apis_4xx_share_once_enough_requests_were_made(self):
        alarm = _alarms(DEPLOYMENT_A, OPS_ALERTS_API_NAME='voc-analytics-api-123456789012-us-east-1')['api-4xx-rate']
        stats = {metric['Id']: metric['MetricStat']['Metric'] for metric in alarm['Metrics'] if 'MetricStat' in metric}
        assert {metric_id: (stat['Namespace'], stat['MetricName'], stat['Dimensions'])
                for metric_id, stat in stats.items()} == {
            'refused': ('AWS/ApiGateway', '4XXError',
                        [{'Name': 'ApiName', 'Value': 'voc-analytics-api-123456789012-us-east-1'}]),
            'requests': ('AWS/ApiGateway', 'Count',
                         [{'Name': 'ApiName', 'Value': 'voc-analytics-api-123456789012-us-east-1'}]),
        }
        [expression] = [metric for metric in alarm['Metrics'] if 'Expression' in metric]
        floor = ops_alerts.API_4XX_MIN_REQUESTS
        assert expression['Expression'] == f'IF(requests >= {floor}, 100 * refused / requests, 0)'
        assert (alarm['Threshold'], alarm['ComparisonOperator']) == (
            ops_alerts.API_4XX_RATE_THRESHOLD_PERCENT, 'GreaterThanThreshold')
        assert ops_alerts.billed_metric_count([alarm]) == 2
        assert '429' in alarm['AlarmDescription']
        assert len(alarm['AlarmDescription']) <= 1024

    def test_none_of_them_without_its_target(self):
        prefix = 'voc-alerts-x'
        targets = ops_alerts.load_targets({'OPS_ALERTS_TOPIC_ARN': TOPIC, 'OPS_ALERTS_ALARM_PREFIX': prefix})
        assert targets is not None
        names = {alarm['AlarmName'] for alarm in ops_alerts.alarm_definitions(targets)}
        assert not names & {f'{prefix}-{slug}' for slug in (
            'engineering-pull-request-unrecorded', 'plugin-secrets-refused', 'api-4xx-rate')}

    @pytest.mark.parametrize('slug', ['engineering-pull-request-unrecorded', 'plugin-secrets-refused'])
    def test_each_description_fits_cloudwatch(self, slug):
        assert len(_alarms(DEPLOYMENT_A)[slug]['AlarmDescription']) <= 1024
