"""M4, the discard (docs/multi-workspace.md, "Rollback, the 30 days, the cleanup and the discard"): the operator
abandons the migration's copy before any cut-over. Default, still ``migrating`` and entered by nobody, is deleted
through the workspace's own hard delete (voc-workspace-delete, lambda/jobs/workspace_delete/); the deployment's own
data is never touched. A reviewed run (reviewed_run.py): a dry run's report, a second person's review, then an apply
of exactly what was reviewed.

**The refusals** (``refusal``), checked by the dry run and again by the apply, in this order, each named:

1. ``no_default``: no workspace holds the ``default`` slug;
2. ``already_discarded``: default's delete job is a discard's (requested before: the report gives its
   ``job_status``; a ``failed`` one is resumed, never requested again);
3. ``not_migrating``: it is not ``migrating`` (an active default is past the cut-over; a ``deleting`` one is
   already being deleted);
4. ``marked``: M3's mark exists (shared/migration_mark.py): past it, it is the cleanup's or forward-only, never a
   discard;
5. ``frozen``: M3's freeze row stands (shared/migration_freeze.py): a cut-over is under way;
6. ``migration_lock``: the migration lock is held by another (an M2 step, M3 ``migration-m3-``, an erasure of the
   deployment's scope): wait for it to end, then run the dry run again;
7. ``hard_delete_off``: the deployment has no delete job (``-c workspaceHardDelete``: the job and its
   ``WORKSPACE_HARD_DELETE`` are built only with it);
8. ``engineering_scope``: default is the engineering scope's own workspace (``ENGINEERING_WORKSPACE`` on the delete
   job names it): that is the cut-over's setting, so default is no longer a copy to discard (the route's delete may
   take it since 7.509.00; the discard does not);
9. ``engineering_copies_unreached``: the deployment has the engineering agents (its voc-engineering table) but its
   delete job cannot reach default's engineering copies (voc-engineering's ``WS#{d}#…``, voc-eng-workspace's
   ``ws/{d}/``, voc-agents' ``CONNECTIONS#{d}``, ``ISSUE_RUN#`` and ``ISSUE_TRIAGE#``), which a discard would leave
   behind for good: refused, fail closed. Deploy with ``-c discardWorkspace=<default's id>`` (lib/utils/
   discard-workspace.ts: the delete job's engineering grants for that one id, its ``DISCARD_ENGINEERING_WORKSPACE``),
   run the dry run again, and deploy without it once the discard has ended;
10. ``delete_running``: default already has a delete job that is not finished.

**The dry run** (no ``--apply``) writes nothing in the deployment. Its report (``--report``, by default under
``~/voc-migrate-reports/``) holds the step, default's id, what M2 recorded in default's own control partition (its
checkpoints, counted by table: ``records``) and the refusal if any, written with its sha256 beside it
(``<report>.sha256``, reviewed_run.py ``write_report``): that fixed text is what the reviewer reads.

**The apply** (``--apply --report <the reviewed report> --report-sha256 <its sha256, from the review's ticket>
--reviewer <the review's ticket id> --legal-basis <text> --confirm-slug default``): the review checked first
(reviewed_run.py ``check_apply``: the report unchanged since its dry run and the one the ticket's sha256 names, the
dry run of this step on this default, a ticket for the reviewer, a basis), then ``--confirm-slug default``,
then every refusal again, then shared/workspace_deletes.py ``request_discard``, which checks them once more in its
one transaction (the lock, the mark and the freeze as conditions of it) and invokes the job. Its result report is
written beside the reviewed one (``…-applied-<time>.json``), and the run is recorded in the deployment (voc-aggregates
``MIGRATION#runs``, as M2's and M3's) with the reviewer, the operator, the basis and the report's sha256. A discard
that committed but whose job could not start is reported as such (``discard_requested_not_started``, exit 2) and
recorded too: resume its job. One whose request answered an AWS error it could not settle (its transaction may have
committed) is reported as uncertain (``discard_outcome_unknown``, exit 2), saying how to read default's job row and
what to do for each answer, and recorded too (D4).

**Not yet for a real deployment:** the maintainers' agreement to this route (TENETS.md D1 and D5: the design routes
these deletes through ``voc-retention``) is a procedure, not a check this command makes.

What the discard leaves, and why: the job's own completed audit row and its job row (both kept for good, as every
hard delete's), and ``MIGRATION#runs`` (the deployment's record). ``SLUG#default`` is released at the job's end
(jobs/workspace_delete/sweeps.py ``_end_slug``, the owner's decision of 2026-12-09), so a later M2 can make a new
default; a rerun of the discard then reads ``no_default``. The maintainers' approval of a first real run is the runbook's (section 7), not this script's.

Exit status as M1's: 0 done (or would be), 1 refused (named), 2 an AWS error or a setup it cannot read.

Usage (from voc-datalake/, a clean checkout of the deployed release):
    .venv/bin/python scripts/workspaces/migrate_discard.py [--report PATH] [--prefix PREFIX] [--region REGION]
    .venv/bin/python scripts/workspaces/migrate_discard.py --apply --report PATH --report-sha256 SHA256
        --reviewer TICKET --legal-basis TEXT --confirm-slug default [--prefix PREFIX] [--region REGION]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Final

sys.path.insert(0, str(Path(__file__).resolve().parent))  # migrate_copy, migrate_default and reviewed_run, beside it

import script_paths  # noqa: F401 — first: lambda/ on sys.path, so a clean checkout starts (7.605.00)

# isort: split
import migrate_copy as m2  # this folder: M2's run record, its reporter and its lock reads
import reviewed_run
from botocore.exceptions import BotoCoreError, ClientError

from shared import migration_lock, workspace_deletes
from shared.engineering_scope import ENGINEERING_WORKSPACE_ENV
from shared.exceptions import ApiError, ServiceError
from shared.migration_freeze import FREEZE_KEY
from shared.migration_mark import MARK_KEY
from shared.workspace_ids import DEFAULT_WORKSPACE_SLUG, MIGRATING
from shared.ws_repo import WORKSPACE_FIELD, WorkspaceTable, scope_from_message

m1 = m2.m1  # scripts/workspaces/migrate_default.py, as M2 loaded it

DISCARD: Final = 'discard'
REPORT_NAME: Final = 'migrate-discard-m4'
#: The delete job's construct (lib/stacks/workspace-delete-worker.ts: ``WorkspaceDeleteWorker`` / ``Delete``).
DELETE_FUNCTION_LOGICAL_ID: Final = 'WorkspaceDeleteWorkerDelete'

NO_DEFAULT: Final = 'no_default'
DISCARDED: Final = 'already_discarded'
NOT_MIGRATING: Final = 'not_migrating'
MARKED: Final = 'marked'
FROZEN: Final = 'frozen'
LOCK_HELD: Final = 'migration_lock'
HARD_DELETE_OFF: Final = 'hard_delete_off'
ENGINEERING_SCOPE: Final = 'engineering_scope'
ENGINEERING_COPIES: Final = 'engineering_copies_unreached'
DELETE_RUNNING: Final = 'delete_running'
#: The delete job's engineering table's variable (jobs/workspace_delete/handler.py ``ENGINEERING_TABLE``), and M1's name
#: of the engineering agents' table among the family tables (migrate_default.py ``OPTIONAL_FAMILY_TABLES``).
ENGINEERING_TABLE_ENV: Final = 'ENGINEERING_TABLE'
ENGINEERING_FAMILY_TABLE: Final = 'voc-engineering'
REVIEW_REFUSED: Final = 'review_refused'
SLUG_NOT_CONFIRMED: Final = 'slug_not_confirmed'
REQUEST_REFUSED: Final = 'request_refused'
WOULD_DISCARD: Final = 'would_discard'
DISCARD_REQUESTED: Final = 'discard_requested'
#: Committed but its job not started (the invoke failed): resume it (POST /platform/workspaces/{d}/delete/resume).
DISCARD_NOT_STARTED: Final = 'discard_requested_not_started'
#: The request answered an AWS error it could not settle: it may or may not have committed.
DISCARD_OUTCOME_UNKNOWN: Final = 'discard_outcome_unknown'
OUTCOME_UNKNOWN_DETAIL: Final = (
    "the discard may or may not have been requested: read default's delete job row (voc-workspaces WSDELETE / {ws}). "
    'A discard row naming this report\'s sha256 was requested: resume it if it reads failed '
    '(POST /platform/workspaces/{ws}/delete/resume). No such row: nothing was requested; run the apply again (a '
    'migration lock this request kept frees itself an hour after it was taken)')
#: A delete job's statuses that are not finished (shared/workspace_deletes.py).
_UNFINISHED: Final = (workspace_deletes.WAITING, workspace_deletes.RUNNING, workspace_deletes.FAILED)
#: The report's fields an applied run's record keeps: what the run did and who reviewed it, never a report's content.
RUN_FIELDS: Final = ('step', 'status', 'outcome', 'reason', 'error_code', 'workspace_id', 'operator', 'reviewer',
                     'legal_basis', 'report_sha256', 'job_status')
#: The name an applied discard's run is recorded under in ``MIGRATION#runs`` (``{at}#{name}``), with default's id:
#: the run's record, not the lock's holder (each request's own token, on its job row).
RUN_HOLDER_PREFIX: Final = workspace_deletes.DISCARD_HOLDER_PREFIX
#: At most this many pages of default's control partition are counted for the report (each up to 1 MB of keys).
MAX_RECORD_PAGES: Final = 50


@dataclass(frozen=True)
class Store:
    """What the discard reads and writes, injected (tests pass stubs or moto; ``store_for`` wires boto3)."""

    #: The workspace the ``default`` slug's guard names, or None; a workspace's ``META``, or None.
    default_holder: Callable[[], str | None]
    meta: Callable[[str], Mapping[str, Any] | None]
    #: M3's mark and freeze rows (strongly consistent), or None.
    mark_row: Callable[[], Mapping[str, Any] | None]
    freeze_row: Callable[[], Mapping[str, Any] | None]
    #: The migration lock's live holder, or None (shared/migration_lock.py ``holder``).
    lock_holder: Callable[[], str | None]
    #: The delete job's environment (its function's configuration), or None when the deployment has no delete job.
    delete_job_env: Callable[[], Mapping[str, str] | None]
    #: A workspace's delete job row, or None.
    delete_job: Callable[[str], Mapping[str, Any] | None]
    #: What M2 recorded in default's control partition, counted by table (its checkpoint rows' keys).
    records: Callable[[str], Mapping[str, int]]
    #: Whether the deployment has the engineering agents (its voc-engineering table, M1's optional family table).
    engineering_deployed: Callable[[], bool]
    #: Who runs the apply, in S0's form.
    operator: Callable[[], str]
    #: shared/workspace_deletes.py ``request_discard`` on the deployment: the job as its view shows it.
    request: Callable[[str, workspace_deletes.DiscardRequest], Mapping[str, Any]]
    record_run: Callable[[str, Mapping[str, Any]], bool]


def refusal(store: Store) -> tuple[str | None, str | None]:
    """The first refusal that stands (the module docstring's order), and default's id as far as it was found."""
    ws = store.default_holder()
    if ws is None:
        return NO_DEFAULT, None

    def held_by_another() -> bool:
        held = store.lock_holder()
        return held is not None and not workspace_deletes.is_discard_holder(held, ws)

    def job_env(name: str) -> str | None:
        return (store.delete_job_env() or {}).get(name)

    # Each check in turn, the first that stands named: a later one is never read past an earlier refusal.
    checks: tuple[tuple[str, Callable[[], bool]], ...] = (
        (DISCARDED, lambda: workspace_deletes.is_discard(store.delete_job(ws) or {})),
        (NOT_MIGRATING, lambda: (store.meta(ws) or {}).get('status') != MIGRATING),
        (MARKED, lambda: store.mark_row() is not None),
        (FROZEN, lambda: store.freeze_row() is not None),
        (LOCK_HELD, held_by_another),
        (HARD_DELETE_OFF, lambda: job_env(workspace_deletes.HARD_DELETE_ENV) != 'true'),
        (ENGINEERING_SCOPE,
         lambda: job_env(ENGINEERING_WORKSPACE_ENV) == ws),
        # The discard reaches default's engineering copies only with -c discardWorkspace naming default's id: the job
        # then holds its engineering table and that one id (lib/utils/discard-workspace.ts); another id's reaches
        # only that id.
        (ENGINEERING_COPIES, lambda: store.engineering_deployed() and (
            not job_env(ENGINEERING_TABLE_ENV) or job_env(workspace_deletes.DISCARD_ENGINEERING_ENV) != ws)),
        (DELETE_RUNNING, lambda: (store.delete_job(ws) or {}).get('status') in _UNFINISHED),
    )
    return next((reason for reason, stands in checks if stands()), None), ws


@dataclass(frozen=True)
class Review:
    """The apply's reviewed inputs as given on the command line (reviewed_run.py checks them)."""

    report: Path
    reviewer: str | None
    legal_basis: str | None
    confirm_slug: str | None
    #: The report's sha256 as the review's ticket records it (``--report-sha256``).
    report_sha256: str | None = None


def _refused(report: Callable[..., dict[str, Any]], store: Store, reason: str | None,
             ws: str | None) -> dict[str, Any]:
    """A refusal's report; an earlier discard's names its job's status (what to do next: wait, or resume it)."""
    job = store.delete_job(ws) if reason == DISCARDED and ws is not None else None
    return report(m1.REFUSED, reason=reason, workspace_id=ws, **({'job_status': job.get('status')} if job else {}))


def dry_run_step(store: Store, now: Callable[[], datetime]) -> dict[str, Any]:
    """The dry run's report: the refusal, or what the discard would delete (nothing written)."""
    report = m2.Reporter(DISCARD, False, now)
    reason, ws = refusal(store)
    if reason is not None:
        return _refused(report, store, reason, ws)
    return report(m1.READY, outcome=WOULD_DISCARD, workspace_id=ws, records=dict(store.records(str(ws))))


def apply_step(store: Store, review: Review, now: Callable[[], datetime]) -> dict[str, Any]:
    """The apply's report: the review, the slug, every refusal again, then the request (the module docstring)."""
    report = m2.Reporter(DISCARD, True, now)
    operator = store.operator()
    ws = store.default_holder()
    try:
        reviewed = reviewed_run.check_apply(review.report, command=DISCARD, target=str(ws), reviewer=review.reviewer,
                                            operator=operator, legal_basis=review.legal_basis,
                                            reviewed_sha256=review.report_sha256)
    except reviewed_run.ApplyRefused as error:
        return report(m1.REFUSED, reason=REVIEW_REFUSED, detail=str(error), workspace_id=ws)
    if review.confirm_slug != DEFAULT_WORKSPACE_SLUG:
        return report(m1.REFUSED, reason=SLUG_NOT_CONFIRMED, workspace_id=ws)
    reason, ws = refusal(store)
    if reason is not None or ws is None:
        return _refused(report, store, reason, ws)
    record = reviewed_run.run_record(reviewed)
    try:
        job = store.request(ws, workspace_deletes.DiscardRequest(
            legal_basis=reviewed.legal_basis, operator=reviewed.operator, reviewer=reviewed.reviewer,
            report_sha256=reviewed.report_sha256))
    except ServiceError as error:
        # Committed, its job not started (the invoke failed): default reads `deleting` and its job `failed`, to
        # resume. Said and recorded as what it is, never as a refusal.
        done = report(m1.ERROR, outcome=DISCARD_NOT_STARTED, detail=str(error), workspace_id=ws, **record)
    except ApiError as error:
        return report(m1.REFUSED, reason=REQUEST_REFUSED, detail=str(error), workspace_id=ws, **record)
    except (ClientError, BotoCoreError) as error:
        # An AWS error the request could not settle: it may have committed (D4: recorded, never a refusal).
        done = report(m1.ERROR, outcome=DISCARD_OUTCOME_UNKNOWN, error_code=m1.s0.error_code(error),
                      detail=OUTCOME_UNKNOWN_DETAIL.format(ws=ws), workspace_id=ws, **record)
    else:
        done = report(m1.READY, outcome=DISCARD_REQUESTED, workspace_id=ws, job_status=job.get('status'), **record)
    done['run_recorded'] = store.record_run(RUN_HOLDER_PREFIX + ws, done)
    return done


# ── boto3 ──────────────────────────────────────────────────────────────────────────────────────────────────────

def control_records(workspaces: Any, ws: str, max_pages: int = MAX_RECORD_PAGES) -> dict[str, int]:
    """M2's records in default's control partition (``WS#{d}``, sort keys ``MIGRATION#{table}#…``), their keys only,
    counted by table; at most ``max_pages`` pages (``truncated`` counts 1 when there were more)."""
    counts: dict[str, int] = {}
    request: dict[str, Any] = {
        'KeyConditionExpression': 'pk = :pk AND begins_with(sk, :prefix)', 'ProjectionExpression': 'pk, sk',
        'ExpressionAttributeValues': {':pk': f'WS#{ws}', ':prefix': 'MIGRATION#'}, 'ConsistentRead': True}
    for _ in range(max_pages):
        page = workspaces.query(**request)
        for item in page.get('Items') or []:
            table = str(item.get('sk', '')).split('#')[1] if '#' in str(item.get('sk', '')) else ''
            counts[table] = counts.get(table, 0) + 1
        if 'LastEvaluatedKey' not in page:
            return counts
        request['ExclusiveStartKey'] = page['LastEvaluatedKey']
    counts['truncated'] = 1
    return counts


def _item(table: Any, key: Mapping[str, str]) -> Mapping[str, Any] | None:
    return table.get_item(Key=dict(key), ConsistentRead=True).get('Item')


def _delete_function(resources: list[dict[str, Any]]) -> str | None:
    return m1.lambda_function(resources, DELETE_FUNCTION_LOGICAL_ID)


def store_for(aws: Any, deployment: m1.Deployment, now: Callable[[], datetime] = m1.utc_now) -> Store:
    dynamodb = aws.resource('dynamodb')
    workspaces = dynamodb.Table(deployment.tables['workspaces'])
    aggregates = dynamodb.Table(deployment.family_tables['voc-aggregates'])
    lambda_client = aws.client('lambda')
    function = _delete_function(deployment.resources)

    def delete_job_env() -> Mapping[str, str] | None:
        if function is None:
            return None
        configuration = lambda_client.get_function_configuration(FunctionName=function)
        return dict((configuration.get('Environment') or {}).get('Variables') or {})

    def invoke(event: dict[str, Any]) -> None:
        lambda_client.invoke(FunctionName=function, InvocationType='Event', Payload=json.dumps(event).encode())

    def request(ws: str, discard: workspace_deletes.DiscardRequest) -> Mapping[str, Any]:
        # The deployment's own flag, read from its delete job by ``refusal`` just before: the library checks it too.
        os.environ[workspace_deletes.HARD_DELETE_ENV] = 'true' if (delete_job_env() or {}).get(
            workspace_deletes.HARD_DELETE_ENV) == 'true' else 'false'
        jobs = WorkspaceTable(scope_from_message({WORKSPACE_FIELD: ws}), aggregates)
        return workspace_deletes.request_discard(workspaces, aggregates, jobs, discard, invoke, now())

    return Store(
        default_holder=lambda: m1.slug_holder(workspaces, DEFAULT_WORKSPACE_SLUG),
        meta=lambda ws: m1.workspace_meta(workspaces, ws),
        mark_row=lambda: _item(workspaces, MARK_KEY), freeze_row=lambda: _item(workspaces, FREEZE_KEY),
        lock_holder=lambda: migration_lock.holder(aggregates, now()),
        delete_job_env=delete_job_env,
        delete_job=lambda ws: _item(workspaces, workspace_deletes.job_key(ws)),
        records=lambda ws: control_records(workspaces, ws),
        engineering_deployed=lambda: bool(deployment.family_tables.get(ENGINEERING_FAMILY_TABLE)),
        operator=lambda: m1.s0.applied_by(str(aws.client('sts').get_caller_identity()['Arn'])),
        request=request,
        record_run=lambda holder, report: m2.record_run(aggregates, holder, report, m1.checkout_version(),
                                                        now().isoformat(), RUN_FIELDS))


# ── The command line ───────────────────────────────────────────────────────────────────────────────────────────

def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="M4's discard of the migration's default copy (reviewed).")
    parser.add_argument('--apply', action='store_true',
                        help='request the discard (default: a dry run, nothing written in the deployment). Not yet '
                             "for a real deployment: the maintainers' agreement to this route (TENETS.md D1, D5) is a "
                             "procedure, not a check this command makes (docs/multi-workspace.md, \"What waits for the "
                             'maintainers")')
    parser.add_argument('--report-sha256', dest='report_sha256',
                        help="the apply: the report's sha256 as the review's ticket records it")
    parser.add_argument('--reviewer', help="the apply: the review's ticket id (for example CR-1234), never a person's name")
    parser.add_argument('--legal-basis', dest='legal_basis', help='the apply: why default is deleted (TENETS.md D5)')
    parser.add_argument('--confirm-slug', dest='confirm_slug', help='the apply: type default')
    parser.add_argument('--prefix', default='', help="the deployment's stack prefix")
    parser.add_argument('--region', default=None)
    parser.add_argument('--report', default=None,
                        help='the dry run: where to write its report; the apply: the reviewed report (required)')
    return parser.parse_args(argv)


def _report_path(options: argparse.Namespace, report: Mapping[str, Any]) -> Path:
    stamp = str(report['checked_at']).replace(':', '')
    if options.apply:
        reviewed = Path(options.report)
        return reviewed.with_name(f'{reviewed.stem}-applied-{stamp}.json')
    return Path(options.report) if options.report else m1.REPORTS_DIR / f'{REPORT_NAME}-{stamp}.json'


def _write(options: argparse.Namespace, report: Mapping[str, Any]) -> Path:
    """The report: a ready dry run's with its sha256 beside it, for the review (reviewed_run.py); any other as M1's."""
    path = _report_path(options, report)
    if options.apply or report.get('status') != m1.READY:
        return m1.write_report(report, path)
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    reviewed_run.write_report(path, report, command=DISCARD, target=str(report['workspace_id']))
    return path


def main(argv: list[str] | None = None) -> int:
    """Run the dry run or the apply on boto3 (M1's wiring), write the report on every outcome, print its outcome."""
    options = parse_args(argv)
    if options.apply and not options.report:
        print('--apply needs --report: the reviewed dry run report', file=sys.stderr)
        return 1
    context: dict[str, Any] = {'region': options.region, 'stacks': m1.deployment_stacks(options.prefix)}
    try:
        import boto3  # deferred: the module imports, and its tests run, with no AWS configuration

        context['commit'] = m1.checkout_commit()[0]
        aws = boto3.session.Session(region_name=options.region)
        context['region'] = aws.region_name
        store = store_for(aws, m1.read_deployment(aws, options.prefix))
        review = Review(Path(options.report or ''), options.reviewer, options.legal_basis, options.confirm_slug,
                        options.report_sha256)
        report = {**(apply_step(store, review, m1.utc_now) if options.apply else dry_run_step(store, m1.utc_now)),
                  **context}
    except m1.SetupError as error:
        report = {**m1.error_report(context, str(error)), 'step': DISCARD}
    except (ClientError, BotoCoreError) as error:
        report = {**m1.error_report(context, m1.s0.error_code(error)), 'step': DISCARD}
    print(f"{DISCARD}: {report['status']} {report.get('outcome') or report.get('reason') or ''}".rstrip())
    try:
        print('report: ' + m1.shown_path(_write(options, report)))
    except OSError as error:
        print(f'the report could not be written: {type(error).__name__}', file=sys.stderr)
        return 2
    return m1.exit_code(report)


if __name__ == '__main__':
    sys.exit(main())
