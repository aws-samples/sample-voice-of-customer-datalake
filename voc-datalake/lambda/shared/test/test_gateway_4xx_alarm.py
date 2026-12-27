"""shared/ops_alerts.py's alarm on the API stage's 4XX rate (G235): created at runtime, as every alert, once an admin
turns alerting on (no fixed cost by default), from the REST API and stage CDK passes (``OPS_ALERTS_API_NAME``,
``OPS_ALERTS_API_STAGE``). A throttled public route answers 429, a 4XX, and REST APIs publish no ThrottledRequests
metric, so the alarm reads the stage's free ``4XXError`` and ``Count`` and fires on a quarter of the requests refused
in three periods running, a period of fewer than 100 requests read as none.
"""
from __future__ import annotations

from typing import Final

from jobs.workspace_delete.test.test_needs_operator_alarm import TARGETS, _alarms
from shared import ops_alerts

API: Final = 'voc-analytics-api-123456789012-us-east-1'
ENV: Final = {**TARGETS, 'OPS_ALERTS_API_NAME': API, 'OPS_ALERTS_API_STAGE': 'v1'}
SLUG: Final = 'api-4xx-rate'


def test_no_alarm_without_the_api_and_its_stage():
    assert SLUG not in _alarms(TARGETS)
    assert SLUG not in _alarms({**TARGETS, 'OPS_ALERTS_API_NAME': API})


def test_one_alarm_on_the_stages_refused_share_of_its_requests():
    alarm = _alarms(ENV)[SLUG]
    stats = {metric['Id']: metric['MetricStat'] for metric in alarm['Metrics'] if 'MetricStat' in metric}
    dimensions = [{'Name': 'ApiName', 'Value': API}, {'Name': 'Stage', 'Value': 'v1'}]
    assert {name: (stat['Metric']['Namespace'], stat['Metric']['MetricName'], stat['Metric']['Dimensions'],
                   stat['Stat'], stat['Period']) for name, stat in stats.items()} == {
        'refused': ('AWS/ApiGateway', '4XXError', dimensions, 'Sum', ops_alerts.PERIOD_SECONDS),
        'requests': ('AWS/ApiGateway', 'Count', dimensions, 'Sum', ops_alerts.PERIOD_SECONDS)}
    assert alarm['Metrics'][-1] == {'Id': 'rate', 'Label': 'Refused share of requests', 'ReturnData': True,
                                    'Expression': 'IF(requests >= 100, refused / requests, 0)'}
    assert (alarm['Threshold'], alarm['EvaluationPeriods'], alarm['DatapointsToAlarm'], alarm['TreatMissingData']) == (
        0.25, 3, 3, 'notBreaching')


def test_it_says_a_throttle_is_one_cause_and_where_to_look():
    description = _alarms(ENV)[SLUG]['AlarmDescription']
    assert '429' in description
    assert 'API access log' in description


def test_the_alarm_bills_its_two_metrics():
    assert ops_alerts.billed_metric_count([_alarms(ENV)[SLUG]]) == 2
