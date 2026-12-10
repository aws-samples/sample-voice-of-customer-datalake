"""A workspace's export of its erasure jobs carries no hash of an erased value and no re-key secret (7.550.00;
jobs/workspace_export/entities.py ``_DROPPED``): neither ``value_hash`` nor the restart's ``restart_hash``
(api/settings_handler.py ``_restart_hash``), which could confirm a guessed address, nor a 7.535.00 row's ``rekey_key``.
"""
from __future__ import annotations

from jobs.workspace_export import entities


def test_an_erasure_job_row_is_exported_without_its_hashes_or_secret():
    row = {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#JOB#erasure', 'sk': 'er_0123456789ab', 'job_id': 'er_0123456789ab',
           'status': 'completed', 'field': 'email', 'value_hash': 'a' * 64, 'restart_hash': 'b' * 64,
           'rekey_key': 'c' * 64, 'erasure_id': 'er_0123456789ab'}

    shown = entities._shown('erasure_jobs', row)

    assert {'value_hash', 'restart_hash', 'rekey_key'} & set(shown) == set()
    assert (shown['job_id'], shown['erasure_id']) == ('er_0123456789ab', 'er_0123456789ab')
