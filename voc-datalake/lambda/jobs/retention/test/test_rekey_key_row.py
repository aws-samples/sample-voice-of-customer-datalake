"""voc-retention: an erasure's re-key secret lives in a row of its own, keyed by the erasure's stable id, for at most 30
days past its last use (7.538.00; jobs/retention/runs.py ``take_rekey_key``,
``spend_rekey_key``; TENETS.md D5).

7.535.00 kept the secret (``rekey_key``, the key of every +1 the job re-keys: boards.py ``erasure_key_id``) on the job
row and dropped it with every write that ended the job, so a restart, a new job, could never key alike, and a job left
unfinished kept it for good beside its ``value_hash``. Now:

- each claim takes the secret from ``{job partition, REKEY#<erasure_id>}``: the first makes it (32 random bytes, hex)
  when none is live and marks the job row (``erasure_secret_taken``), and every claim pushes the row's ``ttl`` 30 days on; the row
  holds the secret and its ``ttl`` only, the job row none;
- a restart (api/settings_handler.py: the same ``erasure_id``) takes the same secret, so it re-keys alike;
- a job that took its secret and finds the row gone (voc-aggregates' TTL took it: 30 days unused) fails by name
  (``RekeyKeyGone``), never keying under a new one;
- a completed job removes the secret at once (the row is left with a ``ttl`` already past, for the TTL to remove: no
  DeleteItem on the job partitions, which hold the erasure job rows D5 keeps); a failed one keeps it for a restart;
- a job row from 7.535.00 that holds its own ``rekey_key`` seeds the row with it, so a job under way across the deploy
  keys alike;
- neither the job's view nor a workspace's export ever reads the row.

In moto, through runs.py and the handler.
"""
from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any, Final

import pytest

from jobs.retention import boards, handler, runs
from jobs.retention.test.settings_api import settings_handler
from shared.digests import sha256_hex
from shared.ws_repo import WorkspaceScope

JOB_ID: Final = 'er_0123456789ab'
RESTART_ID: Final = 'er_0123456789ff'
WS: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
NOW: Final = datetime(2026, 12, 10, 9, 0, tzinfo=UTC)
LATER: Final = NOW + timedelta(days=3)


def _partition(scope: WorkspaceScope | None) -> str:
    return 'JOB#erasure' if scope is None else f'WS#{scope.ws}#JOB#erasure'


def _job(aws: dict[str, Any], job_id: str = JOB_ID, scope: WorkspaceScope | None = None, **extra: Any) -> dict:
    item = {'pk': _partition(scope), 'sk': job_id, 'job_id': job_id, 'status': 'queued', 'field': 'author',
            'value_hash': sha256_hex('Jane'), 'legal_basis': 'GDPR art. 17', 'erasure_id': JOB_ID, **extra}
    if scope is not None:
        item['workspace_id'] = scope.ws
    aws['aggregates'].put_item(Item=item)
    claimed = runs.claim_erasure_job(aws['aggregates'], job_id, scope)
    assert claimed is not None
    return claimed


def _key_row(aws: dict[str, Any], scope: WorkspaceScope | None = None, erasure_id: str = JOB_ID) -> dict[str, Any]:
    """The erasure's key row, or {} when there is none."""
    return aws['aggregates'].get_item(Key={'pk': _partition(scope), 'sk': f'REKEY#{erasure_id}'}).get('Item') or {}


def _claimed(aws: dict[str, Any], scope: WorkspaceScope | None = None, job_id: str = JOB_ID) -> dict[str, Any]:
    """The job claimed again (a later invocation's claim)."""
    job = runs.claim_erasure_job(aws['aggregates'], job_id, scope)
    assert job is not None
    return job


def _job_row(aws: dict[str, Any], job_id: str = JOB_ID, scope: WorkspaceScope | None = None) -> dict:
    return aws['aggregates'].get_item(Key={'pk': _partition(scope), 'sk': job_id})['Item']


def _ttl(at: datetime) -> int:
    return int((at + timedelta(days=30)).timestamp())


@pytest.mark.parametrize('scope', [None, WorkspaceScope(WS)], ids=['deployment', 'workspace'])
class TestTheKeyRow:
    def test_the_first_claim_makes_it_and_the_job_row_holds_no_secret(self, aws, scope):
        job = _job(aws, scope=scope)

        secret = runs.take_rekey_key(aws['aggregates'], scope, job, NOW)

        assert len(bytes.fromhex(secret)) == 32
        assert _key_row(aws, scope) == {'pk': _partition(scope), 'sk': f'REKEY#{JOB_ID}', 'rekey_key': secret,
                                        'ttl': _ttl(NOW)}
        row = _job_row(aws, scope=scope)
        assert 'rekey_key' not in row
        assert row['erasure_secret_taken'] is True

    def test_each_claim_takes_the_same_secret_and_pushes_the_ttl_on(self, aws, scope):
        first = runs.take_rekey_key(aws['aggregates'], scope, _job(aws, scope=scope), NOW)

        again = runs.take_rekey_key(aws['aggregates'], scope, _claimed(aws, scope), LATER)

        assert again == first
        assert _key_row(aws, scope)['ttl'] == _ttl(LATER)

    def test_a_restart_takes_the_failed_jobs_secret_and_keys_alike(self, aws, scope):
        first = runs.take_rekey_key(aws['aggregates'], scope, _job(aws, scope=scope), NOW)
        assert runs.finish_erasure_job(aws['aggregates'], {**_run_of(JOB_ID, scope)}, 'failed', 'Run failed (X)')

        restart = runs.take_rekey_key(aws['aggregates'], scope, _job(aws, RESTART_ID, scope), LATER)

        assert restart == first
        keys = [boards.erasure_key_id({runs.REKEY_KEY_FIELD: secret}) for secret in (first, restart)]
        assert keys[0] == keys[1]

    def test_a_job_whose_row_the_ttl_took_fails_by_name(self, aws, scope):
        runs.take_rekey_key(aws['aggregates'], scope, _job(aws, scope=scope), NOW)
        aws['aggregates'].delete_item(Key={'pk': _partition(scope), 'sk': f'REKEY#{JOB_ID}'})   # (the TTL's delete)

        with pytest.raises(runs.RekeyKeyGone):
            runs.take_rekey_key(aws['aggregates'], scope, _claimed(aws, scope), LATER)

        assert _key_row(aws, scope) == {}   # (never one made again under a new secret)

    def test_a_secret_past_its_ttl_is_gone_though_not_yet_swept(self, aws, scope):
        first = runs.take_rekey_key(aws['aggregates'], scope, _job(aws, scope=scope), NOW)
        past = NOW + timedelta(days=31)

        with pytest.raises(runs.RekeyKeyGone):
            runs.take_rekey_key(aws['aggregates'], scope, _claimed(aws, scope), past)
        restart = runs.take_rekey_key(aws['aggregates'], scope, _job(aws, RESTART_ID, scope), past)

        assert restart != first   # (a restart past the 30 days gets a secret of its own)
        assert _key_row(aws, scope)['ttl'] == _ttl(past)

    def test_a_completed_job_removes_the_secret_at_once(self, aws, scope):
        runs.take_rekey_key(aws['aggregates'], scope, _job(aws, scope=scope), NOW)

        runs.spend_rekey_key(aws['aggregates'], _run_of(JOB_ID, scope), LATER)

        assert _key_row(aws, scope) == {'pk': _partition(scope), 'sk': f'REKEY#{JOB_ID}',
                                        'ttl': int(LATER.timestamp())}


def _run_of(job_id: str, scope: WorkspaceScope | None) -> dict[str, Any]:
    run = {'job_id': job_id, 'erasure_id': JOB_ID, 'deleted_items': 0, 'deleted_objects': 0, 'deleted_radar_items': 0,
           'artifacts_marked': 0, 'erased_sources': [], 'review_files': [], 'review_files_more': False}
    if scope is not None:
        run['workspace_id'] = scope.ws
    return run


def test_two_first_claims_at_once_take_one_secret(aws, monkeypatch):
    """A duplicated first delivery: the second claim reads no live secret, then finds the first's put meanwhile, and
    takes that one, never putting its own over it."""
    first = runs.take_rekey_key(aws['aggregates'], None, _job(aws), NOW)
    real = runs._live_secret
    reads: list[int] = []

    def raced(*args: Any) -> str | None:
        reads.append(1)
        return None if len(reads) == 1 else real(*args)   # (its first read came before the first claim's put)

    monkeypatch.setattr(runs, '_live_secret', raced)
    second = runs.take_rekey_key(aws['aggregates'], None, _job(aws, RESTART_ID), NOW)

    assert second == first
    assert _key_row(aws)['rekey_key'] == first


def test_a_secret_that_goes_between_the_put_and_the_read_fails_by_name(aws, monkeypatch):
    """The conditional put missed (a live secret stood) and the read after it finds none live (it expired in
    between): the job fails by name, never putting one over it."""
    first = runs.take_rekey_key(aws['aggregates'], None, _job(aws), NOW)
    monkeypatch.setattr(runs, '_live_secret', lambda *_args: None)

    with pytest.raises(runs.RekeyKeyGone):
        runs.take_rekey_key(aws['aggregates'], None, _job(aws, RESTART_ID), NOW)

    assert _key_row(aws)['rekey_key'] == first


def test_spending_a_missing_row_makes_none(aws):
    runs.spend_rekey_key(aws['aggregates'], _run_of(JOB_ID, None), NOW)

    assert _key_row(aws) == {}


def test_a_job_row_from_7_535_00_seeds_the_row_with_its_own_secret(aws):
    legacy = 'ab' * 32
    job = _job(aws, rekey_key=legacy)

    assert runs.take_rekey_key(aws['aggregates'], None, job, NOW) == legacy
    assert _key_row(aws)['rekey_key'] == legacy


def test_a_row_without_an_erasure_id_keys_by_its_own_job_id(aws):
    aws['aggregates'].put_item(Item={'pk': 'JOB#erasure', 'sk': RESTART_ID, 'job_id': RESTART_ID, 'status': 'queued'})
    job = runs.claim_erasure_job(aws['aggregates'], RESTART_ID)
    assert job is not None

    runs.take_rekey_key(aws['aggregates'], None, job, NOW)

    assert _key_row(aws, erasure_id=RESTART_ID) != {}


class TestThroughTheHandler:
    def _erase(self, aws: dict[str, Any], worker_context: Any) -> dict:
        aws['aggregates'].put_item(Item={'pk': 'JOB#erasure', 'sk': JOB_ID, 'job_id': JOB_ID, 'status': 'queued',
                                         'field': 'email', 'value_hash': sha256_hex('dana@example.com'),
                                         'legal_basis': 'GDPR art. 17', 'erasure_id': JOB_ID})
        return handler.handle_event({'mode': 'erase', 'job_id': JOB_ID, 'value': 'dana@example.com'}, worker_context)

    def test_a_completed_erasure_leaves_no_secret_anywhere(self, aws, worker_context):
        result = self._erase(aws, worker_context)

        assert result['status'] == 'completed'
        row = _key_row(aws)
        assert set(row) == {'pk', 'sk', 'ttl'}   # (its secret removed, the rest left to the TTL)
        assert row['ttl'] <= int(datetime.now(UTC).timestamp())
        assert 'rekey_key' not in _job_row(aws)

    def test_a_resumed_job_whose_secret_the_ttl_took_fails_by_name(self, aws, worker_context):
        aws['aggregates'].put_item(Item={'pk': 'JOB#erasure', 'sk': JOB_ID, 'job_id': JOB_ID, 'status': 'running',
                                         'field': 'email', 'value_hash': sha256_hex('dana@example.com'),
                                         'legal_basis': 'GDPR art. 17', 'erasure_id': JOB_ID,
                                         'erasure_secret_taken': True})

        handler.handle_event({'mode': 'erase', 'job_id': JOB_ID, 'value': 'dana@example.com'}, worker_context)

        row = _job_row(aws)
        assert (row['status'], row['error']) == ('failed', 'Run failed (RekeyKeyGone)')
        assert _key_row(aws) == {}


def test_the_view_and_the_export_never_read_the_row(aws):
    from jobs.workspace_export import entities

    job = _job(aws, scope=WorkspaceScope(WS))
    runs.take_rekey_key(aws['aggregates'], WorkspaceScope(WS), job, NOW)

    view = settings_handler().erasure_job_view(_job_row(aws, scope=WorkspaceScope(WS)))
    _, condition, values = entities._erasure_jobs(WorkspaceScope(WS))

    assert {'rekey_key', 'erasure_secret_taken'} & set(view) == set()
    assert condition == 'begins_with(#sk, :prefix)'
    assert not 'REKEY#'.startswith(values[':prefix'])
