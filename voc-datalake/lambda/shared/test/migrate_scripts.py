"""Helpers for the tests of the migration's operator scripts (scripts/workspaces/migrate_copy.py and the scripts it
loads): load a script by path for one test module, and read a table's rows by key."""
from __future__ import annotations

import sys
from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import dataclass, replace
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any

from shared.migration_writes import MIGRATED_AT
from shared.test.repo_paths import load_module_from_path, repo_root

#: The modules loading migrate_copy.py brings in by name (it loads migrate_default.py, which loads S0's script, its
#: backfill and the projects handler, and its engine and the projects' rules beside it), removed again after the test
#: module unless they were there before. migration_projects with them: it subclasses migration_copy's ItemRefused, so
#: one kept past its engine would raise a refusal the next module's migrate_copy.py does not catch.
LOADED_BY_MIGRATE_COPY: tuple[str, ...] = (
    'migrate_copy', 'migrate_default', 'switch_projects', 'backfill_review_registries', 'projects_handler',
    'migration_copy', 'migration_projects', 'migration_objects', 'migration_row_objects', 'migration_radar',
    'migration_agents', 'migration_board', 'migration_agent_runs', 'migration_objects_gone')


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


def cancelled_by_a_conflict(entries: int) -> Callable[..., Any]:
    """A ``transact_write_items`` whose call is cancelled by a ``TransactionConflict`` on the first of its
    ``entries`` entries (the others ``None``): a cancellation for another cause than a failed condition."""
    from botocore.exceptions import ClientError

    response: Any = {'Error': {'Code': 'TransactionCanceledException', 'Message': 'conflict'},
                     'CancellationReasons': [{'Code': 'TransactionConflict'}, *[{'Code': 'None'}] * (entries - 1)]}

    def conflicted(**_request: Any) -> Any:
        raise ClientError(response, 'TransactWriteItems')

    return conflicted


def rows_by_key(table: Any) -> dict[tuple[str, str], dict[str, Any]]:
    """Every row of a ``pk`` + ``sk`` table (one Scan: the tests' tables are small), by its key."""
    return {(item['pk'], item['sk']): item for item in table.scan()['Items']}


def multipart_past_1_kib(monkeypatch: Any, objects: ModuleType) -> None:
    """migration_objects.py (``objects``) puts any object over 1 KiB as a multipart upload of 5 MiB parts."""
    monkeypatch.setattr(objects, 'SINGLE_PUT_MAX', 1024)
    monkeypatch.setattr(objects, 'PART_SIZE', 5 * 1024 * 1024)


def rows_by_source(table: Any) -> dict[str, dict[str, Any]]:
    """Every row of voc-watermarks (keyed by ``source`` alone; one Scan), by its key."""
    return {item['source']: item for item in table.scan()['Items']}


def assert_rows_kept(table: Any, *rows: Mapping[str, Any]) -> None:
    """Each of ``rows`` is still in ``table`` under its own key (a step that must not copy or move it left it)."""
    kept = set(rows_by_key(table))
    _held({(row['pk'], row['sk']) for row in rows} <= kept, f'not kept in place: {[row["sk"] for row in rows]}')


#: The operator a copy step's tests run as (an assumed role: S0's ``applied_by`` keeps the account and the role).
OPERATOR_ARN: str = 'arn:aws:sts::111122223333:assumed-role/Operator/someone@example.com'


#: The raw data and import buckets every ``copy_deployment`` world holds (versioned, as the stack's).
RAW_BUCKET: str = 'voc-raw-data-test'
IMPORT_BUCKET: str = 'voc-import-test'


def copy_deployment(script: ModuleType, rows: Iterable[Mapping[str, Any]], *,
                    tables: Mapping[str, Iterable[Mapping[str, Any]]] | None = None,
                    raw_bucket: bool = False) -> Iterator[SimpleNamespace]:
    """Inside moto (DynamoDB, KMS and S3): voc-workspaces holding the migration's own default, voc-aggregates holding
    ``rows``, the core stack's key, and migrate_copy.py's store wired to them, for a copy step's fixture to yield
    from: ``store``, ``ws`` (default's id), ``workspaces``, ``aggregates``; each of ``tables`` (another family
    table's name: its rows, M2 #6's voc-participants) made too, in ``tables`` by name; the raw data bucket
    (``RAW_BUCKET``) and the import bucket (``IMPORT_BUCKET``), versioned, in the stacks' resources as every
    deployment holds them (delta-gone's object half refuses a stack without them, 7.603.00); with ``raw_bucket``, the
    namespace's ``s3`` and ``cmk`` too."""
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
        clients = {'kms': kms, 's3': s3, 'sts': SimpleNamespace(get_caller_identity=lambda: {'Arn': OPERATOR_ARN})}
        aws = SimpleNamespace(resource=lambda _name: dynamodb, client=clients.__getitem__)
        resources = [{'ResourceType': 'AWS::KMS::Key', 'LogicalResourceId': 'VocKmsKey1A2B3C4D',
                      'PhysicalResourceId': cmk}]
        for bucket in (RAW_BUCKET, IMPORT_BUCKET):   # in the stacks' resources: delta-gone lists both
            s3.create_bucket(Bucket=bucket)
            s3.put_bucket_versioning(Bucket=bucket, VersioningConfiguration={'Status': 'Enabled'})
        resources += [{'ResourceType': 'AWS::S3::Bucket', 'LogicalResourceId': 'RawDataBucket1A2B3C4D',
                       'PhysicalResourceId': RAW_BUCKET},
                      {'ResourceType': 'AWS::S3::Bucket', 'LogicalResourceId': 'S3ImportBucket1A2B3C4D',
                       'PhysicalResourceId': IMPORT_BUCKET}]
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
#: A dry run that could not read (the role may not): an error, never a refusal.
DENIED_DRY_RUN: dict[str, Any] = {'status': 'error', 'checks': [], 'error_code': 'AccessDeniedException'}


def migrate_copy_script() -> Iterator[ModuleType]:
    """migrate_copy.py loaded for one test module (a module-scoped fixture yields from it)."""
    yield from loaded_script('migrate_copy', MIGRATE_COPY_SCRIPT, LOADED_BY_MIGRATE_COPY)


def migrate_copy_fixture() -> Any:
    """A copy step's test module's ``script`` fixture (``script = migrate_copy_fixture()``): migrate_copy.py loaded
    once for the module."""
    import pytest

    @pytest.fixture(scope='module', name='script')
    def script_fixture() -> Iterator[ModuleType]:
        yield from migrate_copy_script()

    return script_fixture


def changed_copies(copies: Mapping[tuple[str, str], Mapping[str, Any]], partition: str,
                   rows: Iterable[Mapping[str, Any]]) -> list[str]:
    """The sort keys of ``rows`` whose copy under ``partition`` (in ``copies``, ``copies_of``) is not the row as it is
    but its ``pk``, or carries no ``migrated_at``: [] when every row was copied as it was."""
    changed = []
    for row in rows:
        copied = copies[(partition, row['sk'])]
        if {name: value for name, value in copied.items() if name in row and name != 'pk'} != {
                name: value for name, value in row.items() if name != 'pk'} or MIGRATED_AT not in copied:
            changed.append(row['sk'])
    return changed


def empty_copy_outcome(script: ModuleType, run: Callable[..., Mapping[str, Any]], table: str,
                       rows: Iterable[Mapping[str, Any]]) -> tuple[tuple[Any, Any], dict[tuple[str, str], Any]]:
    """A copy step (``run``, a ``step_runner``) on a deployment whose ``table`` holds only ``rows``, none of its family:
    its report's (status, outcome) and the copies it wrote."""
    outcomes = []
    for empty in table_deployment(script, table, rows):   # (run to its end: out of moto)
        report = run(script, empty.store)
        outcomes.append(((report['status'], report['outcome']), copies_of(empty, empty.tables[table])))
    return outcomes[0]


def run_copy_step(script: ModuleType, step: str, store: Any, holder: str, *, apply: bool = True,
                  max_pages: int = 100, now: Any = None) -> dict[str, Any]:
    """One copy step's run (``STEP_RUNS[step]``) on ``store`` after a ready dry run, at ``now`` (default the clock)."""
    return script.STEP_RUNS[step](store, lambda: READY_DRY_RUN, apply=apply, holder=holder,
                                  now=now or script.m1.utc_now, max_pages=max_pages)


def step_runner(step: str, holder: str) -> Callable[..., dict[str, Any]]:
    """A copy step's test module's ``_run(script, store, *, apply=True)``: ``run_copy_step`` of ``step`` as
    ``holder``."""
    def run(script: ModuleType, store: Any, *, apply: bool = True) -> dict[str, Any]:
        return run_copy_step(script, step, store, holder, apply=apply)

    return run


def rerun_of_a_finished_copy(run: Callable[..., Mapping[str, Any]], script: ModuleType,
                             deployment: SimpleNamespace) -> tuple[Any, dict[Any, Any], dict[Any, Any]]:
    """A copy step (``run``, a ``step_runner``) run twice on ``deployment``: the second run's outcome, then
    voc-aggregates' data rows (the run's own ``MIGRATION#`` records left out) after the first run and after the
    second."""
    def data_rows() -> dict[tuple[str, str], dict[str, Any]]:
        return {key: row for key, row in rows_by_key(deployment.aggregates).items()
                if not key[0].startswith('MIGRATION#')}

    run(script, deployment.store)
    first = data_rows()
    outcome = run(script, deployment.store).get('outcome')
    return outcome, first, data_rows()


def kept_object(dep: Any, key: str, headers: Iterable[str]) -> tuple[bytes, dict[str, Any]] | None:
    """``key``'s bytes in the raw bucket and those of ``headers`` it carries (what a copy keeps); None when it is not
    there."""
    try:
        got = dep.s3.get_object(Bucket=RAW_BUCKET, Key=key)
    except dep.s3.exceptions.NoSuchKey:
        return None
    return got['Body'].read(), {name: got[name] for name in headers if got.get(name)}


def assert_refused_dry_and_applied(script: ModuleType, step: str, store: Any, holder: str, reason: str,
                                   family: str) -> None:
    """``step`` refuses with ``reason``, naming ``family``, on a dry run and on an applied one alike."""
    for apply in (False, True):
        run = run_copy_step(script, step, store, holder, apply=apply)
        seen = (run.get('status'), run.get('reason'), run.get('family'))
        _held(seen == ('refused', reason, family), f'{step} (apply={apply}): {seen}')


def delta_gone_applied(script: ModuleType, store: Any, freeze: str, holder: str) -> dict[str, Any]:
    """M3's ``delta-gone`` step, applied, in the delta pass of ``freeze`` on ``store``, after a ready dry run."""
    from dataclasses import replace

    return script.STEP_RUNS['delta-gone'](replace(store, delta=freeze), lambda: READY_DRY_RUN, apply=True,
                                          holder=holder, now=script.m1.utc_now)


def with_people(deployment: SimpleNamespace, people: Mapping[str, str]) -> SimpleNamespace:
    """``deployment`` whose store resolves a recorded name to a sub by ``people`` (a name it lacks: no account), as
    the user pool does for the ``engineering-audit`` step (stream R3A: migration_audit_people.py)."""
    return SimpleNamespace(**{**vars(deployment), 'store': replace(deployment.store, person_sub=people.get)})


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
    # (a step's other families that hold no row here count 0: the agents step's seed marker, 8.00.00)
    held = {name: rows for name, rows in (report.get('families') or {}).items() if rows}
    _held(unchanged and held == {family: count}, report)
    families = redone_families(script, deployment, table, step, holder)
    counted = (families or {}).get(family) or {}
    _held((counted.get('copied'), counted.get('already')) == (0, count), families)
    return families


def copied(report: Mapping[str, Any]) -> Mapping[str, Any]:
    """``report``, held to be a copy step's that copied (``ready``, ``copied``)."""
    _held((report.get('status'), report.get('outcome')) == ('ready', 'copied'), report)
    return report


def copied_cleanly(report: Mapping[str, Any]) -> Mapping[str, Any]:
    """``report``, held to be a copy step's that copied (``ready``, ``copied``) and named no reason."""
    _held((report.get('status'), report.get('outcome'), report.get('reason')) == ('ready', 'copied', None), report)
    return report


def copied_family(report: Mapping[str, Any], family: str) -> Mapping[str, Any]:
    """``report``'s counts of ``family``, the report held to ``copied_cleanly``."""
    return copied_cleanly(report)['families'][family]


def refusal(report: Mapping[str, Any]) -> tuple[Any, Any, Any]:
    """A step's report as ``(status, reason, family)``: what a refusal names."""
    return report.get('status'), report.get('reason'), report.get('family')


def refusal_writing_nothing(run: Callable[..., Mapping[str, Any]], script: ModuleType, deployment: SimpleNamespace,
                            apply: bool) -> tuple[Any, Any, Any]:
    """``run(script, store, apply=apply)``'s ``refusal``, the run held to have left voc-projects as it was."""
    before = rows_by_key(deployment.projects)
    report = run(script, deployment.store, apply=apply)
    _held(rows_by_key(deployment.projects) == before, f'voc-projects written: {report}')
    return refusal(report)


def _held(ok: bool, what: object) -> None:
    """A helper's own check: an AssertionError naming ``what`` fails the test that called it."""
    if not ok:
        raise AssertionError(what)


def written(found: Any, what: object) -> Any:
    """``found`` (a row, record or copy the code under test wrote), held to be there: a missing one fails the test at
    this line, an AssertionError naming ``what``, never a KeyError or TypeError further on."""
    _held(found is not None, f'not written: {what}')
    return found


def object_written(s3: Any, bucket: str, key: str) -> dict[str, Any]:
    """The GetObject answer of ``key``, held to be there (``written``): a missing object fails the test, never a
    NoSuchKey crash."""
    try:
        found = s3.get_object(Bucket=bucket, Key=key)
    except s3.exceptions.NoSuchKey:
        found = None
    return written(found, f's3://{bucket}/{key}')


def answered(call: Callable[[], Any], faults: type[BaseException] | tuple[type[BaseException], ...],
             what: str) -> Any:
    """``call()``'s answer, for a test whose rule is that a fault is answered, never raised (a stop by name, a note
    left unread): one of ``faults`` escaping fails the test naming ``what`` and the fault, never a crash."""
    try:
        return call()
    except faults as fault:
        raise AssertionError(f'{what}: {type(fault).__name__} escaped instead of an answer: {fault}') from fault


def defaults_rows_to_m1(script: ModuleType, table: str, keys: Iterable[tuple[str, str]]) -> bool:
    """Whether M1 reads every one of ``keys`` (``table``'s) as default's own row (no family it would place)."""
    return all(script.m1.families.classify(table, pk, sk) is None for pk, sk in keys)


#: voc-agents rows the agent runs' step leaves: a seed marker's (the agents step's ``agent_seed``) and a plan (kept).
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


def wire_main(monkeypatch: Any, script: ModuleType, store_of: Callable[[], Any]) -> None:
    """migrate_copy.py ``main``'s setup faked: boto3's session in ``eu-west-1``, the checkout at ``abc123`` (clean),
    the deployment read as its arguments, and ``store_for`` answering ``store_of()``."""
    import boto3

    monkeypatch.setattr(boto3.session, 'Session', lambda **_options: SimpleNamespace(region_name='eu-west-1'))
    monkeypatch.setattr(script.m1, 'checkout_commit', lambda: ('abc123', True))
    monkeypatch.setattr(script.m1, 'read_deployment', lambda aws, prefix: (aws, prefix))
    monkeypatch.setattr(script, 'store_for', lambda _aws, _deployment, **_pages: store_of())


def store_with_clients(script: ModuleType, resources: list[dict[str, Any]], clients: Mapping[str, Any],
                       **options: Any) -> Any:
    """main's store (migrate_copy.py ``store_for``, with ``options``) over the moto tables ``copy_deployment`` made,
    for a deployment whose stacks hold ``resources``: DynamoDB through boto3, every other service through ``clients``
    by name, and STS answering as ``OPERATOR_ARN`` (inside the caller's ``mock_aws``)."""
    import boto3

    deployment = script.m1.Deployment(
        resources=resources, tables={'workspaces': 'voc-workspaces'},
        family_tables={'voc-aggregates': 'voc-aggregates', 'voc-feedback': 'voc-feedback'})
    every = {**clients, 'sts': SimpleNamespace(get_caller_identity=lambda: {'Arn': OPERATOR_ARN})}
    dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
    return script.store_for(SimpleNamespace(resource=lambda _name: dynamodb, client=every.__getitem__), deployment,
                            **options)


def store_with_core_key(script: ModuleType, **options: Any) -> SimpleNamespace:
    """``store_with_clients`` for a deployment whose core stack holds one KMS key (made here, in moto) and whose
    parameters are moto's SSM: ``store``, the ``ssm`` client and the key's ``key_id`` (inside the caller's
    ``mock_aws``)."""
    import boto3

    kms, ssm = boto3.client('kms', region_name='us-east-1'), boto3.client('ssm', region_name='us-east-1')
    key_id = kms.create_key()['KeyMetadata']['KeyId']
    resources = [{'ResourceType': 'AWS::KMS::Key', 'LogicalResourceId': 'VocKmsKey0F1E2D3C',
                  'PhysicalResourceId': key_id}]
    store = store_with_clients(script, resources, {'kms': kms, 'ssm': ssm}, **options)
    return SimpleNamespace(store=store, ssm=ssm, key_id=key_id)

def registry_left_unprocessed(responses: Mapping[str, Any]) -> tuple[Any, Any]:
    """Mocks of voc-projects (its registry Query answering one project, ``p1``) and of the DynamoDB resource whose
    BatchGetItem answers ``responses`` and leaves a key unprocessed: ``(projects, dynamodb)``."""
    from unittest.mock import MagicMock

    projects, dynamodb = MagicMock(), MagicMock()
    projects.name = 'voc-projects'
    projects.query.return_value = {'Items': [{'sk': 'p1'}]}
    dynamodb.batch_get_item.return_value = {'Responses': dict(responses),
                                            'UnprocessedKeys': {'voc-projects': {'Keys': [{}]}}}
    return projects, dynamodb


def raw_keys(deployment: SimpleNamespace) -> set[str]:
    """Every object key in a ``copy_deployment`` world's raw data bucket (one listing page: the tests' are small)."""
    return {item['Key'] for item in deployment.s3.list_objects_v2(Bucket=RAW_BUCKET).get('Contents', [])}


def recording_rows_and_objects(store: Any) -> tuple[Any, list[str]]:
    """``store`` recording, in order, each row it puts (``row {sk}``) and each row object it copies
    (``object {source key}``), and the list it records into."""
    from dataclasses import replace

    order: list[str] = []
    real_put, real_object = store.put_copy, store.copy_row_object

    def put_copy(table: str, item: Mapping[str, Any]) -> bool:
        order.append(f"row {item['sk']}")
        return real_put(table, item)

    def copy_row_object(ws: str, move: Any, key: bytes, renew: Any) -> tuple[str, str]:
        order.append(f'object {move.source}')
        return real_object(ws, move, key, renew)

    return replace(store, put_copy=put_copy, copy_row_object=copy_row_object), order


def recording_puts(store: Any) -> tuple[Any, list[tuple[str, str]]]:
    """``store`` with its ``put_copy`` recording each key it puts, in order, and the list it records into."""
    from dataclasses import replace

    written: list[tuple[str, str]] = []
    real = store.put_copy

    def recording(table: str, item: Mapping[str, Any]) -> bool:
        written.append((str(item['pk']), str(item['sk'])))
        return real(table, item)

    return replace(store, put_copy=recording), written
