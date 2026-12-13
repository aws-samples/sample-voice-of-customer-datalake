"""Helpers for the tests of the migration's operator scripts (scripts/workspaces/migrate_copy.py and the scripts it
loads): load a script by path for one test module, and read a table's rows by key."""
from __future__ import annotations

import sys
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass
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
    'migration_copy', 'migration_projects', 'migration_objects', 'migration_row_objects', 'migration_radar',
    'migration_agents', 'migration_board', 'migration_agent_runs')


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


#: The raw data bucket a copy step's tests make with ``raw_bucket=True`` (versioned, as the stack's).
RAW_BUCKET: str = 'voc-raw-data-test'


#: voc-retention as copy_deployment lists it (lib/utils/naming.ts ``uniqueName``'s form).
RETENTION_FUNCTION: str = 'voc-retention-111122223333-us-east-1'
#: copy_deployment's ``migration_default`` for -c migrationDefault naming the migration's own default (the deploy
#: M2's engineering steps ask for).
DEFAULTS_ID: str = 'default-id'


def _lambda_answering(variables: Mapping[str, str]) -> SimpleNamespace:
    """A Lambda client answering voc-retention's configuration with ``variables`` (any other function: KeyError)."""
    def configuration(FunctionName: str) -> dict[str, Any]:
        if FunctionName != RETENTION_FUNCTION:
            raise KeyError(FunctionName)
        return {'FunctionName': FunctionName, 'Environment': {'Variables': dict(variables)}}
    return SimpleNamespace(get_function_configuration=configuration)


def copy_deployment(script: ModuleType, rows: Iterable[Mapping[str, Any]], *,
                    tables: Mapping[str, Iterable[Mapping[str, Any]]] | None = None,
                    raw_bucket: bool = False, migration_default: str | None = DEFAULTS_ID,
                    retention: bool = True) -> Iterator[SimpleNamespace]:
    """Inside moto (DynamoDB, KMS and S3): voc-workspaces holding the migration's own default, voc-aggregates holding
    ``rows``, the core stack's key, and migrate_copy.py's store wired to them, for a copy step's fixture to yield
    from: ``store``, ``ws`` (default's id), ``workspaces``, ``aggregates``; each of ``tables`` (another family
    table's name: its rows, M2 #6's voc-participants) made too, in ``tables`` by name; with ``raw_bucket``, the raw
    data bucket (``RAW_BUCKET``, versioned, in the stacks' resources with the import bucket), ``s3`` and ``cmk``.
    voc-retention is in the stacks (unless ``retention`` is false) with ``MIGRATION_DEFAULT_WORKSPACE`` set to
    ``migration_default`` (``DEFAULTS_ID``: default's id; None: unset), read through store_for's own lookup."""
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
        s3 = boto3.client('s3', region_name='us-east-1')
        named = ws if migration_default == DEFAULTS_ID else migration_default
        variables = {} if named is None else {script.MIGRATION_DEFAULT_ENV: named}
        clients = {'kms': kms, 's3': s3, 'sts': SimpleNamespace(get_caller_identity=lambda: {'Arn': OPERATOR_ARN}),
                   'lambda': _lambda_answering(variables)}
        aws = SimpleNamespace(resource=lambda _name: dynamodb, client=clients.__getitem__)
        resources = [{'ResourceType': 'AWS::KMS::Key', 'LogicalResourceId': 'VocKmsKey1A2B3C4D',
                      'PhysicalResourceId': cmk}]
        if retention:
            resources.append({'ResourceType': 'AWS::Lambda::Function', 'LogicalResourceId': 'RetentionWorker1A2B3C4D',
                              'PhysicalResourceId': RETENTION_FUNCTION})
        if raw_bucket:
            s3.create_bucket(Bucket=RAW_BUCKET)
            s3.put_bucket_versioning(Bucket=RAW_BUCKET, VersioningConfiguration={'Status': 'Enabled'})
            resources += [{'ResourceType': 'AWS::S3::Bucket', 'LogicalResourceId': 'RawDataBucket1A2B3C4D',
                           'PhysicalResourceId': RAW_BUCKET},
                          {'ResourceType': 'AWS::S3::Bucket', 'LogicalResourceId': 'S3ImportBucket1A2B3C4D',
                           'PhysicalResourceId': 'voc-import-test'}]
        found = script.m1.Deployment(
            resources=resources, tables={'workspaces': 'voc-workspaces'},
            family_tables={'voc-aggregates': 'voc-aggregates', 'voc-feedback': 'voc-feedback',
                           **{name: name for name in others}})
        yield SimpleNamespace(store=script.store_for(aws, found), ws=ws, workspaces=workspaces, aggregates=aggregates,
                              tables=others, **({'s3': s3, 'cmk': cmk} if raw_bucket else {}))


def projects_deployment(script: ModuleType, monkeypatch: Any,
                        tables: Mapping[str, Iterable[Mapping[str, Any]]]) -> Iterator[SimpleNamespace]:
    """``copy_deployment`` for the projects' steps: ``tables`` and the raw data bucket, with no projects table named in
    the environment (the operator's shell names none; lambda/conftest.py names one for the handlers' tests, and the
    step names voc-projects for each claim's write alone), and ``projects`` the voc-projects table."""
    monkeypatch.delenv('PROJECTS_TABLE', raising=False)
    for dep in copy_deployment(script, (), tables=tables, raw_bucket=True):
        dep.projects = dep.tables['voc-projects']
        yield dep


def one_row_a_page(scan_page: Any) -> Any:
    """A store's ``scan_page`` answering one row a page (moto's small tables come back whole), for a walk over many
    pages: each page's cursor is the next row's index."""
    def paged(table: str, cursor: Mapping[str, Any] | None) -> tuple[list[dict[str, Any]], dict[str, Any] | None]:
        items, _after = scan_page(table, None)
        start = int((cursor or {}).get('at', 0))
        return items[start:start + 1], ({'at': start + 1} if start + 1 < len(items) else None)
    return paged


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
                  max_pages: int = 100, now: Any = None) -> dict[str, Any]:
    """One copy step's run (``STEP_RUNS[step]``) on ``store`` after a ready dry run, at ``now`` (default the clock)."""
    return script.STEP_RUNS[step](store, lambda: READY_DRY_RUN, apply=apply, holder=holder,
                                  now=now or script.m1.utc_now, max_pages=max_pages)


def table_deployment(script: ModuleType, table: str, rows: Iterable[Mapping[str, Any]]) -> Iterator[SimpleNamespace]:
    """``copy_deployment`` with one family table, ``table``, holding ``rows`` (nothing in voc-aggregates), for a copy
    step's fixture to yield from."""
    deployments = copy_deployment(script, (), tables={table: list(rows)})
    yield next(deployments)
    next(deployments, None)  # runs the shared fixture to its end: out of moto


def dry_run_on(script: ModuleType, deployment: SimpleNamespace, table: str, step: str,
               holder: str) -> tuple[dict[str, Any], bool]:
    """A copy step's dry run on ``deployment``, and whether ``table`` holds exactly what it held before."""
    before = rows_by_key(deployment.tables[table])
    report = run_copy_step(script, step, deployment.store, holder, apply=False)
    return report, rows_by_key(deployment.tables[table]) == before


def redone_families(script: ModuleType, deployment: SimpleNamespace, table: str, step: str,
                    holder: str) -> Any:
    """A copy step run, its checkpoint removed, and run again: the second run's families (every row ``already``)."""
    run_copy_step(script, step, deployment.store, holder)
    deployment.workspaces.delete_item(Key={'pk': f'WS#{deployment.ws}', 'sk': f'MIGRATION#{table}#{step}'})
    return run_copy_step(script, step, deployment.store, holder).get('families')


def counted_then_redone(script: ModuleType, deployment: SimpleNamespace, table: str, step: str, holder: str,
                        family: str, count: int) -> Any:
    """A copy step's dry run, held to count ``count`` rows of ``family`` and write nothing, then a run and a rerun
    after its checkpoint is removed, held to write nothing twice (every row ``already``): the rerun's families."""
    report, unchanged = dry_run_on(script, deployment, table, step, holder)
    _held(unchanged and report.get('families') == {family: count}, report)
    families = redone_families(script, deployment, table, step, holder)
    _held((families[family]['copied'], families[family]['already']) == (0, count), families)
    return families


def copied(report: Mapping[str, Any]) -> Mapping[str, Any]:
    """``report``, held to be a copy step's that copied (``ready``, ``copied``)."""
    _held((report['status'], report.get('outcome')) == ('ready', 'copied'), report)
    return report


def _held(ok: bool, what: object) -> None:
    """A helper's own check: an AssertionError naming ``what`` fails the test that called it."""
    if not ok:
        raise AssertionError(what)


def defaults_rows_to_m1(script: ModuleType, table: str, keys: Iterable[tuple[str, str]]) -> bool:
    """Whether M1 reads every one of ``keys`` (``table``'s) as default's own row (no family it would place)."""
    return all(script.m1.families.classify(table, pk, sk) is None for pk, sk in keys)


#: voc-agents rows no copy step takes: a default agents' seed marker (kept) and a plan (kept).
VOC_AGENTS_KEPT_ROWS: tuple[dict[str, Any], ...] = (
    {'pk': 'AGENTSEED', 'sk': 'v1', 'seeded_at': '2026-01-01T00:00:00+00:00'},
    {'pk': 'PLAN#p1', 'sk': 'META', 'title': 'a plan'},
)


@dataclass(frozen=True)
class CopyStep:
    """One copy step as its tests call it: the loaded script, the family table, the step and its checkpoint holder."""

    script: ModuleType
    table: str
    step: str
    holder: str

    def run(self, deployment: SimpleNamespace, *, apply: bool = True) -> dict[str, Any]:
        """The step's run on ``deployment``'s store (``run_copy_step``)."""
        return run_copy_step(self.script, self.step, deployment.store, self.holder, apply=apply)

    def copies(self, deployment: SimpleNamespace) -> dict[tuple[str, str], dict[str, Any]]:
        """The rows it wrote under default's keys in its table."""
        return copies_of(deployment, deployment.tables[self.table])

    def dry_run(self, deployment: SimpleNamespace) -> tuple[dict[str, Any], bool]:
        """Its dry run, and whether its table is unchanged (``dry_run_on``)."""
        return dry_run_on(self.script, deployment, self.table, self.step, self.holder)

    def copied_from(self, deployment: SimpleNamespace) -> set[tuple[str, str]]:
        """The source keys (``migrated_from``) of the rows it wrote under default's keys."""
        return {(row['migrated_from']['pk'], row['migrated_from']['sk']) for row in self.copies(deployment).values()
                if 'sk' in row.get('migrated_from', {})}

    def redone(self, deployment: SimpleNamespace) -> Any:
        """A second run's families after the first's checkpoint is gone (``redone_families``)."""
        return redone_families(self.script, deployment, self.table, self.step, self.holder)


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
