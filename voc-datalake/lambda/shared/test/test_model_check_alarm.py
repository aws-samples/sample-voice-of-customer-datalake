"""The alarms on the model check's refusals (the TEN-1 ruling; shared/ops_alerts.py), created at run
time like every alert once an administrator turns alerting on (or saves it again), never at deploy. A refused call
means no model of a surface's walk passes the check: jobs and runs that call a model fail, and new feedback is
counted and asked of Bedrock anyway, until it reads right, so any refusal in a 5-minute period alarms. The count (shared/model_config.py ``count_model_check``) is by ``Deployment`` (the aggregates table's name)
and ``Surface``; each deployment's alarms sum its own over every surface a call can name, the one list in code
(``SURFACE_DEFAULTS``), at most ten metrics an alarm. A quiet deployment writes no data point, and missing data is
not breaching."""
from __future__ import annotations

import json
from typing import Any

import pytest

from shared import model_config, ops_alerts

TOPIC = 'arn:aws:sns:eu-west-1:210987654321:voc-ops-alarms-b'
#: Deployment b's: its aggregates table names it (shared/model_pick.py ``deployment_of``, ruling F1).
BASE = {'OPS_ALERTS_ALARM_PREFIX': 'voc-alerts-b', 'OPS_ALERTS_TOPIC_ARN': TOPIC, 'AGGREGATES_TABLE': 'voc-aggregates-b'}


def _refusal_alarms(env: dict[str, str] = BASE) -> list[dict[str, Any]]:
    found = ops_alerts.load_targets(env)
    if found is None:
        pytest.fail('alerting is not configured')
    return [alarm for alarm in ops_alerts.alarm_definitions(found) if '-model-refused' in alarm['AlarmName']]


def _dimensions(alarm: dict[str, Any]) -> list[dict[str, str]]:
    return [{d['Name']: d['Value'] for d in metric['MetricStat']['Metric']['Dimensions']} for metric in alarm['Metrics']
            if 'MetricStat' in metric]


def _surfaces(alarm: dict[str, Any]) -> list[str]:
    return [dimensions['Surface'] for dimensions in _dimensions(alarm)]


def test_the_refusal_alarms_cover_every_surface_once_at_most_ten_an_alarm() -> None:
    covered = [surface for alarm in _refusal_alarms() for surface in _surfaces(alarm)]
    assert sorted(covered) == sorted(model_config.SURFACE_DEFAULTS)
    assert all(len(_surfaces(alarm)) <= ops_alerts.MAX_METRICS_PER_ALARM for alarm in _refusal_alarms())


def test_a_surface_added_to_the_list_is_covered_by_an_alarm(monkeypatch) -> None:
    monkeypatch.setitem(model_config.SURFACE_DEFAULTS, 'a_new_surface', 'global.anthropic.claude-haiku-5-5')
    assert 'a_new_surface' in [surface for alarm in _refusal_alarms() for surface in _surfaces(alarm)]


def test_each_sums_the_refusals_by_surface_above_zero_to_the_alerting_topic_missing_data_not_breaching() -> None:
    for alarm in _refusal_alarms():
        stats = [metric['MetricStat'] for metric in alarm['Metrics'] if 'MetricStat' in metric]
        assert {(stat['Metric']['Namespace'], stat['Metric']['MetricName'], stat['Period'], stat['Stat'])
                for stat in stats} == {('VoC', model_config.MODEL_REFUSED_METRIC, 300, 'Sum')}
        assert {tuple(d['Name'] for d in stat['Metric']['Dimensions']) for stat in stats} == {('Deployment', 'Surface')}
        assert alarm['Metrics'][-1]['Expression'].startswith('SUM([')
        assert (alarm['Threshold'], alarm['ComparisonOperator'], alarm['EvaluationPeriods'],
                alarm['DatapointsToAlarm'], alarm['TreatMissingData'], alarm['AlarmActions']) == (
            0, 'GreaterThanThreshold', 1, 1, 'notBreaching', [TOPIC])
    assert [alarm['AlarmName'] for alarm in _refusal_alarms()] == ['voc-alerts-b-model-refused',
                                                                   'voc-alerts-b-model-refused-2']


def test_each_names_only_its_own_deployment() -> None:
    assert {dimensions['Deployment'] for alarm in _refusal_alarms() for dimensions in _dimensions(alarm)} == {
        'voc-aggregates-b'}


def test_a_refusal_in_another_deployment_is_no_data_point_of_this_ones_alarms(monkeypatch, capsys) -> None:
    # (deployment a's refused call, as its EMF line says it: a data point of a's alarm, never of b's)
    monkeypatch.setenv('AGGREGATES_TABLE', 'voc-aggregates-a')
    model_config.count_model_check(model_config.MODEL_REFUSED_METRIC, 'enrichment')
    line = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    point = {name: line[name] for name in line['_aws']['CloudWatchMetrics'][0]['Dimensions'][0]}
    read = {deployment: [d for alarm in _refusal_alarms({**BASE, 'AGGREGATES_TABLE': deployment})
                         for d in _dimensions(alarm)] for deployment in ('voc-aggregates-a', 'voc-aggregates-b')}
    assert (point in read['voc-aggregates-a'], point in read['voc-aggregates-b']) == (True, False)


def test_a_deployment_that_names_no_table_makes_no_refusal_alarm() -> None:
    # (its counts, under "unknown", are no deployment's: no alarm reads them)
    found = ops_alerts.load_targets({key: value for key, value in BASE.items() if key != 'AGGREGATES_TABLE'})
    assert found is not None
    assert [a for a in ops_alerts.alarm_definitions(found) if '-model-refused' in a['AlarmName']] == []
