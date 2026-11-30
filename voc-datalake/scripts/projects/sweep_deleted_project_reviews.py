"""Sweep the review links and comment threads that deleted projects left behind (7.200.00; CHANGELOG 7.148.00 and
7.200.00, "Upgrade notes").

Since 7.148.00 a project's delete removes its review links, and since 7.200.00 its comment threads
(shared/comment_series_delete.py). A project deleted before either release left them: its links' registry rows
(``DOCSHARE_IDS`` / ``{share id}``, no ``ttl``: each keeps the link's raw id, the secret its URL carries), any link row
not yet expired (``DOCSHARE#{id}`` / ``META``), and each commented series' threads (``DCOMMENTS#{project}#{series}``:
the reviewers' names, addresses and words) with its registry row (``COMMENT_SERIES_IDS`` / ``{project}#{series}``).
This script, once, for one deployment:

1. reads both registries (strongly consistent Queries of their two partitions, paged) and, for every project they
   name, its ``META`` (a strongly consistent GetItem): the projects whose ``META`` is missing or a tombstone
   (``shared/project_writes.py`` ``is_project_tombstone``: a finished or a stopped delete) are the deleted ones;
2. lists each deleted project's leftovers: its links (the registry's rows and its series' pointers,
   ``shared/document_share.py`` ``deployment_project_links``), whether each link row is still there, and each series
   with its thread count;
3. with ``--apply``, first gives a project with no ``META`` a tombstone one (put if absent: the delete's fence, so a
   thread still in flight is refused, as for any deleted project), then removes them as the project's delete does
   today, in its order: each link recorded first
   (``AUDIT#delete`` kind ``review_link``, the project and a digest of the link's id, never the id), then its row, its
   series' pointer and its registry row; then each series recorded once (kind ``comment_series``, with
   ``threads_deleted``), its comment partition, then its registry row last. Every row it writes names the sweep
   (``SWEEP_REASON``; the actor is ``system``).

It finds what the registries name: on a deployment made before 7.48.00, run
scripts/projects/backfill_review_registries.py first (its marker says the registries are complete), else a link or
a series made before then and never listed is not found.

DRY RUN BY DEFAULT: it reads, then prints what it would remove. Idempotent: a second run removes nothing more (with ``--include-missing-meta`` it finds nothing; without it the
projects with no ``META`` are listed again; each record
is ``record_delete_once``'s, put if absent, so a run stopped midway and run again writes no second row). It never
touches a live project's links or threads, a workspace's (their own partitions, ``WS#{ws}#…``), or anything else.
Running ``--apply`` on a real deployment is the owner's call; the dry run is read-only. ``--apply`` acts on what its
own read found. A tombstone is permanent, so a tombstoned project's leftovers are always swept. A project with no
``META`` at all is only listed unless ``--include-missing-meta``: a project bundle's import lists a project's series
before it writes its ``META`` (scripts/project_bundle/importer.py), so such a project may be one being imported, and
its tombstone (``fence``) would stop the import; pass the flag only when no import runs. A project whose delete is
still running is swept alike (both are idempotent; the delete's records, or the sweep's, are the ones written first).

Usage (from voc-datalake/):
    .venv/bin/python scripts/projects/sweep_deleted_project_reviews.py [--stack VocCoreStack] [--region us-west-2]
    .venv/bin/python scripts/projects/sweep_deleted_project_reviews.py --projects-table NAME --apply
Table name: the flag, else the PROJECTS_TABLE environment, else the core stack's ProjectsTableName output.
"""
from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Final

# `lambda/`, so the keys, the rows and the deletes are the ones the project's delete uses.
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'lambda'))

from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

from shared.aws import is_conditional_check_failure
from shared.comment_series_delete import delete_deployment_series
from shared.company_personas import is_company_container
from shared.delete_audit import record_delete_once
from shared.document_comments import COMMENT_SK_PREFIX
from shared.document_share import ProjectLink, delete_deployment_link, deployment_project_links
from shared.dynamo_paging import iter_query
from shared.project_keys import (
    DEPLOYMENT_LINK_REGISTRY_PK,
    DEPLOYMENT_SERIES_REGISTRY_PK,
    comments_pk,
    review_link_key,
    series_registry_ids,
)
from shared.project_writes import (
    PROJECT_DELETED_STATUS,
    PROJECT_DELETION_ATTRIBUTE,
    is_project_tombstone,
    project_meta_key,
)
from shared.review_share_audience import is_share_id
from shared.silver_provenance import SYSTEM_ACTOR
from shared.timestamps import now_iso

#: The reason every record the sweep writes gives.
SWEEP_REASON: Final = ('swept: left by a project deleted before its delete removed review links and threads '
                       '(scripts/projects/sweep_deleted_project_reviews.py)')
#: The core stack's output naming voc-projects (core-stack.ts).
TABLE_OUTPUT: Final = 'ProjectsTableName'


@dataclass
class Leftovers:
    """What one deleted project left: its links (and whether each link row is still there) and its series' threads."""

    project_id: str
    links: list[ProjectLink] = field(default_factory=list)
    live_link_rows: int = 0
    threads: dict[str, int] = field(default_factory=dict)
    #: No ``META`` at all (not a tombstone): removed only with ``--include-missing-meta`` (the module docstring).
    meta_missing: bool = False
    #: Its ``META`` appeared (a live one) between the read and the fence: not swept (``sweep``).
    skipped: bool = False


def registry_projects(table: Any) -> tuple[dict[str, set[str]], set[str]]:
    """``(series by project, every project named)`` from both registries (their two partitions, paged)."""
    series: dict[str, set[str]] = {}
    named: set[str] = set()
    for row in iter_query(table, {'KeyConditionExpression': Key('pk').eq(DEPLOYMENT_SERIES_REGISTRY_PK),
                                  'ConsistentRead': True, 'ProjectionExpression': 'sk'}):
        ids = series_registry_ids(row.get('sk'))
        if ids is not None:
            series.setdefault(ids[0], set()).add(ids[1])
            named.add(ids[0])
    for row in iter_query(table, {'KeyConditionExpression': Key('pk').eq(DEPLOYMENT_LINK_REGISTRY_PK),
                                  'ConsistentRead': True, 'ProjectionExpression': 'sk, project_id'}):
        project_id = row.get('project_id')
        if is_share_id(row.get('sk')) and isinstance(project_id, str) and project_id and '#' not in project_id:
            named.add(project_id)
    return series, named


LIVE, TOMBSTONE, MISSING = 'live', 'tombstone', 'missing'


def meta_state(table: Any, project_id: str) -> str:
    """The deployment project's ``META``: ``TOMBSTONE`` (a finished or a stopped delete), ``MISSING`` or ``LIVE``
    (the persona library's container is always ``LIVE``: never a project, never swept)."""
    if is_company_container(project_id):
        return LIVE
    meta = table.get_item(Key=project_meta_key(project_id, workspace=None), ConsistentRead=True).get('Item')
    if not meta:
        return MISSING
    return TOMBSTONE if is_project_tombstone(meta) else LIVE


def _thread_count(table: Any, project_id: str, series_id: str) -> int:
    rows = iter_query(table, {'KeyConditionExpression': Key('pk').eq(comments_pk(project_id, series_id, workspace=None))
                              & Key('sk').begins_with(COMMENT_SK_PREFIX), 'ConsistentRead': True,
                              'ProjectionExpression': 'sk'})
    return sum(1 for _ in rows)


def find(table: Any) -> list[Leftovers]:
    """Every deleted project the registries still name, with what it left (reads only)."""
    series, named = registry_projects(table)
    found = []
    for project_id in sorted(named):
        state = meta_state(table, project_id)
        if state == LIVE:
            continue
        own_series = series.get(project_id, set())
        links = deployment_project_links(table, project_id, series_ids=own_series)
        live = sum(1 for link in links
                   if 'Item' in table.get_item(Key=review_link_key(link.share_id, workspace=None), ConsistentRead=True,
                                               ProjectionExpression='pk'))
        found.append(Leftovers(project_id, links, live,
                               {series_id: _thread_count(table, project_id, series_id) for series_id in sorted(own_series)},
                               meta_missing=state == MISSING))
    return found


def fence(table: Any, project_id: str) -> bool:
    """A project the registries name with no ``META`` gets a tombstone one first (put only if absent), so a thread put
    still in flight is refused by its project check (shared/document_comments.py ``put_thread``) as for any deleted
    project, never left unlisted. Answers whether the project is a tombstone now: a ``META`` that appeared since the
    read (an import writing it) is kept, and if it is a live one its project is not swept."""
    at = now_iso()
    try:
        table.put_item(Item={**project_meta_key(project_id, workspace=None), 'project_id': project_id,
                             PROJECT_DELETION_ATTRIBUTE: at, 'deleted_at': at, 'status': PROJECT_DELETED_STATUS,
                             'swept_reason': SWEEP_REASON},
                       ConditionExpression='attribute_not_exists(pk)')
    except ClientError as error:
        if not is_conditional_check_failure(error):
            raise
        return meta_state(table, project_id) == TOMBSTONE
    _record_the_fence(table, project_id)
    return True


def _record_the_fence(table: Any, project_id: str) -> None:
    """The fence's finished delete gets its one audit row (7.199.00: every finished delete has it), once the
    tombstone is there; put only if absent, so a run that stopped before it writes it on the next run."""
    record_delete_once(table, kind='project', record_id=project_id, target={'project_id': project_id},
                       actor=dict(SYSTEM_ACTOR), reason=SWEEP_REASON)


def _swept_tombstone(table: Any, project_id: str) -> bool:
    """Whether the project's tombstone is one this sweep put (an earlier run's fence)."""
    meta = table.get_item(Key=project_meta_key(project_id, workspace=None), ConsistentRead=True).get('Item') or {}
    return meta.get('swept_reason') == SWEEP_REASON


def sweep(table: Any, leftovers: list[Leftovers], report: Callable[[str], None] = print) -> None:
    """Remove what ``find`` listed, in the project delete's order (the module docstring), reporting each project as it
    is done (a run stopped midway has said which; running it again is safe: the module docstring)."""
    actor = dict(SYSTEM_ACTOR)
    for project in leftovers:
        if project.meta_missing and not fence(table, project.project_id):
            project.skipped = True
            report(f'{project.project_id}: skipped (its META appeared since the read, a live project)')
            continue
        if not project.meta_missing and _swept_tombstone(table, project.project_id):
            _record_the_fence(table, project.project_id)  # an earlier run fenced it and stopped before its row
        for link in project.links:
            record_delete_once(table, kind='review_link', record_id=link.digest,
                               target=link.audit_target(project.project_id), actor=actor, reason=SWEEP_REASON)
            delete_deployment_link(table, project.project_id, link)
        threads = delete_deployment_series(table, project.project_id, set(project.threads), actor=actor,
                                           reason=SWEEP_REASON)
        report(f'{project.project_id}: removed {len(project.links)} link(s) and {threads} thread(s)')


def summary(leftovers: list[Leftovers], apply: bool, include_missing_meta: bool = False) -> str:
    """One line per deleted project, then the totals of what is (or would be) swept, and the projects with no
    ``META`` only listed (link digests only, never an id)."""
    verb = 'removed' if apply else 'would remove (dry run; --apply removes)'
    lines = [f'{p.project_id}: {len(p.links)} link(s) ({p.live_link_rows} link row(s) still there), '
             f'{len(p.threads)} series, {sum(p.threads.values())} thread(s)'
             f'{" (no META: only with --include-missing-meta)" if p.meta_missing else ""}' for p in leftovers]
    swept = [p for p in leftovers if (include_missing_meta or not p.meta_missing) and not p.skipped]
    lines.append(f'{len(swept)} deleted project(s); {verb} {sum(len(p.links) for p in swept)} link(s) and '
                 f'{sum(sum(p.threads.values()) for p in swept)} thread(s) in {sum(len(p.threads) for p in swept)} '
                 'series')
    if skipped := sum(1 for p in leftovers if p.skipped):
        lines.append(f'{skipped} project(s) skipped: their META appeared since the read (live)')
    if listed_only := len(leftovers) - len(swept) - skipped:
        lines.append(f'{listed_only} project(s) with no META listed, not removed (--include-missing-meta)')
    return '\n'.join(lines)


#: The command line's options: a dry run unless ``--apply``.
OPTIONS: Final[tuple[tuple[str, dict[str, Any]], ...]] = (
    ('--region', {'help': 'the AWS region (else the configured one)'}),
    ('--stack', {'default': 'VocCoreStack', 'help': f'the core stack, whose {TABLE_OUTPUT} names the table'}),
    ('--projects-table', {'help': 'the voc-projects table (else PROJECTS_TABLE, else the stack output)'}),
    ('--apply', {'action': 'store_true', 'help': 'remove what the dry run lists, each recorded'}),
    ('--include-missing-meta', {'action': 'store_true', 'help': 'also remove what the registries name for a project '
                                'with no META at all (never while a project bundle import runs)'}),
)


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    """``OPTIONS`` read from ``argv``; the table name defaults to the ``PROJECTS_TABLE`` environment."""
    parser = argparse.ArgumentParser(description='Sweep the review links and threads deleted projects left.')
    for flag, settings in OPTIONS:
        parser.add_argument(flag, **settings)
    parser.set_defaults(projects_table=os.environ.get('PROJECTS_TABLE'))
    return parser.parse_args(argv)


def table_name(args: argparse.Namespace, cloudformation: Any) -> str:
    """voc-projects' name: ``--projects-table`` (or ``PROJECTS_TABLE``), else the core stack's output."""
    return str(args.projects_table or _table_output(cloudformation, args.stack))


def _table_output(cloudformation: Any, stack_name: str) -> str:
    """The stack's ``TABLE_OUTPUT``; exits when it has none."""
    for output in cloudformation.describe_stacks(StackName=stack_name)['Stacks'][0].get('Outputs', []):
        if output.get('OutputKey') == TABLE_OUTPUT and output.get('OutputValue'):
            return str(output['OutputValue'])
    raise SystemExit(f'{stack_name} has no {TABLE_OUTPUT} output; pass --projects-table')


def run(table: Any, *, apply: bool, include_missing_meta: bool = False,
        report: Callable[[str], None] = print) -> list[Leftovers]:
    """Find, and with ``apply`` sweep the tombstoned projects' leftovers (and, with ``include_missing_meta``, those
    of projects with no ``META``); answers what was found."""
    leftovers = find(table)
    if apply:
        sweep(table, [p for p in leftovers if include_missing_meta or not p.meta_missing], report)
    return leftovers


def _projects_table(options: argparse.Namespace) -> Any:
    """voc-projects, with the operator's own credentials."""
    import boto3  # deferred: the module imports, and its tests run, with no AWS configuration

    session = boto3.session.Session(region_name=options.region)
    return session.resource('dynamodb').Table(table_name(options, session.client('cloudformation')))


def main(argv: list[str] | None = None) -> int:
    """Run on the table the options name, then print the summary."""
    options = parse_args(argv)
    found = run(_projects_table(options), apply=options.apply, include_missing_meta=options.include_missing_meta)
    print(summary(found, options.apply, options.include_missing_meta))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
