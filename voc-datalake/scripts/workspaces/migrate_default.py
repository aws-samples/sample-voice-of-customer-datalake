"""3h-M1, the migration's dry run (M1a, and M1b-1's families): does the deployment meet the preconditions of the
migration into ``default`` (docs/multi-workspace.md, "The migration into `default` (3h-M0 to M4)")? It changes
nothing.

Run with the operator's own credentials, as scripts/projects/switch_projects.py (S0) is, from a clean checkout of the
release the deployment runs: the preconditions that are properties of the code (``NOT_YET`` empty, and later the
guards and S12a) are judged from this checkout, so it first requires the checkout to be clean and every deployed
function that carries ``APP_VERSION`` to carry this checkout's version (functions carrying none are counted, not
judged: only those that name voc-aggregates carry it, lib/utils/app-version-env.ts).

What it checks (the design's preconditions, by number):

0. every row of the deployment's scope is placed in a family (``families_placed``: migration_families.py, a Scan of
   each family table's keys, bounded by ``--max-pages`` per table); a row no form claims refuses, named by its form;
1. S0's check passes (switch_projects.py ``run_check``, a dry run: nothing is written); on a deployment that switched
   already, whose check stops before its walk, S0's gap check is walked again (``gap_check``);
2. (part) no family with no workspace form yet holds rows (``families_have_workspace_forms``: each named);
3. ``NOT_YET`` (api/projects_handler.py, imported from this checkout: it is built from calls) is empty;
4. ``default`` is reserved (shared/workspace_ids.py) and no workspace holds the slug: its guard row ``SLUG#default`` /
   ``META`` in voc-workspaces is absent;
5. no ``PROJECT_ID#`` claim exists in voc-projects (a Scan of keys only, bounded by ``--max-pages``);
6. (part) the deployment's queues are empty, the failure queues the design names among them (``FAILURE_QUEUES``,
   each required found): each SQS queue of the stacks, its visible, in-flight and delayed messages, SQS's
   approximate counts. A message names no workspace, so any counts (a workspace's too: M1 cannot tell);
9. the retention windows' platform home is ``stripped`` (shared/retention_defaults.py, voc-aggregates).

What it cannot check yet, each named and refusing until the slice that builds it (``DECLARED``, each held to the code
or the design by a test), and the parts of M1 still to build (``NOT_BUILT``, M1b-2's): so it never reports ready on
a check it does not make.

The report (``--report``, JSON, written on every outcome; by default under ``~/voc-migrate-reports/``, outside the
checkout, so it never dirties the tree the next run checks) holds counts, project and workspace ids, the region, the
stacks and the checkout's commit: no account, no name, no content, and no environment value but ``APP_VERSION``.
Exit status as S0's: 0 ready, 1 refused (each reason named), 2 an AWS error or a setup it cannot read (named).

Usage (from voc-datalake/, a clean checkout of the deployed release):
    .venv/bin/python scripts/workspaces/migrate_default.py [--prefix PREFIX] [--report PATH] [--region REGION]
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Final

# S0's script, and through it the backfill's, which puts lambda/ on the path (their keys and rules, never a copy).
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'projects'))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'lambda'))  # shared.*, before S0 puts it there too
sys.path.insert(0, str(Path(__file__).resolve().parent))  # migration_families, beside this script

import migration_families as families  # this folder, on the path just above
import switch_projects as s0  # pyright: ignore[reportMissingImports]  # found through the path set just above, at run time
from botocore.exceptions import BotoCoreError, ClientError

from shared.retention_defaults import RETENTION_DEFAULTS_KEY, STATE_STRIPPED
from shared.workspace_ids import DEFAULT_WORKSPACE_SLUG, RESERVED_WORKSPACE_SLUGS
from shared.ws_repo import PROJECT_CLAIM_PREFIX

DATALAKE: Final = Path(__file__).resolve().parents[2]
#: Where api/projects_handler.py, which holds ``NOT_YET``, is imported from.
API_DIR: Final = DATALAKE / 'lambda' / 'api'
#: The repo-root package.json: the one CDK sets ``APP_VERSION`` from (lib/utils/connector-version.ts).
PACKAGE_JSON: Final = DATALAKE.parent / 'package.json'

READY: Final = 'ready'
REFUSED: Final = 'refused'
ERROR: Final = 'error'

#: The stacks whose functions and queues are read (the data path's four; the web search stack holds none of it and,
#: deployed, lives in us-east-1). Named as bin/voc-datalake.ts's ``stackId`` names them: ``{prefix}-{name}``.
STACKS: Final = ('VocCoreStack', 'VocIngestionStack', 'VocProcessingStack', 'VocApiStack')
CORE_STACK: Final = 'VocCoreStack'
API_STACK: Final = 'VocApiStack'
#: The tables, by their logical id's start in the core stack (voc-workspaces has no stack output to read).
TABLE_LOGICAL_IDS: Final = {'projects': 'ProjectsTable', 'workspaces': 'WorkspacesTable',
                            'aggregates': 'AggregatesTable'}
#: Every table the families are counted in (migration_families.TABLES), by its logical id's start in the core stack.
FAMILY_TABLE_LOGICAL_IDS: Final = {
    'voc-feedback': 'FeedbackTable', 'voc-aggregates': 'AggregatesTable', 'voc-projects': 'ProjectsTable',
    'voc-jobs': 'JobsTable', 'voc-memory': 'MemoryTable', 'voc-conversations': 'ConversationsTable',
    'voc-participants': 'ParticipantsTable', 'voc-agents': 'AgentsTable', 'voc-radar': 'RadarTable',
    'voc-watermarks': 'WatermarksTable', 'voc-workspaces': 'WorkspacesTable',
    'voc-feature-requests': 'FeatureRequestsTable', 'voc-engineering': 'EngineeringTable',
    'voc-idempotency': 'IdempotencyTable'}
#: A family table a deployment may not have (its feature off, core-stack.ts): counted when present.
OPTIONAL_FAMILY_TABLES: Final = frozenset({'voc-engineering'})
#: The failure queues every deployment has (lib/stacks/dlq-alarms.ts's base names; its conditional ones, the ingestion
#: schedule's, the email intake's and the engineering agents', are counted when present): each must be found.
FAILURE_QUEUES: Final = ('voc-processing-dlq', 'voc-aggregator-stream-failures', 'voc-memory-extract-dlq',
                         'voc-briefing-dlq', 'voc-api-async-failures')
#: The queue attributes that count a message: visible, in flight, delayed.
QUEUE_COUNTS: Final = ('ApproximateNumberOfMessages', 'ApproximateNumberOfMessagesNotVisible',
                       'ApproximateNumberOfMessagesDelayed')
#: A Scan page of the claims' keys, and how many pages at most (past it: that check refuses, never a partial count).
CLAIM_PAGE: Final = 1000
MAX_PAGES: Final = 10_000
#: How many claimed project ids the report names (the count is always whole).
FIRST_IDS: Final = 10

#: The preconditions this part cannot check, each refusing until the slice that builds it removes it (the tests hold
#: each to what shows it unbuilt): (precondition, name, why).
DECLARED: Final = (
    (2, 'family_forms', ('not every family the deployment holds rows of has its workspace form yet (Radar\'s '
                         "reviews' write path until R1, the engineering agents' until 3g3-c); S1c's readers are "
                         'guarded since 7.305.00')),
    (3, 's12a', "S12a's code is not in the release (the projects' seam, RESOLVE, is still off)"),
    (7, 'migration_lock', "the migration lock is not built (M2's own work item, addition 1)"),
    (8, 'erasure_migrating', "the erasure does not treat a 'migrating' workspace as active yet (addition 1)"),
)
#: What M1's second part (M1b) adds, by precondition (0: M1's own counts); until then each refuses as not checked.
NOT_BUILT: Final = ((0, 's3_prefixes'), (0, 'members'), (0, 'tokens_and_grants'),
                    (0, 'review_links_and_forms'), (0, 'webhook_senders'), (0, 'public_senders_retry'),
                    (6, 'quiescence_jobs_and_runs'), (6, 'queues_resampled'), (6, 'schedules'),
                    (0, 'freeze_estimate'))
#: Where the report goes by default: outside the checkout, so a report never dirties the tree the next run checks.
REPORTS_DIR: Final = Path.home() / 'voc-migrate-reports'


class SetupError(Exception):
    """A setup the dry run cannot read (git, the handler, a stack, a table); its message is safe to report."""


class PageCapReached(RuntimeError):
    """A Scan reached ``--max-pages``: that check refuses, never a partial count."""


@dataclass(frozen=True)
class Check:
    """One precondition's answer: ``passed``, and ``detail`` (counts and ids, never a person's data)."""

    precondition: int
    name: str
    passed: bool
    detail: str


@dataclass(frozen=True)
class Readers:
    """What the dry run reads, injected (tests pass stubs; ``main`` wires boto3)."""

    s0_outcome: Callable[[], Mapping[str, Any]]
    s0_gap: Callable[[], str | None]
    deployed_versions: Callable[[], Mapping[str, str | None]]
    slug_holder: Callable[[str], str | None]
    claims: Callable[[int, int], tuple[int, list[str]]]
    retention_state: Callable[[], str | None]
    queue_depths: Callable[[], Mapping[str, int | None]]
    family_rows: Callable[[int], Iterable[families.Row]]


def checkout_version(package_json: Path = PACKAGE_JSON) -> str:
    """The checkout's release, as its package.json says (scripts/check-version.mjs holds every one equal)."""
    return str(json.loads(package_json.read_text('utf-8'))['version'])


def checkout_commit(run: Callable[..., Any] = subprocess.run) -> tuple[str, bool]:
    """The checkout's commit and whether its tree is clean (``git``, read only)."""
    sha = run(['git', 'rev-parse', 'HEAD'], cwd=DATALAKE, capture_output=True, text=True, check=True).stdout.strip()
    dirty = run(['git', 'status', '--porcelain'], cwd=DATALAKE, capture_output=True, text=True, check=True).stdout
    return sha, not dirty.strip()


def not_yet_entries(not_yet: Mapping[Any, Any]) -> list[str]:
    """``NOT_YET``'s entries, each ``method path`` (its keys are ``(method, path)``), sorted."""
    return sorted(' '.join(map(str, key)) if isinstance(key, tuple) else str(key) for key in not_yet)


def handler_not_yet() -> Mapping[Any, Any]:
    """api/projects_handler.py's ``NOT_YET``, as the checkout builds it (it is built from calls, so it is imported,
    never parsed); raises SetupError when the module or the map cannot be read (never a pass)."""
    if str(API_DIR) not in sys.path:
        sys.path.insert(0, str(API_DIR))
    try:
        import projects_handler
    except Exception as error:  # any failure to import is a refusal to judge, named
        raise SetupError(f'api/projects_handler.py could not be imported: {type(error).__name__}') from error
    not_yet = getattr(projects_handler, 'NOT_YET', None)
    if not isinstance(not_yet, Mapping):
        raise SetupError('api/projects_handler.py has no NOT_YET map')
    return not_yet


def release_check(version: str, clean: bool, deployed: Mapping[str, str | None]) -> Check:
    """The checkout is clean and every deployed function that carries ``APP_VERSION`` carries its version (the code
    checks need it)."""
    versions = {value for value in deployed.values() if value}
    carrying = sum(1 for value in deployed.values() if value)
    if not clean:
        return Check(0, 'release', False, 'the checkout has uncommitted changes: run it from a clean checkout')
    if not versions:
        return Check(0, 'release', False, 'no deployed function carries APP_VERSION: the release cannot be told')
    if versions != {version}:
        others = sorted(versions - {version})
        return Check(0, 'release', False, f'the checkout ({version}) and the release differ: {others} deployed')
    return Check(0, 'release', True, f'{carrying} of {len(deployed)} functions carry APP_VERSION, all {version}')


def s0_check(outcome: Mapping[str, Any], gap: Callable[[], str | None]) -> Check:
    """Precondition 1: S0's check passed; on a deployment that switched already, its gap check walked again."""
    status = str(outcome.get('status'))
    if status == s0.ALREADY_SWITCHED:
        refusal = gap()
        return Check(1, 's0_switch_check', refusal is None,
                     'switched earlier; its gap check walked again: ' + ('every live project listed' if refusal is None
                                                                          else refusal))
    reason = f" ({outcome['reason']})" if outcome.get('reason') else ''
    return Check(1, 's0_switch_check', status == s0.PASSED, f'{status}{reason}')


def not_yet_check(entries: list[str] | None) -> Check:
    """Precondition 3, its first half: no project route left on the deployment's branch (None: not judged)."""
    if entries is None:
        return Check(3, 'not_yet_empty', False, 'not judged: the checkout is not the release')
    return Check(3, 'not_yet_empty', not entries,
                 'empty' if not entries else f'{len(entries)} routes not threaded: {", ".join(entries)}')


def slug_check(holder: str | None, judged: bool = True) -> Check:
    """Precondition 4: ``default`` is reserved (a property of the code: not judged when the checkout is not the
    release) and no workspace holds it (the data's: always read)."""
    if holder is not None:
        return Check(4, 'default_slug', False, f"the workspace {holder} holds the slug 'default': the maintainers' call")
    if not judged:
        return Check(4, 'default_slug', False, "free; reserved not judged: the checkout is not the release")
    if DEFAULT_WORKSPACE_SLUG not in RESERVED_WORKSPACE_SLUGS:
        return Check(4, 'default_slug', False, "'default' is not reserved in this release")
    return Check(4, 'default_slug', True, 'reserved and free')


def claims_check(read: Callable[[int, int], tuple[int, list[str]]], max_pages: int) -> Check:
    """Precondition 5: no ``PROJECT_ID#`` claim (none can exist while no route passes a workspace); a bound reached
    refuses this check, named, never a partial count."""
    try:
        found, first = read(CLAIM_PAGE, max_pages)
    except PageCapReached as bound:
        return Check(5, 'no_project_claims', False, f'not counted: {bound}')
    return Check(5, 'no_project_claims', found == 0,
                 'none' if found == 0 else f'{found} claims, the first: {", ".join(first)}')


def queues_check(depths: Mapping[str, int | None], prefix: str = '') -> Check:
    """Precondition 6, its queues: the named failure queues are found, every count read, every queue empty."""
    missing = [name for name in FAILURE_QUEUES if not any(is_queue(found, name, prefix) for found in depths)]
    if missing:
        return Check(6, 'queues_empty', False, f'failure queues not found in the stacks: {", ".join(missing)}')
    unread = sorted(name for name, count in depths.items() if count is None)
    if unread:
        return Check(6, 'queues_empty', False, f'counts SQS did not answer: {", ".join(map(shown_queue, unread))}')
    busy = {name: count for name, count in sorted(depths.items()) if count}
    if not busy:
        return Check(6, 'queues_empty', True, f'{len(depths)} queues empty (one sample, SQS approximate counts)')
    failing = [name for name in busy if any(is_queue(name, base, prefix) for base in FAILURE_QUEUES)]
    named = ', '.join(f'{shown_queue(name)}: {count}' + (' (a failure queue)' if name in failing else
                                                          ' (work in flight)') for name, count in busy.items())
    return Check(6, 'queues_empty', False,
                 f'messages waiting (one sample; any scope: M1 cannot tell whose; approximate): {named}')


def shown_queue(name: str) -> str:
    """A queue's name as the report shows it: its account id replaced (the report never holds an account)."""
    return re.sub(r'-\d{12}-', '-<account>-', name)


def is_queue(name: str, base: str, prefix: str = '') -> bool:
    """Whether a queue's name is ``base``'s as lib/utils/naming.ts ``uniqueName`` builds it: the deployment's prefix,
    the base, then the account and the region (``b-voc-processing-dlq-111122223333-eu-west-1``)."""
    return re.fullmatch(rf'{re.escape(stack_name(prefix, base))}-\d{{12}}-[a-z]{{2}}(-[a-z]+)+-\d+', name) is not None


def retention_check(state: str | None) -> Check:
    """Precondition 9: the retention windows' platform home is written and its upgrade step stripped."""
    return Check(9, 'retention_home_stripped', state == STATE_STRIPPED,
                 f'state {state!r}' if state is not None else 'the platform row is absent (M0c not run)')


def family_counts(rows: Callable[[int], Iterable[families.Row]], max_pages: int
                  ) -> tuple[dict[str, families.FamilyCount] | None, str]:
    """Every family's counts (migration_families.count over each table's rows), or None and why when a bound was
    reached (never a partial count)."""
    try:
        return families.count(rows(max_pages)), ''
    except PageCapReached as bound:
        return None, f'not counted: {bound}'


def family_checks(counts: Mapping[str, families.FamilyCount] | None, why: str) -> list[Check]:
    """Every deployment row placed in a family (M1 names and refuses one no family claims: its form, never its key),
    and no row of a family with no workspace form yet (precondition 2: M2 refuses while one holds rows)."""
    if counts is None:
        return [Check(0, 'families_placed', False, why), Check(2, 'families_have_workspace_forms', False, why)]
    unplaced = {name: entry for name, entry in sorted(counts.items()) if entry.kind == families.UNPLACED}
    blocked = {name: entry for name, entry in sorted(counts.items()) if entry.kind == families.BLOCKER}
    placed = ('every row placed' if not unplaced else 'forms no family claims: ' + ', '.join(
        f"{name.split(':', 2)[1]} {name.split(':', 2)[2]} ({entry.rows} rows)" for name, entry in unplaced.items()))
    forms = ('none' if not blocked else 'rows of families with no workspace form yet: ' + ', '.join(
        f'{name} ({entry.rows} rows, {entry.personal} may hold a person\'s data)' for name, entry in blocked.items()))
    return [Check(0, 'families_placed', not unplaced, placed),
            Check(2, 'families_have_workspace_forms', not blocked, forms)]


def families_block(counts: Mapping[str, families.FamilyCount] | None) -> dict[str, Any]:
    """The report's per-family counts: each family's kind, rows, rows that may hold a person's data, and by table."""
    return {name: {'kind': entry.kind, 'rows': entry.rows, 'personal': entry.personal,
                   'tables': dict(sorted(entry.tables.items()))}
            for name, entry in sorted((counts or {}).items())}


def as_row(check: Check) -> dict[str, Any]:
    """A check as the report writes it (its fields by name: the report's shape is this, never the class's)."""
    return {'precondition': check.precondition, 'name': check.name, 'passed': check.passed, 'detail': check.detail}


def declared_checks() -> list[Check]:
    return [Check(number, name, False, why) for number, name, why in DECLARED]


def not_built_checks() -> list[Check]:
    return [Check(number, name, False, 'not checked yet: M1b') for number, name in NOT_BUILT]


def run_dry_run(readers: Readers, *, version: str, clean: bool, not_yet: list[str], now: Callable[[], datetime],
                max_pages: int = MAX_PAGES, prefix: str = '',
                context: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """The report: every check in order, each kept whatever the others answered, then the overall status (ready only
    when every one passed). A failed release check leaves the code checks not judged, and the data ones still run."""
    def report(status: str, checks: list[Check], **more: Any) -> dict[str, Any]:
        return {'status': status, 'checked_at': now().isoformat(), 'version': version, **(context or {}),
                'checks': [as_row(check) for check in checks], **more}

    try:
        release = release_check(version, clean, readers.deployed_versions())
        outcome = readers.s0_outcome()
        if outcome.get('status') == s0.ERROR:  # S0 caught its own AWS error: the dry run's too, never a refusal
            return report(ERROR, [], error_code=outcome.get('error_code'))
        checks = [release, s0_check(outcome, readers.s0_gap), not_yet_check(not_yet if release.passed else None),
                  slug_check(readers.slug_holder(DEFAULT_WORKSPACE_SLUG), release.passed),
                  claims_check(readers.claims, max_pages),
                  queues_check(readers.queue_depths(), prefix), retention_check(readers.retention_state())]
        counts, why = family_counts(readers.family_rows, max_pages)
        checks += [*family_checks(counts, why), *declared_checks(), *not_built_checks()]
    except (ClientError, BotoCoreError, RuntimeError, ValueError) as error:  # S0's own errors, as run_check maps them
        return report(ERROR, [], error_code=s0.error_code(error))
    return report(READY if all(check.passed for check in checks) else REFUSED, checks, families=families_block(counts))


def summary(report: Mapping[str, Any]) -> str:
    """The report in a few lines: the status, then each check that did not pass."""
    if report['status'] == ERROR:
        return f"error: {report.get('error_code')}; nothing was written"
    failed = [check for check in report['checks'] if not check['passed']]
    lines = [f"{report['status']}: {len(report['checks']) - len(failed)} of {len(report['checks'])} checks passed"]
    lines += [f"  - {check['name']}" + (f" (precondition {check['precondition']})" if check['precondition'] else '')
              + f": {check['detail']}" for check in failed]
    return '\n'.join(lines)


def exit_code(report: Mapping[str, Any]) -> int:
    return {READY: 0, REFUSED: 1}.get(str(report['status']), 2)


# ── The AWS readers (main) ───────────────────────────────────────────────────

def stack_resources(cloudformation: Any, stacks: Iterable[str]) -> list[dict[str, Any]]:
    """Every resource of ``stacks`` (CloudFormation's pages); a stack it cannot read raises SetupError naming it (a
    wrong ``--prefix``, or the credentials)."""
    found: list[dict[str, Any]] = []
    paginator = cloudformation.get_paginator('list_stack_resources')
    for stack in stacks:
        try:
            for page in paginator.paginate(StackName=stack):
                found.extend(page.get('StackResourceSummaries', []))
        except (ClientError, BotoCoreError) as error:
            raise SetupError(f'the stack {stack} cannot be read ({s0.error_code(error)}): check --prefix and the '
                             'credentials') from error
    return found


def table_names(resources: Iterable[Mapping[str, Any]]) -> dict[str, str]:
    """Each table this part reads, by its logical id's start; raises SetupError when one is missing."""
    tables = [r for r in resources if r.get('ResourceType') == 'AWS::DynamoDB::Table']
    names: dict[str, str] = {}
    for role, logical in TABLE_LOGICAL_IDS.items():
        match = next((r['PhysicalResourceId'] for r in tables if str(r.get('LogicalResourceId', '')).startswith(logical)),
                     None)
        if match is None:
            raise SetupError(f'no {logical} in the core stack')
        names[role] = str(match)
    return names


def family_table_names(resources: Iterable[Mapping[str, Any]]) -> dict[str, str]:
    """Each table the families are counted in, by its name in migration_families (``voc-feedback``…) to its physical
    one; an optional table the deployment does not have is left out; any other missing raises SetupError."""
    tables = [r for r in resources if r.get('ResourceType') == 'AWS::DynamoDB::Table']
    names: dict[str, str] = {}
    for base in families.TABLES:  # every table the classifier knows: one it knows but no id maps is a KeyError
        logical = FAMILY_TABLE_LOGICAL_IDS[base]
        match = next((r['PhysicalResourceId'] for r in tables if str(r.get('LogicalResourceId', '')).startswith(logical)),
                     None)
        if match is not None:
            names[base] = str(match)
        elif base not in OPTIONAL_FAMILY_TABLES:
            raise SetupError(f'no {logical} in the core stack')
    return names


def table_keys(dynamodb: Any, names: Mapping[str, str], page: int, max_pages: int) -> Iterable[families.Row]:
    """Every row of each table as its keys and its forms' owner attributes (migration_families.projected), by a
    Scan projecting those alone, in pages; raises PageCapReached past ``max_pages`` of one table (never a partial
    count)."""
    for base, physical in names.items():
        attributes = families.projected(base)
        keys = families.KEY_ATTRIBUTES.get(base, families.DEFAULT_KEYS)
        key, sort_key = keys[0], keys[1] if len(keys) > 1 else None
        aliases = {f'#a{index}': name for index, name in enumerate(attributes)}
        table, start = dynamodb.Table(physical), None
        for _ in range(max_pages):
            kwargs: dict[str, Any] = {'ProjectionExpression': ', '.join(aliases), 'ExpressionAttributeNames': aliases,
                                      'Limit': page}
            if start is not None:
                kwargs['ExclusiveStartKey'] = start
            response = table.scan(**kwargs)
            for item in response.get('Items', []):
                yield families.Row(base, str(item.get(key, '')), str(item.get(sort_key, '')) if sort_key else '',
                                   {name: item[name] for name in families.OWNER_ATTRIBUTES.get(base, ())
                                    if name in item})
            start = response.get('LastEvaluatedKey')
            if start is None:
                break
        else:
            raise PageCapReached(f'more than {max_pages} pages of {base}: raise --max-pages')


def slug_holder(workspaces: Any, slug: str) -> str | None:
    """The workspace a slug's guard row names, or None (read strongly consistent)."""
    item = workspaces.get_item(Key={'pk': f'SLUG#{slug}', 'sk': 'META'}, ConsistentRead=True,
                               ProjectionExpression='workspace_id').get('Item')
    return None if item is None else str(item.get('workspace_id', '?'))


def project_claims(projects: Any, page: int, max_pages: int) -> tuple[int, list[str]]:
    """How many ``PROJECT_ID#`` claims voc-projects holds, and the first ``FIRST_IDS`` ids; raises RuntimeError past
    ``max_pages`` (never a partial count)."""
    found, first, start = 0, [], None
    for _ in range(max_pages):
        kwargs: dict[str, Any] = {'ProjectionExpression': 'pk', 'Limit': page,
                                  'FilterExpression': 'begins_with(pk, :claim)',
                                  'ExpressionAttributeValues': {':claim': PROJECT_CLAIM_PREFIX}}
        if start is not None:
            kwargs['ExclusiveStartKey'] = start
        response = projects.scan(**kwargs)
        for item in response.get('Items', []):
            found += 1
            if len(first) < FIRST_IDS:
                first.append(str(item['pk']).removeprefix(PROJECT_CLAIM_PREFIX))
        start = response.get('LastEvaluatedKey')
        if start is None:
            return found, first
    raise PageCapReached(f'more than {max_pages} pages of voc-projects: raise --max-pages')


def retention_state(aggregates: Any) -> str | None:
    item = aggregates.get_item(Key=dict(RETENTION_DEFAULTS_KEY), ConsistentRead=True,
                               ProjectionExpression='#s', ExpressionAttributeNames={'#s': 'state'}).get('Item')
    return None if item is None else str(item.get('state'))


def queue_depths(sqs: Any, resources: Iterable[Mapping[str, Any]]) -> dict[str, int | None]:
    """Each SQS queue of the stacks, by its name: its visible, in-flight and delayed messages together, or None when
    SQS left one of the three out (then the check refuses: a count not read is never an empty queue)."""
    depths: dict[str, int | None] = {}
    for resource in resources:
        if resource.get('ResourceType') != 'AWS::SQS::Queue':
            continue
        url = str(resource['PhysicalResourceId'])
        attributes = sqs.get_queue_attributes(QueueUrl=url, AttributeNames=list(QUEUE_COUNTS)).get('Attributes', {})
        counts = [attributes.get(name) for name in QUEUE_COUNTS]
        depths[url.rsplit('/', 1)[-1]] = None if None in counts else sum(int(count) for count in counts)
    return depths


def deployed_versions(lambda_client: Any, resources: Iterable[Mapping[str, Any]]) -> dict[str, str | None]:
    """Each function of the stacks and the ``APP_VERSION`` it carries (None for one that carries none). Only that
    variable is kept: the rest of each environment is read by the call and dropped here."""
    versions: dict[str, str | None] = {}
    for resource in resources:
        if resource.get('ResourceType') != 'AWS::Lambda::Function':
            continue
        name = str(resource['PhysicalResourceId'])
        config = lambda_client.get_function_configuration(FunctionName=name)
        versions[name] = config.get('Environment', {}).get('Variables', {}).get('APP_VERSION')
    return versions


def stack_name(prefix: str, name: str) -> str:
    """As bin/voc-datalake.ts's ``stackId``: ``{prefix}-{name}``, or the name alone with no prefix."""
    return f'{prefix}-{name}' if prefix else name


def readers_for(aws: Any, resources: list[dict[str, Any]], tables: Mapping[str, str], prefix: str,
                family_tables: Mapping[str, str]) -> Readers:
    """The boto3 readers. S0's check runs with ``apply=False``: the dry run writes nothing (a test pins it)."""
    cloudformation, dynamodb = aws.client('cloudformation'), aws.resource('dynamodb')
    projects = dynamodb.Table(tables['projects'])
    return Readers(
        s0_outcome=lambda: s0.run_check(
            projects, apply=False, identity=lambda: str(aws.client('sts').get_caller_identity()['Arn']),
            deployed=lambda: s0.backfill.link_writers(cloudformation, aws.client('lambda'),
                                                      stack_name(prefix, API_STACK))),
        s0_gap=lambda: s0.gap_check(projects),
        deployed_versions=lambda: deployed_versions(aws.client('lambda'), resources),
        slug_holder=lambda slug: slug_holder(dynamodb.Table(tables['workspaces']), slug),
        claims=lambda page, pages: project_claims(projects, page, pages),
        retention_state=lambda: retention_state(dynamodb.Table(tables['aggregates'])),
        queue_depths=lambda: queue_depths(aws.client('sqs'), resources),
        family_rows=lambda pages: table_keys(dynamodb, family_tables, CLAIM_PAGE, pages))


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="The migration's dry run, part one (it changes nothing).")
    parser.add_argument('--prefix', default='', help="the deployment's stack prefix (as the deploy's deploymentPrefix)")
    parser.add_argument('--report', default=None,
                        help='the JSON report (default: ~/voc-migrate-reports/migrate-default-m1-<time>.json)')
    parser.add_argument('--max-pages', type=int, default=MAX_PAGES, help='a Scan page cap (past it: that check refuses)')
    parser.add_argument('--region', default=None)
    return parser.parse_args(argv)


def _utc_now() -> datetime:
    return datetime.now(UTC)


def report_path(report: Mapping[str, Any], path: str | None, reports_dir: Path = REPORTS_DIR) -> Path:
    """``--report``, or ``~/voc-migrate-reports/migrate-default-m1-<time>.json``: never inside the checkout by default,
    where an untracked report would fail the next run's clean-checkout check."""
    if path:
        return Path(path)
    return reports_dir / f"migrate-default-m1-{str(report['checked_at']).replace(':', '')}.json"


def _write(report: Mapping[str, Any], target: Path) -> Path:
    """The report, readable by its operator alone (0600: an operator's record, not for the machine's other users)."""
    target.parent.mkdir(parents=True, exist_ok=True)
    target.touch(mode=0o600, exist_ok=True)
    target.chmod(0o600)
    target.write_text(json.dumps(report, indent=2) + '\n', 'utf-8')
    return target


def main(argv: list[str] | None = None) -> int:
    """Wire the readers, run the dry run, write the report on every outcome, print its summary."""
    options = parse_args(argv)
    import boto3  # deferred: the module imports, and its tests run, with no AWS configuration

    stacks = [stack_name(options.prefix, name) for name in STACKS]
    context: dict[str, Any] = {'region': options.region, 'stacks': stacks}
    try:
        sha, clean = checkout_commit()
        context['commit'] = sha
        not_yet = not_yet_entries(handler_not_yet())
        aws = boto3.session.Session(region_name=options.region)
        context['region'] = aws.region_name
        cloudformation = aws.client('cloudformation')
        core = stack_resources(cloudformation, [stack_name(options.prefix, CORE_STACK)])
        resources = core + stack_resources(cloudformation, [name for name in stacks
                                                            if name != stack_name(options.prefix, CORE_STACK)])
        tables = table_names(core)
        report = run_dry_run(readers_for(aws, resources, tables, options.prefix, family_table_names(core)),
                             version=checkout_version(),
                             clean=clean, not_yet=not_yet, now=_utc_now, max_pages=options.max_pages,
                             prefix=options.prefix, context=context)
    except SetupError as error:  # its message is the dry run's own, safe to report
        report = _error_report(context, str(error))
    except (ClientError, BotoCoreError) as error:
        report = _error_report(context, s0.error_code(error))
    except Exception as error:  # noqa: BLE001  anything else: its type only (a message may carry a path), exit 2
        report = _error_report(context, type(error).__name__)
    print(summary(report))
    try:
        written = _write(report, report_path(report, options.report))
        print('report: ' + shown_path(written))
    except OSError as error:
        print(f'the report could not be written: {type(error).__name__}', file=sys.stderr)
        return 2
    return exit_code(report)


def shown_path(written: Path, home: Path | None = None) -> str:
    """Where the report went, as stdout may say it: under the home folder as ``~/…``, else its file name alone."""
    written, home = written.resolve(), (Path.home() if home is None else home).resolve()
    return f'~/{written.relative_to(home)}' if written.is_relative_to(home) else written.name


def _error_report(context: Mapping[str, Any], code: str) -> dict[str, Any]:
    return {'status': ERROR, 'checked_at': _utc_now().isoformat(), **context, 'checks': [], 'error_code': code}


if __name__ == '__main__':
    sys.exit(main())
