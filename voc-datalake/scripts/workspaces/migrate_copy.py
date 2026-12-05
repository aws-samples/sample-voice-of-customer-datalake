"""3h-M2, the copy into ``default`` (docs/multi-workspace.md, "The migration into `default` (3h-M0 to M4)", M2): its
steps, run by an operator one at a time. This slice, M2b, builds the first: ``create-default``.

``create-default`` makes ``default`` with status ``migrating`` (listed in the platform console, entered by nobody):
its slug guard, ``META``, the listing row and its audit row, in one transaction (shared/platform_workspaces.py
``create_default``); no member and no plugin (M2's member pass, M3's routes). In order:

1. the slug ``default``'s guard row is read: a workspace the migration made (``META`` status ``migrating``,
   ``created_by`` ``migration``) is this step's own, from an earlier run, and is reused; any other holder refuses
   (``default_taken``: the maintainers' call, as M1's precondition 4 says);
2. M1's dry run (scripts/workspaces/migrate_default.py) runs in this process from this checkout (it reads the
   migration's own default as holding the slug rightly); anything but ready refuses (``dry_run_refused``, each failed
   check named);
3. the deployment's first possible item time is read: the feedback table's creation time (``DescribeTable``), so
   ``default``'s ``created_at`` is backdated to it and an erasure's day walk of default (``WS#{ws}#DATE#{day}`` from
   the day before ``created_at``) reaches every copied item; a table restored from a backup (``RestoreSummary``) holds
   days older than its creation and refuses (``first_day_unknown``: the operator's call). It assumes every item came
   through the processor, which stamps the day it processed it: a table filled by an import from S3 or by a script
   that kept older days is not detected here, so M2's feedback copy refuses an item whose day is before default's
   first walk day (docs/multi-workspace.md, precondition 8's note). The backdated listing row is also why a
   deployment erasure's listing walk, which re-reads only rows created after it began, never misses default: every
   such erasure holds the migration lock from its first step to its last, and this step creates default under it;
4. with ``--apply`` only: the migration lock (shared/migration_lock.py) is taken as ``migration-m2-<run>`` (held by
   another: ``migration_lock``), the guard row is read again under it, default is created (or reused), and the lock is
   released whatever happened (a release that fails is said, ``lock_released: false``, the outcome kept: the lock
   frees itself once stale). Without ``--apply`` nothing is written (``would_create``).

Default's rows name the migration as their creator and actor, never the operator: a workspace's export copies its
``META`` and audit rows whole, and an operator's account is the deployment's. Who ran a create is in its report
(``operator``, as S0 records it: scripts/projects/switch_projects.py ``applied_by``, an account and a role, never a
person's name).

The report (``--report``, JSON, written on every outcome, readable by its operator alone; by default under
``~/voc-migrate-reports/``, as M1's) holds the step, its outcome, default's id and backdated ``created_at``, the dry
run's status and its failed checks' names, the region, the stacks, the checkout's commit and, for a create, the
operator: no sub, no name. Exit status as M1's: 0 done (or would be),
1 refused (named), 2 an AWS error or a setup it cannot read (named).

Usage (from voc-datalake/, a clean checkout of the deployed release):
    .venv/bin/python scripts/workspaces/migrate_copy.py create-default [--apply] [--prefix PREFIX] [--report PATH]
"""
from __future__ import annotations

import argparse
import secrets
import sys
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Final

sys.path.insert(0, str(Path(__file__).resolve().parent))  # migrate_default, beside this script

import migrate_default as m1  # this folder, on the path just above (it puts lambda/ and S0's folder there too)
from botocore.exceptions import BotoCoreError, ClientError

from shared import migration_lock
from shared.exceptions import ConflictError
from shared.platform_workspaces import create_default
from shared.workspace_ids import DEFAULT_WORKSPACE_SLUG

CREATE_DEFAULT: Final = 'create-default'
STEPS: Final = (CREATE_DEFAULT,)
#: The lock's holder for one run of an M2 step: ``migration-m2-`` and the run's id (M1's check, and an erasure that
#: waits, name the kind of holder by its prefix, never its id).
HOLDER_PREFIX: Final = f'{migration_lock.MIGRATION_HOLDER_PREFIX}m2-'

CREATED: Final = 'created'
REUSED: Final = 'reused'
WOULD_CREATE: Final = 'would_create'
DEFAULT_TAKEN: Final = 'default_taken'
DRY_RUN_REFUSED: Final = 'dry_run_refused'
FIRST_DAY_UNKNOWN: Final = 'first_day_unknown'
MIGRATION_LOCK: Final = 'migration_lock'


@dataclass(frozen=True)
class Store:
    """What the step reads and writes, injected (tests pass stubs or moto; ``main`` wires boto3)."""

    #: The workspace the ``default`` slug's guard names, or None (strongly consistent).
    default_holder: Callable[[], str | None]
    #: A workspace's ``META``, or None.
    meta: Callable[[str], Mapping[str, Any] | None]
    #: The deployment's first possible item time (ISO), or None when it cannot be known.
    first_item_time: Callable[[], str | None]
    #: Who runs the step, in S0's form.
    operator: Callable[[], str]
    take_lock: Callable[[str], None]
    release_lock: Callable[[str], None]
    #: Create default (its created_at) and return its id; ConflictError when the slug is taken.
    create: Callable[[str], str]


def own_default(store: Store) -> tuple[str | None, bool]:
    """The slug's holder, and whether it is the migration's own default (True with no holder: the slug is free)."""
    holder = store.default_holder()
    return holder, holder is None or m1.is_migrations_default(store.meta(holder))


def failed_checks(report: Mapping[str, Any]) -> list[str]:
    return [str(check.get('name')) for check in report.get('checks', []) if not check.get('passed')]


def new_holder() -> str:
    """This run's lock holder: the prefix and a random id, so two runs never share a holder (the lock lets its holder
    take it again, and a run's release would free another's)."""
    return HOLDER_PREFIX + secrets.token_hex(6)


def create_default_step(store: Store, dry_run: Callable[[], Mapping[str, Any]], *, apply: bool,
                        holder: str, now: Callable[[], datetime]) -> dict[str, Any]:
    """The step's report (the module docstring's order). ``dry_run``: M1's report (M1 reads the migration's own
    default as holding the slug rightly, migrate_default.py ``is_migrations_default``)."""
    def report(status: str, **more: Any) -> dict[str, Any]:
        return {'status': status, 'step': CREATE_DEFAULT, 'applied': apply, 'checked_at': now().isoformat(),
                'dry_run': {'status': checked.get('status'), 'refused': failed_checks(checked)}, **more}

    checked: Mapping[str, Any] = {}
    found, ours = own_default(store)
    if not ours:
        return report(m1.REFUSED, reason=DEFAULT_TAKEN, workspace_id=found)
    checked = dry_run()
    if checked.get('status') == m1.ERROR:
        return report(m1.ERROR, error_code=checked.get('error_code'))
    if checked.get('status') != m1.READY:
        return report(m1.REFUSED, reason=DRY_RUN_REFUSED)
    if found is not None:
        return report(m1.READY, outcome=REUSED, workspace_id=found)
    first = store.first_item_time()
    if first is None:
        return report(m1.REFUSED, reason=FIRST_DAY_UNKNOWN)
    if not apply:
        return report(m1.READY, outcome=WOULD_CREATE, created_at=first)
    try:
        store.take_lock(holder)
    except migration_lock.MigrationLockHeld:
        return report(m1.REFUSED, reason=MIGRATION_LOCK)
    released = False
    try:
        result = _create_under_lock(store, first, report)
    finally:
        released = _release(store, holder)
    # A release that failed hides nothing: the outcome stands, and the lock frees itself once stale.
    return result if released else {**result, 'lock_released': False}


def _release(store: Store, holder: str) -> bool:
    """Release the lock; False (said on stderr) when the release itself failed, so a create that succeeded is still
    reported as created."""
    try:
        store.release_lock(holder)
    except (ClientError, BotoCoreError) as error:
        print(f'the migration lock could not be released ({m1.s0.error_code(error)}): it frees itself once stale, an '
              "hour after it was taken; until then M1's precondition 7 refuses, so wait that long before a rerun",
              file=sys.stderr)
        return False
    return True


def _create_under_lock(store: Store, first: str, report: Callable[..., dict[str, Any]]) -> dict[str, Any]:
    """Under the lock: the guard read again (a default made meanwhile, ours or not), then the create."""
    found, ours = own_default(store)
    if found is not None:
        return report(m1.READY, outcome=REUSED, workspace_id=found) if ours else report(
            m1.REFUSED, reason=DEFAULT_TAKEN, workspace_id=found)
    try:
        made = store.create(first)
    except ConflictError:
        return report(m1.REFUSED, reason=DEFAULT_TAKEN)
    return report(m1.READY, outcome=CREATED, workspace_id=made, created_at=first, operator=store.operator())


# ── The AWS wiring (main) ────────────────────────────────────────────────────

def first_item_time(description: Mapping[str, Any]) -> str | None:
    """A table's creation time (``DescribeTable``'s ``Table``) as UTC ISO, or None for a table restored from a backup
    (it holds items older than itself) or one with no creation time."""
    if description.get('RestoreSummary'):
        return None
    created = description.get('CreationDateTime')
    return created.astimezone(UTC).isoformat() if isinstance(created, datetime) else None


def store_for(aws: Any, deployment: m1.Deployment, now: Callable[[], datetime] = m1.utc_now) -> Store:
    dynamodb = aws.resource('dynamodb')
    workspaces = dynamodb.Table(deployment.tables['workspaces'])
    aggregates = dynamodb.Table(deployment.family_tables['voc-aggregates'])
    feedback = deployment.family_tables['voc-feedback']

    return Store(
        default_holder=lambda: m1.slug_holder(workspaces, DEFAULT_WORKSPACE_SLUG),
        meta=lambda ws: m1.workspace_meta(workspaces, ws),
        first_item_time=lambda: first_item_time(aws.client('dynamodb').describe_table(TableName=feedback)['Table']),
        operator=lambda: m1.s0.applied_by(str(aws.client('sts').get_caller_identity()['Arn'])),
        take_lock=lambda holder: migration_lock.take(aggregates, holder, now()),
        release_lock=lambda holder: migration_lock.release(aggregates, holder, now()),
        create=lambda created_at: create_default(workspaces, created_at),
    )


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="The migration's copy into default, one step a run.")
    parser.add_argument('step', choices=STEPS)
    parser.add_argument('--apply', action='store_true', help='write (default: a dry run of the step, nothing written)')
    return m1.add_dry_run_arguments(parser, 'migrate-copy-m2-<step>').parse_args(argv)


def report_path(report: Mapping[str, Any], path: str | None, reports_dir: Path = m1.REPORTS_DIR) -> Path:
    if path:
        return Path(path)
    return reports_dir / f"migrate-copy-m2-{report['step']}-{str(report['checked_at']).replace(':', '')}.json"


def main(argv: list[str] | None = None) -> int:
    """Run the step on boto3 (M1's wiring), write the report on every outcome, print its outcome."""
    options = parse_args(argv)
    context: dict[str, Any] = {'region': options.region, 'stacks': m1.deployment_stacks(options.prefix)}
    holder = new_holder()

    def dry_run() -> Mapping[str, Any]:  # its own session and stack reads: M1's, unchanged (a few calls more)
        return m1.wired_dry_run(options, context)

    try:
        import boto3  # deferred: the module imports, and its tests run, with no AWS configuration

        context['commit'] = m1.checkout_commit()[0]  # in every report, a setup error's too, as M1's
        aws = boto3.session.Session(region_name=options.region)
        context['region'] = aws.region_name
        store = store_for(aws, m1.read_deployment(aws, options.prefix))
        report = {**create_default_step(store, dry_run, apply=options.apply, holder=holder, now=m1.utc_now),
                  **context}
    except m1.SetupError as error:
        report = {**m1.error_report(context, str(error)), 'step': options.step}
    except (ClientError, BotoCoreError) as error:
        report = {**m1.error_report(context, m1.s0.error_code(error)), 'step': options.step}
    except Exception as error:  # noqa: BLE001  anything else: its type only, exit 2
        report = {**m1.error_report(context, type(error).__name__), 'step': options.step}
    print(f"{report['step']}: {report['status']} {report.get('outcome') or report.get('reason') or ''}".rstrip())
    try:
        written = m1.write_report(report, report_path(report, options.report))
        print('report: ' + m1.shown_path(written))
    except OSError as error:
        print(f'the report could not be written: {type(error).__name__}', file=sys.stderr)
        return 2
    return m1.exit_code(report)


if __name__ == '__main__':
    sys.exit(main())
