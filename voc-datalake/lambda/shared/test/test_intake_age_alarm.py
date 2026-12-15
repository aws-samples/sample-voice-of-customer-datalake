"""shared/ops_alerts.py's alarm on mail waiting too long in the email intake queue (7.597.00, the owner's follow-up 3):
created at runtime, as every alert, once an admin turns alerting on, and only with the email inbox (CDK passes the
queue as ``OPS_ALERTS_INTAKE_QUEUE``). It fires when the queue's oldest message is older than
``INTAKE_AGE_THRESHOLD_SECONDS``: a consumer that no longer receives (its mapping disabled or deleted, as M3's manual
hold leaves it if not resumed). SQS leaves out of this metric a message received three times or more, so mail a
spent model budget defers, and mail an intake defers while M3's freeze stands (7.595.00), drops out of it; mail the
intake receives and fails ends in the intake DLQ, whose alarm covers that path.
"""
from __future__ import annotations

from typing import Final

from email_intake import handler
from jobs.workspace_delete.test.test_needs_operator_alarm import TARGETS, _alarms
from shared import ops_alerts

QUEUE: Final = 'voc-email-intake-123456789012-us-east-1'
SLUG: Final = 'email-intake-age'


def test_no_alarm_without_the_inbox():
    assert SLUG not in _alarms(TARGETS)


def test_one_alarm_on_the_intake_queues_oldest_message_over_the_threshold():
    alarm = _alarms({**TARGETS, 'OPS_ALERTS_INTAKE_QUEUE': QUEUE})[SLUG]
    assert (alarm['Namespace'], alarm['MetricName'], alarm['Dimensions']) == (
        'AWS/SQS', 'ApproximateAgeOfOldestMessage', [{'Name': 'QueueName', 'Value': QUEUE}])
    assert (alarm['Statistic'], alarm['Threshold'], alarm['EvaluationPeriods'], alarm['DatapointsToAlarm']) == (
        'Maximum', ops_alerts.INTAKE_AGE_THRESHOLD_SECONDS, 1, 1)
    assert (alarm['ComparisonOperator'], alarm['TreatMissingData']) == ('GreaterThanThreshold', 'notBreaching')
    # It says what may be wrong and what to look at.
    assert 'event source mapping' in alarm['AlarmDescription']
    assert '14 days' in alarm['AlarmDescription']
    assert f'over {ops_alerts.INTAKE_AGE_THRESHOLD_SECONDS // 3600} hours' in alarm['AlarmDescription']


def test_the_threshold_clears_a_days_model_budget_deferral():
    """A deferral waits until the next UTC day (email_intake/handler.py ``seconds_until_tomorrow``, at most a day and
    ``DEFER_UNTIL_MINUTE``): mail that a spent budget held for its day never trips the alarm."""
    assert ops_alerts.INTAKE_AGE_THRESHOLD_SECONDS > 24 * 3600 + handler.DEFER_UNTIL_MINUTE * 60


def test_the_alarm_is_one_billed_metric():
    alarms = _alarms({**TARGETS, 'OPS_ALERTS_INTAKE_QUEUE': QUEUE})
    assert ops_alerts.billed_metric_count([alarms[SLUG]]) == 1
