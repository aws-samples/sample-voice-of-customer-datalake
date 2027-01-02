"""voc-retention's ``engineering_transcripts`` mode: the engineering agents' transcripts expire after their lifetime,
each delete recorded first (8.00.00, G124; the owner's answer of 2026-12-27: 365 days by default,
``-c engineeringTranscriptDays``; TENETS.md D5; jobs/retention/engineering_transcripts.py).

Before 8.00.00 nothing in voc-eng-workspace expired. In moto (voc-eng-workspace versioned, voc-engineering, the runs
written by the runtime's own store), the clock moved past the lifetime:

- an ended run's transcripts lose every version and delete marker, its other objects (a finding, its manifest) stay,
  and an ``AUDIT#delete`` row (the scope, the run, how many versions) is written before the delete;
- a run under way keeps its transcripts and is visited again the next day, once it has ended;
- a transcript younger than its lifetime is kept, its run visited again until it is past it;
- the walk hands over its cursor (as JSON) and finishes where it stopped;
- a record that cannot be written deletes nothing;
- the lifetime: 365 days unset, a whole number of days from 1 to 36,500 else, anything else refused.
"""
from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from datetime import UTC, datetime, timedelta
from typing import Any, Final
from unittest.mock import patch

import pytest
from boto3.dynamodb.conditions import Key

from engineering.runtime import runs as engineering_runs
from jobs.retention import engineering_transcripts
from jobs.retention.test import test_engineering_erasure as erasure
from jobs.retention.test.test_engineering_actor_erasure import NOVEMBER, RUN_ENDED, RUN_LIVE
from shared.delete_audit import AUDIT_PK

engineering = erasure.engineering   # (voc-engineering, voc-agents and the user pool: the fixture)

SHA: Final = 'a' * 40
SUB: Final = 'b6a3e0c2-4f1d-4b8e-9c2a-7d5e1f0a3b9c'
#: Past the default lifetime of every object the test writes now.
LATER: Final = datetime.now(UTC) + timedelta(days=400)


def _key(run_id: str, kind: str, name: str) -> str:
    return f'ws/default/runs/{run_id}/agent-1/commits/{SHA}/{kind}/attempt-1/{name}'


def _objects(eng: Mapping[str, Any], run_id: str) -> dict[str, str]:
    """A run's transcripts (one with two versions and a delete marker), a finding and its manifest: their keys."""
    s3, bucket = erasure.walk_objects().s3, eng['bucket']
    keys = {'chunk': _key(run_id, '_transcripts', '0000.jsonl'), 'second': _key(run_id, '_transcripts', '0001.jsonl'),
            'finding': f'ws/default/runs/{run_id}/agent-1/commits/{SHA}/pkg/attempt-1/shard-0.jsonl',
            'manifest': f'ws/default/runs/{run_id}/_manifest/v0001.json'}
    for key in keys.values():
        s3.put_object(Bucket=bucket, Key=key, Body=b'{"kind":"message"}')
    s3.put_object(Bucket=bucket, Key=keys['chunk'], Body=b'{"kind":"end"}')
    s3.delete_object(Bucket=bucket, Key=keys['second'])
    return keys


def _versions(eng: Mapping[str, Any], key: str) -> int:
    page = erasure.walk_objects().s3.list_object_versions(Bucket=eng['bucket'], Prefix=key)
    return len(page.get('Versions') or []) + len(page.get('DeleteMarkers') or [])


def _started(eng: Mapping[str, Any], run_id: str) -> engineering_runs.RunStore:
    store = engineering_runs.RunStore(eng['engineering'])
    store.start(run_id, caps=engineering_runs.RunCaps(max_tasks=5), now=NOVEMBER, goal='Fix the export', actor=SUB)
    return store


def _expire(aws: Mapping[str, Any], eng: Mapping[str, Any], *, clock: datetime = LATER, days: int = 365,
            time_left: Callable[[], bool] = lambda: True, event: Mapping[str, Any] | None = None,
            reinvoke: Callable[[dict[str, Any]], None] | None = None) -> dict[str, Any]:
    tables = {'engineering': eng['engineering'], 'aggregates': aws['aggregates']}
    return engineering_transcripts.handle(dict(event or {'mode': engineering_transcripts.MODE}), tables,
                                          erasure.walk_objects().s3, eng['bucket'], days, time_left,
                                          reinvoke or (lambda _payload: None), lambda: clock)


def _records(eng: Mapping[str, Any]) -> list[dict[str, Any]]:
    return eng['engineering'].query(KeyConditionExpression=Key('pk').eq(AUDIT_PK))['Items']


def _state(aws: Mapping[str, Any]) -> dict[str, Any]:
    return aws['aggregates'].get_item(Key={'pk': 'JOB#retention', 'sk': 'TRANSCRIPTS#default'},
                                      ConsistentRead=True).get('Item') or {}


class TestAnEndedRun:
    def test_its_transcripts_go_every_version_recorded_first_and_nothing_else(self, aws, engineering):
        _started(engineering, RUN_ENDED).end(RUN_ENDED, 'done', now=NOVEMBER + 300, actor=SUB)
        keys = _objects(engineering, RUN_ENDED)

        outcome = _expire(aws, engineering)

        assert outcome == {'status': 'completed', 'versions': 3}
        assert (_versions(engineering, keys['chunk']), _versions(engineering, keys['second'])) == (0, 0)
        assert (_versions(engineering, keys['finding']), _versions(engineering, keys['manifest'])) == (1, 1)
        [record] = _records(engineering)
        assert (record['kind'], record['target'], record['count']) == (
            'engineering_transcripts', {'scope': 'default', 'run_id': RUN_ENDED}, 3)
        assert record['actor'] == {'sub': 'voc-retention', 'kind': 'system'}
        state = _state(aws)
        assert (state['through'].endswith(RUN_ENDED), state['pending']) == (True, [])

    def test_a_record_that_cannot_be_written_deletes_nothing(self, aws, engineering):
        _started(engineering, RUN_ENDED).end(RUN_ENDED, 'done', now=NOVEMBER + 300, actor=SUB)
        keys = _objects(engineering, RUN_ENDED)

        with patch.object(engineering_transcripts, 'record_delete_first', side_effect=RuntimeError('no record')), \
                pytest.raises(RuntimeError, match='no record'):
            _expire(aws, engineering)

        assert _versions(engineering, keys['chunk']) == 2


class TestARunVisitedAgain:
    def test_one_under_way_keeps_them_until_it_has_ended(self, aws, engineering):
        store = _started(engineering, RUN_LIVE)
        keys = _objects(engineering, RUN_LIVE)

        _expire(aws, engineering)

        assert _versions(engineering, keys['chunk']) == 2
        assert _state(aws)['pending'] == [f'RUN#2026-11-21T09:00:00Z#{RUN_LIVE}']

        store.end(RUN_LIVE, 'done', now=NOVEMBER + 600, actor=SUB)
        _expire(aws, engineering, clock=LATER + timedelta(days=1))

        assert _versions(engineering, keys['chunk']) == 0
        assert _state(aws)['pending'] == []

    def test_a_young_transcript_is_kept_until_it_is_past_its_lifetime(self, aws, engineering):
        _started(engineering, RUN_ENDED).end(RUN_ENDED, 'done', now=NOVEMBER + 300, actor=SUB)
        keys = _objects(engineering, RUN_ENDED)
        now = datetime.now(UTC)

        _expire(aws, engineering, clock=now, days=1)

        assert _versions(engineering, keys['chunk']) == 2
        assert _state(aws)['pending'] == [f'RUN#2026-11-21T09:00:00Z#{RUN_ENDED}']

        _expire(aws, engineering, clock=now + timedelta(days=3), days=1)

        assert _versions(engineering, keys['chunk']) == 0
        assert _state(aws)['pending'] == []


def test_a_hand_over_carries_the_cursor_and_finishes(aws, engineering):
    _started(engineering, RUN_ENDED).end(RUN_ENDED, 'done', now=NOVEMBER + 300, actor=SUB)
    keys = _objects(engineering, RUN_ENDED)
    handed: list[dict[str, Any]] = []
    steps: list[int] = []

    def one_step() -> bool:
        steps.append(1)
        return len(steps) % 2 == 1   # (one step an invocation)

    event: dict[str, Any] = {'mode': engineering_transcripts.MODE}
    outcome: dict[str, Any] = {'status': 'not_run'}
    for _invocation in range(200):
        outcome = _expire(aws, engineering, time_left=one_step, event=event, reinvoke=handed.append)
        if outcome['status'] != 'handed_over':
            break
        event = json.loads(json.dumps(handed[-1]))

    assert outcome['status'] == 'completed'
    assert len(handed) > 2
    assert handed[-1]['generation'] == len(handed)
    assert _versions(engineering, keys['chunk']) == 0


@pytest.mark.parametrize(('environ', 'days'), [({}, 365), ({'ENGINEERING_TRANSCRIPT_DAYS': '30'}, 30),
                                               ({'ENGINEERING_TRANSCRIPT_DAYS': '36500'}, 36_500)])
def test_the_lifetime(environ, days):
    assert engineering_transcripts.lifetime_days(environ) == days


@pytest.mark.parametrize('raw', ['0', '-1', '1.5', 'a year', '36501'])
def test_a_lifetime_that_is_no_whole_number_of_days_is_refused(raw):
    with pytest.raises(ValueError, match='whole number of days'):
        engineering_transcripts.lifetime_days({'ENGINEERING_TRANSCRIPT_DAYS': raw})


def test_a_carried_part_of_the_wrong_shape_fails(aws, engineering):
    event = {'mode': engineering_transcripts.MODE, 'cursor': {'position': {'scope': 0}, 'part': {'pending': 'x'}}}
    with pytest.raises(ValueError, match='engineering transcripts walk'):
        _expire(aws, engineering, event=event)
