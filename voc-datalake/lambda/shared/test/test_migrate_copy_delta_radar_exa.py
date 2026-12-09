"""3h-M3, the cut-over's delta for M2's radar-exa step (7.488.00's follow-up; docs/multi-workspace.md, the cut-over's step
2, as 7.487.00 did for the design tools): in M3's delta pass (``Store.delta``) the deployment's Exa key, changed since
M2, is put again over default's copy only while that copy is still the migration's own (its keyed digest one the
migration recorded); a key anything else wrote stops the step by name, and a key the deployment removed stops it too
(``radar_exa_gone``), default's kept: the delta never deletes a credential. Each pass writes its own record, M2's left
as it was. Against moto (KMS, SSM, DynamoDB), through the store's real wiring."""
from __future__ import annotations

import dataclasses
import json
from typing import Any, Final

import boto3
import pytest

from shared.test import test_migrate_copy_radar_exa as exa
from shared.test.migrate_scripts import migrate_copy_script, rows_by_key

FREEZE: Final = '2026-12-08T09:00:00+00:00'
LATER: Final = '2026-12-09T09:00:00+00:00'
ROTATED: Final = 'example_exa_key_4567'
NEWEST: Final = 'example_exa_key_8901'


@pytest.fixture(scope='module')
def script():
    yield from migrate_copy_script()


def _pass(store: Any, delta: str = FREEZE) -> Any:
    return dataclasses.replace(store, delta=delta)


def _deployment_key(value: str | None) -> None:
    """The deployment's key changed (or removed) since M2: moto's parameter, which the store's wiring reads."""
    ssm = boto3.client('ssm', region_name='us-east-1')
    if value is None:
        ssm.delete_parameter(Name=exa.DEPLOYMENT)
    else:
        ssm.put_parameter(Name=exa.DEPLOYMENT, Value=value, Type='SecureString', Overwrite=True)


def _overwrite_default(world, value: dict[str, Any]) -> None:
    """Default's key written by something else since M2 (default already holds the migration's copy)."""
    world.ssm.put_parameter(Name=world.name, Value=json.dumps(value), Type='SecureString', Overwrite=True)


@pytest.fixture
def copied(script):
    """M2's radar-exa step done: default holds the deployment's key, the migration's own copy."""
    for world in exa._world(script, exa.EXA_KEY):
        assert exa._run(script, world.store)['outcome'] == 'radar_exa_copied'
        yield world


def _digest(script, world, key: str) -> str:
    return script.copier.keyed_digest(world.store.migration_key(world.ws, False),
                                      script.copier.canonical({'api_key': key}))


def test_a_key_rotated_since_m2_is_put_again_over_the_migrations_copy(script, copied):
    _deployment_key(ROTATED)
    m2_record = rows_by_key(copied.workspaces)[f'WS#{copied.ws}', 'MIGRATION#radar-exa']

    report = exa._run(script, _pass(copied.store))

    assert (report['status'], report['outcome'], report['copied']) == ('ready', 'radar_exa_copied', True)
    assert exa._default_key(copied) == {'api_key': ROTATED}
    rows = rows_by_key(copied.workspaces)
    assert rows[f'WS#{copied.ws}', 'MIGRATION#radar-exa'] == m2_record  # M2's record as it was
    row = rows[f'WS#{copied.ws}', f'MIGRATION#radar-exa#delta#{FREEZE}']
    assert (row['done'], row['digest']) == (True, _digest(script, copied, ROTATED))
    assert ROTATED not in json.dumps(report, default=str) + json.dumps(row, default=str)


def test_an_unchanged_key_puts_nothing(script, copied):
    before = copied.ssm.get_parameter(Name=copied.name)['Parameter']['Version']

    dry = exa._run(script, _pass(copied.store), apply=False)
    report = exa._run(script, _pass(copied.store))

    assert (dry['status'], dry['would_write']) == ('ready', False)
    assert (report['status'], report['copied']) == ('ready', False)
    assert copied.ssm.get_parameter(Name=copied.name)['Parameter']['Version'] == before


def test_outside_the_delta_m2_still_refuses_a_rotated_key_over_its_own_copy(script, copied):
    """Only M3's delta reads the step's records: an M2 rerun judges default's copy by its value alone, so a key the
    deployment rotated after M2 stops it and default's is kept."""
    _deployment_key(ROTATED)

    for apply in (False, True):
        report = exa._run(script, copied.store, apply=apply)
        assert (report['status'], report.get('reason')) == ('refused', 'radar_exa_differs')
    assert exa._default_key(copied) == {'api_key': exa.EXA_KEY}


def test_in_the_delta_a_default_without_a_key_gets_the_deployments_in_one_put(script, copied):
    copied.ssm.delete_parameter(Name=copied.name)
    _deployment_key(ROTATED)

    report = exa._run(script, _pass(copied.store))

    assert (report['status'], report['copied'], exa._default_key(copied)) == ('ready', True, {'api_key': ROTATED})


def test_the_dry_run_says_the_delta_would_put_and_writes_nothing(script, copied):
    _deployment_key(ROTATED)

    report = exa._run(script, _pass(copied.store), apply=False)

    assert (report['status'], report['outcome'], report['would_write']) == ('ready', 'would_copy_radar_exa', True)
    assert exa._default_key(copied) == {'api_key': exa.EXA_KEY}


def test_a_key_someone_else_wrote_in_default_stops_the_delta_and_is_kept(script, copied):
    """Default's copy no longer has a digest the migration recorded: not its own, never overwritten."""
    _overwrite_default(copied, {'api_key': 'written_in_default_0'})
    _deployment_key(ROTATED)

    for apply in (False, True):
        report = exa._run(script, _pass(copied.store), apply=apply)
        assert (report['status'], report.get('reason')) == ('refused', 'radar_exa_differs')
    assert exa._default_key(copied) == {'api_key': 'written_in_default_0'}


def test_a_key_the_deployment_removed_stops_the_delta_and_is_kept(script, copied):
    """The delta never deletes a credential (as 7.487.00's design tools): the stop names it."""
    _deployment_key(None)

    for apply in (False, True):
        report = exa._run(script, _pass(copied.store), apply=apply)
        assert (report['status'], report.get('reason'), report.get('key_set')) == ('refused', 'radar_exa_gone', False)
    assert exa._default_key(copied) == {'api_key': exa.EXA_KEY}


def test_a_malformed_value_in_default_stops_the_delta_and_is_kept(script, copied):
    _overwrite_default(copied, {'token': 'x'})
    _deployment_key(ROTATED)

    for apply in (False, True):
        assert exa._run(script, _pass(copied.store), apply=apply).get('reason') == 'radar_exa_differs'
    assert exa._default_key(copied) == {'token': 'x'}


def test_a_later_freezes_delta_puts_again_over_an_earlier_deltas_put(script, copied):
    _deployment_key(ROTATED)
    assert exa._run(script, _pass(copied.store))['copied'] is True
    _deployment_key(NEWEST)

    report = exa._run(script, _pass(copied.store, LATER))

    assert (report['status'], report['copied'], exa._default_key(copied)) == ('ready', True, {'api_key': NEWEST})
    row = rows_by_key(copied.workspaces)[f'WS#{copied.ws}', f'MIGRATION#radar-exa#delta#{LATER}']
    assert (row['done'], row['digest']) == (True, _digest(script, copied, NEWEST))


def test_a_key_a_pass_put_before_its_record_failed_is_the_migrations_for_a_later_freeze(script, copied):
    """The pass's targets row is written before the put: a fault after the put still leaves the key known as ours."""
    _deployment_key(ROTATED)
    with pytest.raises(RuntimeError):
        exa._run(script, _stops_at_the_record(copied))
    assert exa._default_key(copied) == {'api_key': ROTATED}
    _deployment_key(NEWEST)

    assert exa._run(script, _pass(copied.store, LATER))['copied'] is True
    assert exa._default_key(copied) == {'api_key': NEWEST}


def done_record_fails(store: Any) -> Any:
    """``store`` (a delta pass's) with its done record's write failing, each pending write going through: a step's
    attempt stopped between its put and its done record (the settings' delta tests use it too)."""
    put = store.put_checkpoint

    def stops(row: Any, records: Any) -> None:
        if row.get('done'):
            raise RuntimeError('a fault writing the done record')
        put(row, records)

    return dataclasses.replace(store, put_checkpoint=stops)


def _stops_at_the_record(world) -> Any:
    return done_record_fails(_pass(world.store))


def test_a_rerun_of_an_unfinished_pass_keeps_the_key_its_first_attempt_put(script, copied):
    """7.487.00's carry review, for the Radar Exa key (7.490.00): the first attempt puts the rotated key and stops
    before its done record; the same freeze's rerun for another key writes its pending row, then its put fails. Default
    holds the first attempt's key, which the row still names (``put_before``, under the key's own family), so a later
    freeze puts its key over it."""
    _deployment_key(ROTATED)

    def put_fails(_ws: str, _key: str) -> None:
        raise RuntimeError('an SSM fault on the put')

    with pytest.raises(RuntimeError):
        exa._run(script, _stops_at_the_record(copied))
    _deployment_key('example_exa_key_6789')
    with pytest.raises(RuntimeError):
        exa._run(script, dataclasses.replace(_pass(copied.store), save_default_exa_key=put_fails))
    assert exa._default_key(copied) == {'api_key': ROTATED}
    row = rows_by_key(copied.workspaces)[f'WS#{copied.ws}', f'MIGRATION#radar-exa#delta#{FREEZE}']
    assert _digest(script, copied, ROTATED) in row['put_before']['radar-exa']
    _deployment_key(NEWEST)

    assert (exa._run(script, _pass(copied.store, LATER))['copied'], exa._default_key(copied)) == (
        True, {'api_key': NEWEST})


def test_another_steps_record_never_makes_a_key_the_migrations(script, copied):
    """The step reads its own records only (``step_records`` by its sort key): a digest in another step's record (here
    a forged design-tools record carrying the digest of a key default holds) never makes that key the migration's."""
    written = 'written_in_default_1'
    _overwrite_default(copied, {'api_key': written})
    copied.workspaces.put_item(Item={'pk': f'WS#{copied.ws}', 'sk': 'MIGRATION#design-tools', 'done': True,
                                     'digest': _digest(script, copied, written)})
    _deployment_key(ROTATED)

    assert exa._run(script, _pass(copied.store)).get('reason') == 'radar_exa_differs'
    assert exa._default_key(copied) == {'api_key': written}
