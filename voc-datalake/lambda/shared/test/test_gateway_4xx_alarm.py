"""shared/ops_alerts.py's alarm on the REST API's 4XX share (G235's tests on 8.00.00's one ``api-4xx-rate`` alarm, Y6's
G265): created at runtime, as every alert, once an admin turns alerting on (no fixed cost by default), from the REST
API's name CDK passes (``OPS_ALERTS_API_NAME``). A throttled public route answers 429, a 4XX, and REST APIs publish no
ThrottledRequests metric, so the alarm reads the API's free ``4XXError`` and ``Count`` by its name and fires on more
than ``API_4XX_RATE_THRESHOLD_PERCENT`` percent of the requests refused in one period, a period of fewer than
``API_4XX_MIN_REQUESTS`` requests read as none. A stage is never read: the API has one, and its name is the
deployment's.
"""
from __future__ import annotations

from typing import Final

from jobs.workspace_delete.test.test_needs_operator_alarm import TARGETS, _alarms
from shared import ops_alerts

API: Final = 'voc-analytics-api-123456789012-us-east-1'
ENV: Final = {**TARGETS, 'OPS_ALERTS_API_NAME': API}
SLUG: Final = 'api-4xx-rate'


def test_no_alarm_without_the_api():
    assert SLUG not in _alarms(TARGETS)
    assert SLUG not in _alarms({**TARGETS, 'OPS_ALERTS_API_STAGE': 'v1'})


def test_exactly_one_alarm_on_the_apis_refused_share_of_its_requests():
    targets = ops_alerts.load_targets(ENV)
    assert targets is not None
    names = [alarm['AlarmName'] for alarm in ops_alerts.alarm_definitions(targets)]
    assert names.count(f"{TARGETS['OPS_ALERTS_ALARM_PREFIX']}-{SLUG}") == 1
    alarm = _alarms(ENV)[SLUG]
    stats = {metric['Id']: metric['MetricStat'] for metric in alarm['Metrics'] if 'MetricStat' in metric}
    dimensions = [{'Name': 'ApiName', 'Value': API}]
    assert {name: (stat['Metric']['Namespace'], stat['Metric']['MetricName'], stat['Metric']['Dimensions'],
                   stat['Stat'], stat['Period']) for name, stat in stats.items()} == {
        'refused': ('AWS/ApiGateway', '4XXError', dimensions, 'Sum', ops_alerts.PERIOD_SECONDS),
        'requests': ('AWS/ApiGateway', 'Count', dimensions, 'Sum', ops_alerts.PERIOD_SECONDS)}
    floor = ops_alerts.API_4XX_MIN_REQUESTS
    assert alarm['Metrics'][-1] == {'Id': 'rate', 'Label': '4XX share of requests (%)', 'ReturnData': True,
                                    'Expression': f'IF(requests >= {floor}, 100 * refused / requests, 0)'}
    assert (alarm['Threshold'], alarm['EvaluationPeriods'], alarm['DatapointsToAlarm'], alarm['TreatMissingData']) == (
        ops_alerts.API_4XX_RATE_THRESHOLD_PERCENT, 1, 1, 'notBreaching')


def test_it_says_a_throttle_is_one_cause_and_where_to_look():
    description = _alarms(ENV)[SLUG]['AlarmDescription']
    assert '429' in description
    assert 'API access log' in description
    assert 'lib/stacks/api-gateway.ts' in description


def test_the_alarm_bills_its_two_metrics():
    assert ops_alerts.billed_metric_count([_alarms(ENV)[SLUG]]) == 2
