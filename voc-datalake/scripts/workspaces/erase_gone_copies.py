"""The owner's item 1 of 12-15, release (ii): the operator's command that starts voc-retention's ``erase_gone_copies``
(lambda/jobs/retention/gone_copies.py), which deletes default's copy of a source M3's delta recorded as gone only when
a deployment erasure tombstone covers that source. Every delete it makes is the owner's to start, by hand, on a
deployment; nothing here deletes anything itself.

    python3 scripts/workspaces/erase_gone_copies.py erase-gone-copies --delta <pass> [--apply --legal-basis <text>]
    python3 scripts/workspaces/erase_gone_copies.py erase-gone-status --job <eg_ id>

Run it between M3's run that stopped on ``objects_gone`` (its freeze lifted) and the next M3 run
(docs/multi-workspace.md, M3's delta; ``--delta``: the delta pass, the ``freeze_holder`` that run's report names).

Opening checks, before anything is written (each refusal by name): M3's freeze row is not standing (``frozen``), the
``default`` slug names a workspace (``no_default``) that is still ``migrating`` (``default_not_migrating``), the pass is
one plain token (``bad_delta``) that an M3 run recorded (``delta_not_recorded``: no checkpoint of it in default's
partition, read by its own keys; 7.612.00); an apply also needs a legal basis (``no_legal_basis``: shared/legal_basis.py
``required_legal_basis``, at most 300 characters and no personal data, since it is kept on the job row and every
tombstone) and voc-retention at 7.611.0 or later (``retention_too_old``: an older worker ignores the mode) found in the
stacks (``no_retention``).

A dry run (the default) reads M3's records, the deployment's tombstones and its whole-source erasures' run rows, and
counts, per family, the gone keys, those a tombstone covers (``would_erase``: what an apply's job may delete,
before its own check of each source and copy), those only a whole-source erasure's run covers
(``would_erase_if_copied_before_its_run``), the labelled ones nothing covers and the unlabelled ones; it writes
nothing and names no key. Its read stops at ``--max-pages`` records (``more``: the counts so far).

An apply counts the same, then puts the job's row in default's erasure job partition (``WS#{d}#JOB#erasure`` /
``eg_<12 hex>``, ``queued``, the legal basis, the operator, the delta pass) and invokes voc-retention asynchronously
with ``{'mode': 'erase_gone_copies', 'workspace_id', 'delta', 'job_id'}``. The job runs in the worker (its row says
how it ends); this command does not wait for it. A failed invoke fails the row it put (only while still queued) and
says so (``invoke_failed``, ``job_failed``). ``job_failed: false`` (the worker may have taken the event before the
answer was lost): read ``erase-gone-status`` first, and apply again only once it reads ``failed``. The applied run
is recorded in ``MIGRATION#runs`` with its operator, the report saying whether it could be.

``erase-gone-status --job <id>`` reads that job's row, read only: its status (``queued``, ``running``, ``completed``,
``failed``), its counts and its error (by type, never a key). A job the worker refused at its start reads ``failed``,
``Stopped: <reason>``; one still ``queued`` minutes after the apply was never run (check the worker's version).
"""
from __future__ import annotations

import json
import re
import sys
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Final

sys.path.insert(0, str(Path(__file__).resolve().parent))  # migrate_copy and its modules, beside this script

import migrate_copy as m2  # this folder: M2's steps (the reporter, the wiring, the run record)
import migrate_hold_alarm as hold_alarm  # this folder: voc-retention's logical id in the stacks
from botocore.exceptions import BotoCoreError, ClientError

from jobs.retention import gone_copies
from shared import gone_labels, migration_lock
from shared.erasure_jobs import job_key
from shared.legal_basis import required_legal_basis
from shared.migration_freeze import deployment_frozen
from shared.workspace_ids import DEFAULT_WORKSPACE_SLUG
from shared.ws_repo import scope_from_message

m1 = m2.m1  # scripts/workspaces/migrate_default.py, as M2 loaded it

STEP: Final = 'erase-gone-copies'
STATUS_STEP: Final = 'erase-gone-status'
NO_JOB: Final = 'no_job'
BAD_JOB: Final = 'bad_job'
#: What the status step reads of the job's row (its outcome and counts, never a key).
JOB_FIELDS: Final = ('status', 'error', 'delta', 'created_at', 'started_at', 'finished_at', 'progress_at', 'phase',
                     *gone_copies.COUNTERS)
REPORT_NAME: Final = 'migrate-erase-gone-copies'
FROZEN: Final = 'frozen'
NO_DEFAULT: Final = 'no_default'
DEFAULT_NOT_MIGRATING: Final = 'default_not_migrating'
NO_LEGAL_BASIS: Final = 'no_legal_basis'
NO_RETENTION: Final = 'no_retention'
RETENTION_TOO_OLD: Final = 'retention_too_old'
BAD_DELTA: Final = 'bad_delta'
#: (7.612.00) The pass is well formed but no M3 run recorded it (no checkpoint of it in default's partition).
DELTA_NOT_RECORDED: Final = 'delta_not_recorded'
INVOKE_FAILED: Final = 'invoke_failed'
WOULD_ERASE: Final = 'would_erase'
STARTED: Final = 'started'
#: The first release whose voc-retention runs the mode (an older one ignores it, its job row left queued).
RETENTION_RUNS_THE_MODE: Final = (7, 611, 0)
RUN_FIELDS: Final = ('step', 'status', 'outcome', 'reason', 'error_code', 'workspace_id', 'created_at', 'operator',
                     'job_id', 'delta', 'families')
_VERSION: Final = re.compile(r'\A(\d+)\.(\d+)\.(\d+)\Z')


@dataclass(frozen=True)
class Store:
    """What the command reads and writes, each injected (``store_for`` wires boto3)."""

    #: The opening's reads, in its order: the freeze row, the slug's workspace, that workspace's META.
    frozen: Callable[[], bool] = lambda: False
    #: voc-retention's function name and the APP_VERSION it carries (None: not found in the stacks).
    retention: Callable[[], tuple[str, str | None] | None] = lambda: None
    default_holder: Callable[[], str | None] = lambda: None
    #: The dry run's count (``counted``): the default, the pass, the record cap.
    counted: Callable[[str, str, int], dict[str, Any]] = lambda _ws, _delta, _cap: {'families': {}, 'more': False}
    meta: Callable[[str], Mapping[str, Any] | None] = lambda _ws: None
    operator: Callable[[], str] = lambda: ''
    put_job: Callable[[Mapping[str, Any]], None] = lambda _row: None
    invoke: Callable[[str, Mapping[str, Any]], None] = lambda _function, _event: None
    #: The job's queued row failed with why (``invoke_failed``), only while still queued: whether it was.
    fail_job: Callable[[str, str, str], bool] = lambda _ws, _job, _why: True
    #: The job's row (None: not there), read only.
    job: Callable[[str, str], Mapping[str, Any] | None] = lambda _ws, _job: None
    new_job_id: Callable[[], str] = lambda: 'eg_' + m2.secrets.token_hex(6)
    record_run: Callable[[str, Mapping[str, Any]], bool] = lambda _holder, _report: True
    #: Whether M3 recorded the pass (``pass_recorded``: its checkpoint of any family in default's
    #: partition). Unwired reads no pass as recorded, so the command refuses ``delta_not_recorded``.
    pass_recorded: Callable[[str, str], bool] = lambda _ws, _delta: False


def runs_the_mode(version: str | None) -> bool:
    """Whether a voc-retention at ``version`` (its APP_VERSION) runs the mode: a plain ``x.y.z`` at 7.611.0 or later;
    anything else (none, unreadable, a suffix) does not."""
    found = _VERSION.match(version or '')
    return found is not None and tuple(int(part) for part in found.groups()) >= RETENTION_RUNS_THE_MODE


def opening(store: Store, delta: str) -> str | dict[str, str]:
    """The migrating default's id, else the refusal's reason (``{'reason': ...}``), read before any write: the freeze
    first, then the slug's workspace and its status (none read under the freeze), then (7.612.00) that M3 recorded
    the pass there (``delta_not_recorded``)."""
    frozen = store.frozen()
    ws = None if frozen else store.default_holder()
    status = (store.meta(ws) or {}).get('status') if ws is not None else None
    reason = (FROZEN if frozen else NO_DEFAULT if ws is None
              else None if status == 'migrating' else DEFAULT_NOT_MIGRATING)
    if reason is not None or ws is None:
        return {'reason': reason or NO_DEFAULT}
    return ws if store.pass_recorded(ws, delta) else {'reason': DELTA_NOT_RECORDED, 'workspace_id': ws}


def job_row(ws: str, job_id: str, *, delta: str, legal_basis: str, operator: str, at: str) -> dict[str, Any]:
    """The job's queued row in default's erasure job partition: what it runs and why, who started it, never a key."""
    return {**job_key(job_id, scope_from_message({'workspace_id': ws})), 'job_id': job_id, 'status': 'queued',
            'workspace_id': ws, 'kind': gone_copies.MODE, 'delta': delta, 'legal_basis': legal_basis,
            'started_by': operator, 'created_at': at}


def erase_gone_copies_step(store: Store, *, apply: bool, delta: str, legal_basis: str, holder: str,
                           now: Callable[[], datetime], max_pages: int) -> dict[str, Any]:
    """The command's one run (the module docstring); an applied run's report recorded (``record_run``)."""
    report = _run(store, apply=apply, delta=delta, legal_basis=legal_basis, now=now, max_pages=max_pages)
    return {**report, 'run_recorded': store.record_run(holder, report)} if apply else report


def _run(store: Store, *, apply: bool, delta: str, legal_basis: str, now: Callable[[], datetime],
         max_pages: int) -> dict[str, Any]:
    report = m2.Reporter(STEP, apply, now)
    bad, basis = _arguments(delta, legal_basis, apply=apply)
    if bad is not None:
        return report(m1.REFUSED, reason=bad)
    try:
        found = opening(store, delta)
        if not isinstance(found, str):
            return report(m1.REFUSED, delta=delta, **found)
        ws = found
        counts = store.counted(ws, delta, max_pages)
        shown = {'workspace_id': ws, 'delta': delta, 'families': counts['families'], 'more': counts['more']}
        if not apply:
            return report(m1.READY, outcome=WOULD_ERASE, **shown)
        retention = store.retention()
        function, refused = _worker_refused(retention)
        if refused is not None:
            return report(m1.REFUSED, **refused, **shown)
        operator, job_id = store.operator(), store.new_job_id()
        store.put_job(job_row(ws, job_id, delta=delta, legal_basis=basis, operator=operator,
                              at=now().isoformat()))
    except (ClientError, BotoCoreError) as error:
        return report(m1.ERROR, error_code=m1.s0.error_code(error), delta=delta)
    except (gone_copies.RecordMissing, gone_labels.TombstonesUnreadable, gone_labels.SourceRunsTooMany) as error:
        return report(m1.ERROR, error_code=type(error).__name__, delta=delta)
    try:
        store.invoke(function, {'mode': gone_copies.MODE, 'workspace_id': ws, 'delta': delta, 'job_id': job_id})
    except (ClientError, BotoCoreError) as error:
        return report(m1.ERROR, reason=INVOKE_FAILED, error_code=m1.s0.error_code(error), job_id=job_id,
                      operator=operator, job_failed=_failed(store, ws, job_id), **shown)
    return report(m1.READY, outcome=STARTED, job_id=job_id, operator=operator, **shown)


#: What ``counted`` reports per family.
DRY_RUN_COUNTS: Final = ('gone', 'would_erase', 'would_erase_if_copied_before_its_run', 'gone_not_erased',
                          'gone_unlabelled')


def counted(workspaces: Any, aggregates: Any, ws: str, delta: str, max_records: int) -> dict[str, Any]:
    """The dry run, read only, by the mode's own readers (gone_copies.py ``records``, ``candidates``; the rule's
    ``erased_ids``, ``source_runs``, shared/gone_labels.py):
    per family, M3's gone keys of the pass (``gone``), those an erasure or a
    retention tombstone covers (``would_erase``, before the job's own check of each source, copy and time), those only a
    whole-source erasure's run under their source covers (``would_erase_if_copied_before_its_run``: the job checks
    the copy's time, the dry run does not), the labelled ones nothing covers and the unlabelled ones; ``more`` when
    ``max_records`` records were read before the end (the counts so far).
    Never a key."""
    scope = scope_from_message({'workspace_id': ws})
    runs = gone_labels.source_runs(aggregates)
    families: dict[str, dict[str, int]] = {}
    read = 0
    for family in gone_copies.FAMILIES:
        counts: dict[str, int] = dict.fromkeys(DRY_RUN_COUNTS, 0)
        families[family] = counts
        for _page, _part, sources in gone_copies.records(workspaces, ws, family, delta, (1, 0)):
            if read >= max_records:
                return {'families': families, 'more': True}
            read += 1
            found, unlabelled = gone_copies.candidates(family, sources, scope)
            covered = gone_labels.erased_ids(aggregates, [label for _s, label, _c in found if label is not None])
            counts['gone'] += len(sources)
            counts['gone_unlabelled'] += unlabelled
            for source, label, _copy in found:
                by_run = any(source.startswith(run.prefixes) for run in runs)
                verdict = ('would_erase' if label is not None and label in covered
                           else 'would_erase_if_copied_before_its_run' if by_run
                           else 'gone_not_erased' if label is not None else 'gone_unlabelled')
                counts[verdict] += 1
    return {'families': families, 'more': False}


def pass_recorded(workspaces: Any, ws: str, delta: str) -> bool:
    """(7.612.00) Whether M3's delta pass ``delta`` recorded its object half in default's partition: its checkpoint
    of any family (gone_copies.py ``CHECKPOINT_SK``, the key the job reads), each read by its own key, strongly
    consistent, its key alone. A pass no M3 run walked has none: refused ``delta_not_recorded``, never a count of
    nothing. Recorded, not done: a pass M3 may stop on ``objects_gone`` has every walk done (M3's verify refuses
    ``delta_not_done`` before), and the job reads only the pages each checkpoint counts."""
    return any(workspaces.get_item(Key={'pk': f'WS#{ws}', 'sk': gone_copies.CHECKPOINT_SK.format(family=family,
                                                                                               delta=delta)},
                                   ConsistentRead=True, ProjectionExpression='pk').get('Item') is not None
               for family in gone_copies.FAMILIES)


def _arguments(delta: str, legal_basis: str, *, apply: bool) -> tuple[str | None, str]:
    """The arguments' refusal (``bad_delta``; an apply's ``no_legal_basis``), else None and the basis as kept."""
    if not gone_copies.PASS_RE.match(delta):
        return BAD_DELTA, ''
    if not apply:
        return None, ''
    try:
        return None, required_legal_basis(legal_basis)
    except ValueError:
        return NO_LEGAL_BASIS, ''


def _worker_refused(retention: tuple[str, str | None] | None) -> tuple[str, dict[str, Any] | None]:
    """The worker's function name and why it cannot run the mode (``no_retention``; ``retention_too_old`` with its
    version), or None when it can."""
    if retention is None:
        return '', {'reason': NO_RETENTION}
    if not runs_the_mode(retention[1]):
        return retention[0], {'reason': RETENTION_TOO_OLD, 'retention_version': retention[1]}
    return retention[0], None


def _failed(store: Store, ws: str, job_id: str) -> bool:
    """The queued row of a job whose invoke failed, failed with why (``invoke_failed``); whether it was."""
    try:
        return store.fail_job(ws, job_id, f'Stopped: {INVOKE_FAILED}')
    except (ClientError, BotoCoreError):
        return False


def status_step(store: Store, *, job_id: str, now: Callable[[], datetime]) -> dict[str, Any]:
    """The status step (the module docstring): the job's row as read now, its outcome and counts only."""
    report = m2.Reporter(STATUS_STEP, False, now)
    if not gone_copies.JOB_ID_RE.match(job_id):
        return report(m1.REFUSED, reason=BAD_JOB)
    try:
        ws = store.default_holder()
        row = None if ws is None else store.job(ws, job_id)
    except (ClientError, BotoCoreError) as error:
        return report(m1.ERROR, error_code=m1.s0.error_code(error), job_id=job_id)
    if ws is None:
        return report(m1.REFUSED, reason=NO_DEFAULT, job_id=job_id)
    if row is None:
        return report(m1.REFUSED, reason=NO_JOB, workspace_id=ws, job_id=job_id)
    job = {name: row[name] for name in JOB_FIELDS if row.get(name) is not None}
    return report(m1.READY, outcome=str(row.get('status')), workspace_id=ws, job_id=job_id, job=job)


def fail_job(aggregates: Any, ws: str, job_id: str, why: str, at: str) -> bool:
    """The job's row failed with ``why``, only while still queued (the worker may have claimed it: then it stands)."""
    try:
        aggregates.update_item(Key=job_key(job_id, scope_from_message({'workspace_id': ws})),
                               UpdateExpression='SET #s = :failed, #e = :why, finished_at = :at',
                               ConditionExpression='#s = :queued',
                               ExpressionAttributeNames={'#s': 'status', '#e': 'error'},
                               ExpressionAttributeValues={':failed': 'failed', ':why': why, ':at': at,
                                                          ':queued': 'queued'})
    except ClientError as error:
        if m1.s0.error_code(error) == 'ConditionalCheckFailedException':
            return False
        raise
    return True


def read_job(aggregates: Any, ws: str, job_id: str) -> Mapping[str, Any] | None:
    """The job's row, strongly consistent, ``JOB_FIELDS`` only."""
    names = {f'#a{n}': name for n, name in enumerate(JOB_FIELDS)}
    return aggregates.get_item(Key=job_key(job_id, scope_from_message({'workspace_id': ws})), ConsistentRead=True,
                               ProjectionExpression=', '.join(names), ExpressionAttributeNames=names).get('Item')


def put_job(aggregates: Any, row: Mapping[str, Any]) -> None:
    """The job's row, on a new key only (a job id is drawn once)."""
    aggregates.put_item(Item=dict(row), ConditionExpression='attribute_not_exists(pk)')


def retention_function(aws: Any, resources: list[dict[str, Any]]) -> tuple[str, str | None] | None:
    """voc-retention in the stacks (its logical id, as the hold alarm finds it) and the APP_VERSION it carries."""
    name = hold_alarm.physical_id(resources, 'AWS::Lambda::Function', hold_alarm.WORKER_LOGICAL_PREFIX)
    if name is None:
        return None
    config = aws.client('lambda').get_function_configuration(FunctionName=name)
    return name, config.get('Environment', {}).get('Variables', {}).get('APP_VERSION')


def store_for(aws: Any, deployment: Any, now: Callable[[], datetime] = m1.utc_now) -> Store:
    """The command's store on boto3 (M1's deployment: its tables and stacks)."""
    dynamodb = aws.resource('dynamodb')
    workspaces = dynamodb.Table(deployment.tables['workspaces'])
    aggregates = dynamodb.Table(deployment.family_tables['voc-aggregates'])
    return Store(
        frozen=lambda: deployment_frozen(workspaces),
        default_holder=lambda: m1.slug_holder(workspaces, DEFAULT_WORKSPACE_SLUG),
        meta=lambda ws: m1.workspace_meta(workspaces, ws),
        counted=lambda ws, delta, cap: counted(workspaces, aggregates, ws, delta, cap),
        pass_recorded=lambda ws, delta: pass_recorded(workspaces, ws, delta),
        retention=lambda: retention_function(aws, deployment.resources),
        put_job=lambda row: put_job(aggregates, row),
        invoke=lambda function, event: aws.client('lambda').invoke(
            FunctionName=function, InvocationType='Event', Payload=json.dumps(event).encode()),
        fail_job=lambda ws, job_id, why: fail_job(aggregates, ws, job_id, why, now().isoformat()),
        job=lambda ws, job_id: read_job(aggregates, ws, job_id),
        operator=lambda: m1.s0.applied_by(str(aws.client('sts').get_caller_identity()['Arn'])),
        record_run=lambda holder, report: m2.record_run(aggregates, holder, report, m1.checkout_version(),
                                                        now().isoformat(), RUN_FIELDS))


def main(argv: list[str] | None = None) -> int:
    """Run the command on boto3 (M1's wiring), write the report on every outcome, print its outcome."""
    parser = m2.step_arguments("Start voc-retention's deletes of default's copies of erased sources.",
                               (STEP, STATUS_STEP), REPORT_NAME)
    parser.add_argument('--delta', default='', help="the delta pass: the freeze_holder M3's stopped run names")
    parser.add_argument('--job', default='', help='the job an apply started (erase-gone-status)')
    parser.add_argument('--legal-basis', default='', help='why these copies go (required with --apply)')
    options = parser.parse_args(argv)
    context: dict[str, Any] = {'region': options.region, 'stacks': m1.deployment_stacks(options.prefix)}
    holder = f'{migration_lock.MIGRATION_HOLDER_PREFIX}m3-erase-{m2.secrets.token_hex(6)}'

    def run(aws: Any) -> dict[str, Any]:
        store = store_for(aws, m1.read_deployment(aws, options.prefix))   # the one store either step reads
        if options.step == STATUS_STEP:
            return status_step(store, job_id=options.job, now=m1.utc_now)
        return erase_gone_copies_step(store, apply=options.apply, delta=options.delta, legal_basis=options.legal_basis,
                                      max_pages=options.max_pages, now=m1.utc_now, holder=holder)

    return m2.run_and_report(options, context, run, REPORT_NAME)


if __name__ == '__main__':
    sys.exit(main())
