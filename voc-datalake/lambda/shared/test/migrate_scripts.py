"""Helpers for the tests of the migration's operator scripts (scripts/workspaces/migrate_copy.py and the scripts it
loads): load a script by path for one test module, and read a table's rows by key."""
from __future__ import annotations

import sys
from collections.abc import Iterable, Iterator, Mapping
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any

from shared.test.repo_paths import load_module_from_path, repo_root

#: The modules loading migrate_copy.py brings in by name (it loads migrate_default.py, which loads S0's script, its
#: backfill and the projects handler, and its engine and the projects' rules beside it), removed again after the test
#: module unless they were there before. migration_projects with them: it subclasses migration_copy's ItemRefused, so
#: one kept past its engine would raise a refusal the next module's migrate_copy.py does not catch.
LOADED_BY_MIGRATE_COPY: tuple[str, ...] = (
    'migrate_copy', 'migrate_default', 'switch_projects', 'backfill_review_registries', 'projects_handler',
    'migration_copy', 'migration_projects')


def loaded_script(name: str, path: Path, brings: tuple[str, ...]) -> Iterator[ModuleType]:
    """The script at ``path`` loaded as ``name``, for a module-scoped fixture to yield from; afterwards the module
    table and ``sys.path`` are as they were (each of ``brings`` removed unless it was loaded before)."""
    saved = list(sys.path)
    before = {module for module in brings if module in sys.modules}
    module = load_module_from_path(name, path)
    try:
        yield module
    finally:
        for loaded in brings:
            if loaded not in before:
                sys.modules.pop(loaded, None)
        sys.path[:] = saved


def rows_by_key(table: Any) -> dict[tuple[str, str], dict[str, Any]]:
    """Every row of a ``pk`` + ``sk`` table (one Scan: the tests' tables are small), by its key."""
    return {(item['pk'], item['sk']): item for item in table.scan()['Items']}


#: The operator a copy step's tests run as (an assumed role: S0's ``applied_by`` keeps the account and the role).
OPERATOR_ARN: str = 'arn:aws:sts::111122223333:assumed-role/Operator/someone@example.com'


def copy_deployment(script: ModuleType, rows: Iterable[Mapping[str, Any]], *,
                    tables: Mapping[str, Iterable[Mapping[str, Any]]] | None = None) -> Iterator[SimpleNamespace]:
    """Inside moto (DynamoDB and KMS): voc-workspaces holding the migration's own default, voc-aggregates holding
    ``rows``, the core stack's key, and migrate_copy.py's store wired to them, for a copy step's fixture to yield
    from: ``store``, ``ws`` (default's id), ``workspaces``, ``aggregates``; and each of ``tables`` (another family
    table's name: its rows, M2 #6's voc-participants) made too, in ``tables`` by name."""
    import boto3
    from moto import mock_aws

    from shared.platform_workspaces import create_default
    from shared.test.moto_tables import create_pk_sk_table

    with mock_aws():
        workspaces, aggregates = create_pk_sk_table('voc-workspaces'), create_pk_sk_table('voc-aggregates')
        for item in rows:
            aggregates.put_item(Item=dict(item))
        others = {name: create_pk_sk_table(name) for name in (tables or {})}
        for name, items in (tables or {}).items():
            for item in items:
                others[name].put_item(Item=dict(item))
        kms = boto3.client('kms', region_name='us-east-1')
        cmk = kms.create_key()['KeyMetadata']['KeyId']
        ws = create_default(workspaces, '2025-03-01T10:00:00+00:00')
        dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
        clients = {'kms': kms, 'sts': SimpleNamespace(get_caller_identity=lambda: {'Arn': OPERATOR_ARN})}
        aws = SimpleNamespace(resource=lambda _name: dynamodb, client=clients.__getitem__)
        found = script.m1.Deployment(
            resources=[{'ResourceType': 'AWS::KMS::Key', 'LogicalResourceId': 'VocKmsKey1A2B3C4D',
                        'PhysicalResourceId': cmk}],
            tables={'workspaces': 'voc-workspaces'},
            family_tables={'voc-aggregates': 'voc-aggregates', 'voc-feedback': 'voc-feedback',
                           **{name: name for name in others}})
        yield SimpleNamespace(store=script.store_for(aws, found), ws=ws, workspaces=workspaces, aggregates=aggregates,
                              tables=others)


def unpacked(record: Mapping[str, Any], digest_bytes: int = 32) -> list[str]:
    """A digest record's digests as hex, in order (migration_copy.py ``digest_records`` packs them; boto3 answers the
    bytes as a Binary). M3's verify will read them the same way."""
    raw = record['digests']
    packed = bytes(getattr(raw, 'value', raw))
    return [packed[start:start + digest_bytes].hex() for start in range(0, len(packed), digest_bytes)]


def copies_of(deployment: SimpleNamespace, table: Any = None) -> dict[tuple[str, str], dict[str, Any]]:
    """The rows a copy step wrote under default's keys in voc-aggregates (or in ``table``)."""
    prefix = f'WS#{deployment.ws}#'
    rows = rows_by_key(table if table is not None else deployment.aggregates)
    return {key: row for key, row in rows.items() if key[0].startswith(prefix)}


#: migrate_copy.py, the operator script the copy steps' tests load.
MIGRATE_COPY_SCRIPT: Path = repo_root() / 'scripts' / 'workspaces' / 'migrate_copy.py'
#: A dry run that found nothing to refuse, as a copy step's tests hand it.
READY_DRY_RUN: dict[str, Any] = {'status': 'ready', 'checks': [{'name': 'families_placed', 'passed': True}]}


def migrate_copy_script() -> Iterator[ModuleType]:
    """migrate_copy.py loaded for one test module (a module-scoped fixture yields from it)."""
    yield from loaded_script('migrate_copy', MIGRATE_COPY_SCRIPT, LOADED_BY_MIGRATE_COPY)


def run_copy_step(script: ModuleType, step: str, store: Any, holder: str, *, apply: bool = True,
                  max_pages: int = 100) -> dict[str, Any]:
    """One copy step's run (``STEP_RUNS[step]``) on ``store`` after a ready dry run."""
    return script.STEP_RUNS[step](store, lambda: READY_DRY_RUN, apply=apply, holder=holder, now=script.m1.utc_now,
                                  max_pages=max_pages)


def wired_store(script: ModuleType, s3: Any) -> Any:
    """main's store (migrate_copy.py ``store_for``) over moto, for a deployment whose stacks name the raw data
    bucket ``the-raw-bucket`` and the import bucket, DynamoDB through boto3 and S3 through ``s3`` (inside the
    caller's ``mock_aws``)."""
    import boto3

    deployment = script.m1.Deployment(
        resources=[{'ResourceType': 'AWS::S3::Bucket', 'LogicalResourceId': 'RawDataBucket1A2B3C4D',
                    'PhysicalResourceId': 'the-raw-bucket'},
                   {'ResourceType': 'AWS::S3::Bucket', 'LogicalResourceId': 'S3ImportBucket1A2B3C4D',
                    'PhysicalResourceId': 'the-import-bucket'}],
        tables={'workspaces': 'voc-workspaces'},
        family_tables={'voc-aggregates': 'voc-aggregates', 'voc-feedback': 'voc-feedback'})
    aws = SimpleNamespace(resource=lambda _name: boto3.resource('dynamodb', region_name='us-east-1'),
                          client=lambda name: s3 if name == 's3' else None)
    return script.store_for(aws, deployment)


def recording_puts(store: Any) -> tuple[Any, list[tuple[str, str]]]:
    """``store`` with its ``put_copy`` recording each key it puts, in order, and the list it records into."""
    from dataclasses import replace

    written: list[tuple[str, str]] = []
    real = store.put_copy

    def recording(table: str, item: Mapping[str, Any]) -> bool:
        written.append((str(item['pk']), str(item['sk'])))
        return real(table, item)

    return replace(store, put_copy=recording), written
