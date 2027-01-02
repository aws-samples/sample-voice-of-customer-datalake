"""shared/ops_alerts.py's alarm on the daily aggregates reconciliation's mismatches (8.00.00, G134): created at runtime,
as every alert, once an admin turns alerting on (no alarm, no cost, before), on ``AggregatesMismatch`` by the check's
service, the metric shared/aggregates_check.py ``emit_mismatches`` prints every run (0 included)."""
from __future__ import annotations

import json
from typing import Final

import pytest

from jobs.aggregates_check import handler
from jobs.workspace_delete.test.test_needs_operator_alarm import TARGETS, _alarms
from shared import aggregates_check, ops_alerts

SLUG: Final = 'aggregates-mismatch'
SERVICE: Final = 'voc-aggregates-check'


def test_no_alarm_unless_cdk_names_the_check():
    assert SLUG not in _alarms(TARGETS)


def test_one_alarm_on_any_mismatch_by_the_checks_service():
    alarm = _alarms({**TARGETS, 'OPS_ALERTS_AGGREGATES_CHECK_SERVICE': SERVICE})[SLUG]
    # 8.00.00 review (metrics-feedback-06): this deployment's alone, never another's of the same service name
    assert (alarm['Namespace'], alarm['MetricName'], alarm['Dimensions']) == (
        'VoC', 'AggregatesMismatch', [{'Name': 'Deployment', 'Value': ops_alerts.deployment_of(TARGETS)},
                                      {'Name': 'service', 'Value': SERVICE}])
    assert (alarm['Statistic'], alarm['Threshold'], alarm['ComparisonOperator'], alarm['TreatMissingData']) == (
        'Sum', 0, 'GreaterThanThreshold', 'notBreaching')
    assert 'rebuild_aggregates.py' in alarm['AlarmDescription']
    assert 'replay_stream_failures.py' in alarm['AlarmDescription']
    assert ops_alerts.billed_metric_count([alarm]) == 1


def test_the_check_prints_the_metric_the_alarm_reads(capsys: pytest.CaptureFixture[str]):
    assert handler.SERVICE == SERVICE
    aggregates_check.emit_mismatches(SERVICE, 3)
    line = json.loads(capsys.readouterr().out.strip())
    assert line['service'] == SERVICE
    assert line['Deployment'] == ops_alerts.deployment_of()
    assert line['AggregatesMismatch'] == 3
    metric = line['_aws']['CloudWatchMetrics'][0]
    assert (metric['Namespace'], metric['Dimensions'], metric['Metrics']) == (
        'VoC', [['Deployment', 'service']], [{'Name': 'AggregatesMismatch', 'Unit': 'Count'}])
