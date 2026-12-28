"""Record the source of each JSON upload of before 8.00.00, so a whole-source erasure deletes it (8.00.00, G92; TENETS.md
D5; docs/source-policies.md#delete-all-data-from-a-source).

Since 8.00.00 a JSON upload's S3 metadata names the source its rows are filed under (``source_id``,
api/manual_import_handler.py ``_archive_json_file``), as a CSV upload's always has, and a whole-source erasure's
``orphan_uploads`` phase deletes each upload naming the erased source (lambda/jobs/retention/orphan_uploads.py). A JSON
upload kept BEFORE 8.00.00 names none, and a raw object is write-once, so its head can never be given one: the phase
lists such a file in ``files_needing_review`` and deletes nothing, unless this sweep recorded its source.

This one-off sweep, for one deployment, walks the deployment's ``raw/json_upload/`` and every workspace's
``ws/{ws}/raw/json_upload/``, heads each current file and, for each one whose head names no source, tells its source:

1. its import run's detail row (voc-aggregates ``IMPORT_RUN#{run}`` / ``RUN``, a workspace's
   ``WS#{ws}#IMPORT_RUN#{run}``; the run id is the file's name) whose ``raw_s3_key`` is this file: its ``source_id``
   (basis ``import_run``);
2. else the items of voc-feedback whose ``s3_raw_uri`` is this file, when they all have one ``source_platform``
   (basis ``items``).

A file whose items name several sources (``ambiguous``), or that neither tells (``unknown``: a run row of an earlier
release gone with its 90-day ``ttl``, and every item gone or never stored), stays unrecorded and listed for review.

DRY RUN BY DEFAULT: it reads and counts, and writes nothing. ``--apply`` puts one row a file in voc-aggregates,
``UPLOAD_SOURCE`` / ``<the file's key>`` (``source_id``, ``basis``, ``recorded_at``; orphan_uploads.py ``ledger_row``),
conditional on none being there, so a re-run writes nothing twice and an interrupted one resumes. It never deletes
anything and never touches an object: the deletes stay voc-retention's, at an erasure an admin starts (D1).

Load: one ListObjectsV2 page per 1,000 keys of the ``ws/`` folders and of each upload folder, one HeadObject per JSON
upload, one GetItem of its run row and one of its record per file that names no source, and, only once a file's run
row does not tell, one filtered Scan of voc-feedback (``ingestion_method`` ``json_upload``, three attributes
projected), read once a run.

Usage:
    python scripts/retention/attribute_json_uploads.py --raw-bucket B [--stack VocCoreStack] [--region us-east-1]
    python scripts/retention/attribute_json_uploads.py --raw-bucket B --aggregates-table T --feedback-table F --apply
"""
from __future__ import annotations

import sys
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Final

sys.path.insert(0, str(Path(__file__).resolve().parent))

from botocore.exceptions import ClientError
from retention_common import is_conditional_failure, resolve_tables, table_parser

from jobs.retention.orphan_uploads import JSON_FOLDER, LEDGER_PK, ledger_row, named_source, recorded_source
from operator_common import scan_all
from shared.import_runs import DETAIL_SK, LIST_PK
from shared.raw_versions import raw_root
from shared.workspace_ids import is_workspace_id
from shared.ws_repo import WorkspaceScope

#: The S3 prefix a workspace's objects live under (shared/ws_repo.py ``WorkspaceScope.prefix``).
WORKSPACES_PREFIX: Final = 'ws/'
JSON_INGESTION: Final = 'json_upload'


@dataclass
class Report:
    listed: int = 0
    #: Files whose head names a source already (8.00.00 and later): the phase judges them by it.
    named: int = 0
    #: Files a record covers already (a run before this one).
    already: int = 0
    #: Records this run writes (or, dry, would write), by basis.
    recorded: dict[str, int] = field(default_factory=dict)
    ambiguous: int = 0
    unknown: int = 0
    #: Records refused by their condition (another run wrote one meanwhile).
    skipped: int = 0
    #: ``ws/`` folders whose name is no workspace id (never walked).
    other_folders: int = 0


def _pages(s3: Any, **request: Any) -> Iterator[dict[str, Any]]:
    """Every ListObjectsV2 page of ``request``."""
    while True:
        page = s3.list_objects_v2(**request)
        yield page
        if not page.get('IsTruncated'):
            return
        request['ContinuationToken'] = page['NextContinuationToken']


def upload_folders(s3: Any, bucket: str, report: Report) -> Iterator[tuple[WorkspaceScope | None, str]]:
    """The deployment's JSON upload folder, then each workspace's (``ws/{id}/`` folders named by a workspace id)."""
    yield None, raw_root(None) + JSON_FOLDER
    for page in _pages(s3, Bucket=bucket, Prefix=WORKSPACES_PREFIX, Delimiter='/'):
        for entry in page.get('CommonPrefixes', []):
            ws = str(entry.get('Prefix', ''))[len(WORKSPACES_PREFIX):].rstrip('/')
            if not is_workspace_id(ws):
                report.other_folders += 1
                continue
            scope = WorkspaceScope(ws)
            yield scope, raw_root(scope) + JSON_FOLDER


def _run_source(aggregates: Any, scope: WorkspaceScope | None, bucket: str, key: str) -> str | None:
    """The ``source_id`` of the import run whose detail row names the file at ``key`` (its run id is the file's name)."""
    run_id = key.rsplit('/', 1)[-1].removesuffix('.json')
    pk = f'{LIST_PK}#{run_id}' if scope is None else scope.key(LIST_PK, run_id)
    item = aggregates.get_item(Key={'pk': pk, 'sk': DETAIL_SK}).get('Item') or {}
    named = item.get('source_id')
    if item.get('raw_s3_key') != f's3://{bucket}/{key}' or not isinstance(named, str) or not named:
        return None
    return named


def item_sources(feedback: Any) -> dict[str, set[str]]:
    """Every JSON upload's file URI with the ``source_platform`` of each item pointing at it (one filtered Scan)."""
    found: dict[str, set[str]] = {}
    for row in scan_all(feedback, ProjectionExpression='s3_raw_uri, source_platform, ingestion_method',
                        FilterExpression='ingestion_method = :j', ExpressionAttributeValues={':j': JSON_INGESTION}):
        uri, source = row.get('s3_raw_uri'), row.get('source_platform')
        if isinstance(uri, str) and isinstance(source, str) and source:
            found.setdefault(uri, set()).add(source)
    return found


@dataclass
class Sweep:
    s3: Any
    bucket: str
    aggregates: Any
    feedback: Any
    apply: bool
    now: Callable[[], datetime] = lambda: datetime.now(UTC)
    report: Report = field(default_factory=Report)
    _items: dict[str, set[str]] | None = None

    def run(self) -> Report:
        """One pass over every JSON upload folder (the module docstring)."""
        for scope, prefix in upload_folders(self.s3, self.bucket, self.report):
            for page in _pages(self.s3, Bucket=self.bucket, Prefix=prefix):
                for entry in page.get('Contents', []):
                    self._judge(scope, str(entry['Key']))
        return self.report

    def _judge(self, scope: WorkspaceScope | None, key: str) -> None:
        self.report.listed += 1
        if named_source(self.s3, self.bucket, key) is not None:
            self.report.named += 1
            return
        if recorded_source(self.aggregates, key) is not None:
            self.report.already += 1
            return
        told = self._tell(scope, key)
        if told is None:
            return
        source, basis = told
        self.report.recorded[basis] = self.report.recorded.get(basis, 0) + 1
        if self.apply:
            self._record(ledger_row(key, source, basis, self.now().isoformat()))

    def _tell(self, scope: WorkspaceScope | None, key: str) -> tuple[str, str] | None:
        """The file's source and how it was told; None (counted) when neither its run nor its items tell one."""
        source = _run_source(self.aggregates, scope, self.bucket, key)
        if source is not None:
            return source, 'import_run'
        if self._items is None:
            self._items = item_sources(self.feedback)
        sources = self._items.get(f's3://{self.bucket}/{key}', set())
        if len(sources) == 1:
            return next(iter(sources)), 'items'
        if sources:
            self.report.ambiguous += 1
        else:
            self.report.unknown += 1
        return None

    def _record(self, row: dict[str, str]) -> None:
        try:
            self.aggregates.put_item(Item=row, ConditionExpression='attribute_not_exists(pk)')
        except ClientError as error:
            if not is_conditional_failure(error):
                raise
            self.report.skipped += 1


def main(argv: list[str] | None = None) -> int:
    parser = table_parser("Record the source of each JSON upload of before 8.00.00 (G92), for whole-source erasures")
    parser.add_argument('--raw-bucket', required=True, help='the raw data bucket (voc-raw-data-<account>-<region>)')
    args = parser.parse_args(argv)
    session = resolve_tables(args)
    dynamodb = session.resource('dynamodb')
    report = Sweep(session.client('s3'), args.raw_bucket, dynamodb.Table(args.aggregates_table),
                   dynamodb.Table(args.feedback_table), args.apply).run()
    mode = 'recorded' if args.apply else 'would record'
    by_basis = ', '.join(f'{basis} {count}' for basis, count in sorted(report.recorded.items())) or 'none'
    print(f'{report.listed} JSON uploads listed; {report.named} name their source; {report.already} recorded before; '
          f'{mode} ({LEDGER_PK}): {by_basis}; {report.skipped} skipped; {report.ambiguous} ambiguous and '
          f'{report.unknown} unknown (left for review); {report.other_folders} ws/ folders not a workspace id')
    return 0


if __name__ == '__main__':
    sys.exit(main())
