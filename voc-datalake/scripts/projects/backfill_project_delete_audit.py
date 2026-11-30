"""Backfill the audit row of each finished project delete that has none (the owner's yes, 2026-11-29; CHANGELOG
7.199.00 and this script's release).

Since 7.199.00 a deployment project's delete writes its one ``AUDIT#delete`` row (``project#{id}``) at the decision,
and an admin's retry of a finished delete writes a lost one. A delete finished before then wrote its row last and
best effort, so some finished deletes have none. This script, once, for one deployment:

1. reads the deployment's project registry (``PROJECT_IDS`` / ``{id}``, which a delete never removes: a strongly
   consistent Query of its partition, paged) and each listed project's ``META``. A project made before 7.48.00 is
   listed there only once scripts/projects/backfill_review_registries.py has run (its marker; it lists a deleted
   project's tombstone too): run that first on such a deployment, else its finished deletes are not found;
2. reads the audit partition's project rows once (``recorded_projects``: any key, any time; not the delete's window
   around the finish, so an older row written long after its delete counts) and lists each finished delete
   (``status: deleted``) with none;
3. with ``--apply`` (and ``--operator``, who runs it: an id, never an email), writes only each missing row, marked as
   backfilled (``BACKFILL_REASON``): the delete's own ``deleted_at`` (in UTC, or ``unknown``), ``recorded_at`` the
   run, the operator as its actor.

DRY RUN BY DEFAULT: it reads, then prints the finished deletes with no row. Idempotent: each row is put only if
absent under its deterministic key, so a second run writes nothing and a run stopped midway and run again writes no
row twice. It never touches a project's data, a live project or a workspace's. Running ``--apply`` on a real
deployment is the owner's call; the dry run is read-only. How to run it, and where its table comes from: the shared
command line's docstring (scripts/projects/one_off_cli.py).
"""
from __future__ import annotations

import argparse
import sys
from collections.abc import Callable, Mapping
from functools import partial
from pathlib import Path
from typing import Any, Final

sys.path.insert(0, str(Path(__file__).resolve().parent))  # one_off_cli is here; it puts lambda/ on the path too

import one_off_cli
from boto3.dynamodb.conditions import Attr, Key

from shared.company_personas import is_company_container
from shared.delete_audit import AUDIT_PK
from shared.dynamo_paging import iter_query
from shared.project_delete_record import record_missing_project_delete
from shared.project_keys import DEPLOYMENT_PROJECT_REGISTRY_PK
from shared.project_writes import PROJECT_DELETED_STATUS, project_meta_key

#: The reason every row the backfill writes gives.
BACKFILL_REASON: Final = ('backfilled: the delete finished without its record (before 7.199.00); the actor is who ran '
                          'the backfill, not who deleted (unknown), and recorded_at is the run '
                          '(scripts/projects/backfill_project_delete_audit.py)')


def recorded_projects(table: Any) -> set[str]:
    """The deployment projects whose delete has an ``AUDIT#delete`` row, whatever its key or time: one paged, strongly
    consistent read of the audit partition (the project rows of the deployment kept), never a window around the
    finish, so an older row written long after its delete counts and is never doubled."""
    rows = iter_query(table, {'KeyConditionExpression': Key('pk').eq(AUDIT_PK), 'ConsistentRead': True,
                              'FilterExpression': Attr('kind').eq('project') & Attr('target.workspace').not_exists(),
                              'ProjectionExpression': '#target', 'ExpressionAttributeNames': {'#target': 'target'}})
    return {str(row['target'].get('project_id')) for row in rows if isinstance(row.get('target'), dict)}


def finished_without_a_row(table: Any) -> list[tuple[str, dict[str, Any]]]:
    """``(project id, its META)`` of each finished delete the registry lists that has no audit row (reads only)."""
    recorded = recorded_projects(table)
    found = []
    registry = iter_query(table, {'KeyConditionExpression': Key('pk').eq(DEPLOYMENT_PROJECT_REGISTRY_PK),
                                  'ConsistentRead': True, 'ProjectionExpression': 'sk'})
    for project_id in sorted({str(row.get('sk') or '') for row in registry}):
        if not project_id or '#' in project_id or is_company_container(project_id):
            continue
        meta = table.get_item(Key=project_meta_key(project_id, workspace=None), ConsistentRead=True).get('Item')
        if meta and meta.get('status') == PROJECT_DELETED_STATUS and project_id not in recorded:
            found.append((project_id, meta))
    return found


def backfill(table: Any, missing: list[tuple[str, dict[str, Any]]], actor: Mapping[str, str],
             report: Callable[[str], None] = print) -> int:
    """Write each missing row (put only if absent); answers how many this run wrote."""
    written = 0
    for project_id, meta in missing:
        # Looked up again before the write (put only if absent): a row written since the read, by an admin's retry of
        # the delete, is reported, never doubled.
        wrote = record_missing_project_delete(table, project_id, meta, actor=actor, reason=BACKFILL_REASON)
        written += int(wrote)
        report(f'{project_id}: {"recorded" if wrote else "already recorded meanwhile"}')
    return written


def run(table: Any, *, apply: bool, operator: str | None = None,
        report: Callable[[str], None] = print) -> tuple[list[tuple[str, dict[str, Any]]], int]:
    """Find, and with ``apply`` (which needs ``operator``) write; answers what was found and how many were written."""
    actor = one_off_cli.operator_actor(operator) if apply else None
    missing = finished_without_a_row(table)
    written = backfill(table, missing, actor, report) if actor else 0
    return missing, written


def summary(missing: list[tuple[str, dict[str, Any]]], apply: bool, written: int) -> str:
    """The project ids found, then the count (ids only, never a META's content)."""
    lines = [f'{project_id}: finished {meta.get("deleted_at") or "at an unknown time"}, no audit row'
             for project_id, meta in missing]
    outcome = f'{written} recorded' if apply else 'none written (dry run; --apply --operator ID writes them)'
    return '\n'.join([*lines, f'{len(missing)} finished delete(s) with no audit row; {outcome}'])


#: ``--apply``, the one option the backfill adds to one_off_cli.COMMON_OPTIONS.
OPTIONS: Final = (('--apply', {'action': 'store_true', 'help': 'write the missing rows, marked as backfilled'}),)


def _act(table: Any, options: argparse.Namespace) -> str:
    missing, written = run(table, apply=options.apply, operator=options.operator)
    return summary(missing, options.apply, written)


#: What the command line's help says.
DESCRIPTION: Final = 'Backfill the audit row of finished project deletes that have none.'
#: The command line (one_off_cli ``parse``: ``--apply`` needs a valid ``--operator``), as ``main`` reads it: the
#: tests' handle on it.
parse_args = partial(one_off_cli.parse, DESCRIPTION, OPTIONS)


def main(argv: list[str] | None = None) -> int:
    """Find, and with ``--apply`` write, on the table the options name (one_off_cli ``main``)."""
    return one_off_cli.main(DESCRIPTION, OPTIONS, argv, _act)


if __name__ == '__main__':
    raise SystemExit(main())
