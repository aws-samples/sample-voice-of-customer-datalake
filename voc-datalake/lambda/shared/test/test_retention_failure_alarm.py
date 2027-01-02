"""(8.00.00, G119) A retention run that died alarms, and its failure record is counted, never shown.

A retention run killed by its timeout, an out-of-memory or a kill prints nothing (the worker's ``RetentionRunFailed``
line never runs), and an event Lambda drops never runs at all. So alerting's ``retention-runs`` alarm (shared/
ops_alerts.py) also sums the worker's own ``AWS/Lambda`` ``Errors`` and ``AsyncEventsDropped`` once CDK names its
function (``OPS_ALERTS_RETENTION_FUNCTION``), and the worker's on-failure record queue (``retention-failures``,
lib/stacks/retention-invoke.ts) is watched like every failure queue. Its records hold an erasure's event, which
carries the erased value, so ``GET /logs/system/queues`` never receives from it: it is counted only.
"""
from __future__ import annotations

import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Final

from shared import ops_alerts
from shared.system_queues import failure_queues
from shared.test.test_system_diagnostics import FakeCloudWatch, FakeSqs

DEPLOYMENT: Final = 'voc-aggregates-123456789012-us-east-1'
FUNCTION: Final = 'voc-retention-123456789012-us-east-1'
BASE: Final = {'OPS_ALERTS_TOPIC_ARN': 'arn:aws:sns:us-east-1:123456789012:voc-ops-alarms',
               'OPS_ALERTS_ALARM_PREFIX': 'voc-alerts-123456789012-us-east-1', 'AGGREGATES_TABLE': DEPLOYMENT,
               'OPS_ALERTS_RETENTION_SERVICE': 'voc-retention'}
DLQ_ALARMS: Final = Path(__file__).resolve().parents[3] / 'lib' / 'stacks' / 'dlq-alarms.ts'
RETENTION_INVOKE: Final = Path(__file__).resolve().parents[3] / 'lib' / 'stacks' / 'retention-invoke.ts'


def _retention_alarm(**env: str) -> dict[str, Any]:
    targets = ops_alerts.load_targets({**BASE, **env})
    assert targets is not None
    prefix = f"{BASE['OPS_ALERTS_ALARM_PREFIX']}-"
    return {alarm['AlarmName'].removeprefix(prefix): alarm for alarm in ops_alerts.alarm_definitions(targets)}[
        'retention-runs']


def _stats(alarm: dict[str, Any]) -> list[tuple[str, str, list[dict[str, str]]]]:
    return [(stat['Namespace'], stat['MetricName'], stat['Dimensions'])
            for stat in (metric['MetricStat']['Metric'] for metric in alarm['Metrics'] if 'MetricStat' in metric)]


def test_with_the_function_named_the_alarm_also_sums_its_lambda_errors_and_dropped_events():
    alarm = _retention_alarm(OPS_ALERTS_RETENTION_FUNCTION=FUNCTION)
    service = [{'Name': 'Deployment', 'Value': DEPLOYMENT}, {'Name': 'service', 'Value': 'voc-retention'}]
    function = [{'Name': 'FunctionName', 'Value': FUNCTION}]
    # The worker's own lines (with G97's skipped unscoped rows), then G119's Lambda metrics.
    assert _stats(alarm) == [('VoC', 'RetentionRunFailed', service), ('VoC', 'RetentionLineageOwed', service),
                             ('VoC', 'RetentionUnscopedRowsSkipped', service),
                             ('AWS/Lambda', 'Errors', function), ('AWS/Lambda', 'AsyncEventsDropped', function)]
    assert alarm['Metrics'][-1]['Expression'] == 'SUM([m0,m1,m2,m3,m4])'
    assert {metric['MetricStat']['Stat'] for metric in alarm['Metrics'] if 'MetricStat' in metric} == {'Sum'}
    assert (alarm['Threshold'], alarm['EvaluationPeriods'], alarm['TreatMissingData']) == (0, 1, 'notBreaching')
    assert ops_alerts.billed_metric_count([alarm]) == 5
    assert len(alarm['AlarmDescription']) <= 1024


def test_without_the_function_named_it_reads_the_worker_s_own_lines_alone():
    alarm = _retention_alarm()
    assert [metric for _namespace, metric, _dimensions in _stats(alarm)] == [
        'RetentionRunFailed', 'RetentionLineageOwed', 'RetentionUnscopedRowsSkipped']
    assert ops_alerts.billed_metric_count([alarm]) == 3


def test_the_counted_only_queues_are_lockstepped_with_the_stack():
    """lib/stacks/dlq-alarms.ts ``COUNTED_ONLY_QUEUE_SLUGS`` names the slug retention-invoke.ts exports."""
    slug = re.search(r"RETENTION_FAILURES_SLUG = '([a-z-]+)'", RETENTION_INVOKE.read_text(encoding='utf-8'))
    assert slug is not None
    assert frozenset({slug.group(1)}) == ops_alerts.COUNTED_ONLY_QUEUES
    listed = re.search(r'COUNTED_ONLY_QUEUE_SLUGS: readonly string\[\] = \[([^\]]*)\]',
                       DLQ_ALARMS.read_text(encoding='utf-8'))
    assert listed is not None
    assert listed.group(1).strip() == 'RETENTION_FAILURES_SLUG'


def test_the_failure_record_is_counted_never_received(monkeypatch):
    monkeypatch.setenv('OPS_ALERTS_TOPIC_ARN', BASE['OPS_ALERTS_TOPIC_ARN'])
    monkeypatch.setenv('OPS_ALERTS_ALARM_PREFIX', BASE['OPS_ALERTS_ALARM_PREFIX'])
    monkeypatch.setenv('OPS_ALERTS_QUEUES', 'retention-failures=voc-retention-failures-1,processing-dlq=voc-processing-1')
    erased = '{"requestPayload": {"mode": "erase", "value": "jane.doe@example.com"}}'
    sqs = FakeSqs({'voc-retention-failures-1': 2, 'voc-processing-1': 1}, bodies=[erased])
    cloudwatch = FakeCloudWatch()
    queues = failure_queues(sqs, cloudwatch, now=datetime(2027, 1, 15, 9, 0, tzinfo=UTC))['queues']
    record, dlq = queues
    assert (record['name'], record['messages'], record['sample'], record['withheld']) == (
        'retention-failures', 2, [], 2)
    assert record['oldest_age_seconds'] == 4321   # CloudWatch's age: no message is received
    assert [call['QueueUrl'] for call in sqs.received] == ['https://sqs/voc-processing-1']
    assert dlq['messages'] == 1
    assert 'jane.doe@example.com' not in str(record)
