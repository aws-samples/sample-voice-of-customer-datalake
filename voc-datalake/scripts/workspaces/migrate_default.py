"""3h-M1, the migration's dry run (M1a, M1b-1's families, M1b-2's quiescence, schedules and prefixes,
M1b-3's people, tokens, links, forms and public senders): does the deployment meet the preconditions of the
migration into ``default`` (docs/multi-workspace.md, "The migration into `default` (3h-M0 to M4)")? It changes
nothing.

Run with the operator's own credentials, as scripts/projects/switch_projects.py (S0) is, from a clean checkout of the
release the deployment runs: the preconditions that are properties of the code (``NOT_YET`` empty, S12a's built
parts, and later the guards) are judged from this checkout, so it first requires the checkout to be clean and every
deployed function that carries ``APP_VERSION`` to carry this checkout's version (functions carrying none are counted,
not judged: only those that name voc-aggregates carry it, lib/utils/app-version-env.ts).

What it checks (the design's preconditions, by number):

0. every row of the deployment's scope is placed in a family (``families_placed``: migration_families.py, a Scan of
   each family table's keys, bounded by ``--max-pages`` per table); a row no form claims refuses, named by its form;
   and every object of the raw data and import buckets is under a prefix the design places (``s3_prefixes``,
   migration_quiet.py, counted per prefix, current and noncurrent; the engineering checkout cache is left to its
   expiry only when the raw bucket's lifecycle is read to expire it: the operator needs ``s3:GetLifecycleConfiguration``
   on that bucket);
1. S0's check passes (switch_projects.py ``run_check``, a dry run: nothing is written); on a deployment that switched
   already, whose check stops before its walk, S0's gap check is walked again (``gap_check``);
2. (part) no family with no workspace form yet holds rows (``families_have_workspace_forms``: each named);
3. ``NOT_YET`` (api/projects_handler.py, imported from this checkout: it is built from calls) is empty, and S12a's
   built parts are in the release (``s12a``, ``S12A_PIECES``: the projects' switch and the CDK aspect that sets it,
   the 409 ``workspace_required`` for a projects request naming no workspace, ``GET /me/workspaces``'
   ``workspaces_required`` and the web app's reader of it, the switch's deployed record, and its agent part: an agent's
   or workflow's call names the run's workspace (agents/principal.py ``call``); the switch, the 409 and the agent's
   call run here on stand-in requests, nothing read from AWS or sent);
4. ``default`` is reserved (shared/workspace_ids.py) and no workspace holds the slug: its guard row ``SLUG#default`` /
   ``META`` in voc-workspaces is absent;
5. no ``PROJECT_ID#`` claim exists in voc-projects (a Scan of keys only, bounded by ``--max-pages``);
6. quiescence: the deployment's queues are empty, the failure queues the design names among them (``FAILURE_QUEUES``,
   each required found): each SQS queue of the stacks, its visible, in-flight and delayed messages, SQS's
   approximate counts. A message names no workspace, so any counts (a workspace's too: M1 cannot tell). Nothing of
   the deployment runs (``quiescence_work``, migration_quiet.py ``WORK``), and ``--wait`` samples the queues and the
   work again until quiet; each schedule that is on skips the deployment (``schedules``: migration_quiet.py
   ``SCHEDULE_SKIPS`` and the plugins' ticks; M3's own for its run left out);
7. the migration lock is free (``migration_lock``: shared/migration_lock.py's row, no live holder);
8. the erasure reaches a ``migrating`` workspace as an active one (``erasure_migrating``: jobs/retention/exports.py's
   own decision, ``erasure_reaches``, imported from this checkout and run on stand-in answers);
9. the retention windows' platform home is ``stripped`` (shared/retention_defaults.py, voc-aggregates);
0. (cont., M1b-3, migration_people.py) the members to be (``members``: the pool's ``admins`` and ``users`` groups and its
   accounts; refuses with no enabled admin to be, or while an account in neither group owns deployment rows; the
   projects naming someone who will not be a member, counted); the deployment's tokens and grants
   (``tokens_and_grants``, counted); its live review links and enabled forms (``review_links_and_forms``: refuses on
   an enabled form whose id no public route routes); the review links of a project the deployment deleted
   (``no_deleted_project_links``: refuses until the sweep removed them, by project, never a link's id); the webhook
   senders of the last 30 days (``webhook_senders``);
   the public senders against the freeze (``public_senders_retry``) and the freeze's lower bound
   (``freeze_estimate``);
0. (cont.) the stream consumers skip the migration's own writes and only those (``stream_consumers_skip``:
   shared/migration_writes.py's decision, imported from this checkout and run on stand-in records);
0. (cont., 7.610.00) voc-projects' TTL is on, on ``ttl`` (``projects_ttl_on``: DescribeTimeToLive, its status
   ``ENABLED``; the deploy with ``-c enableProjectsTtl=true`` turns it on, docs/deployment.md): M3's delta and routes
   take a row past its ``ttl`` for an expiry, which holds only once DynamoDB sweeps the table; the operator needs
   ``dynamodb:DescribeTimeToLive`` on voc-projects. M3's precondition: asked by M3's run and by this command, never by
   M2's steps (``projects_ttl``), which only copy.

What it cannot check yet, each named and refusing until the slice that builds it (``DECLARED``, each held to the code
or the design by a test), and the parts of M1 still to build (``NOT_BUILT``, empty since M1b-3): so it never reports
ready on a check it does not make.

The report (``--report``, JSON, written on every outcome; by default under ``~/voc-migrate-reports/``, outside the
checkout, so it never dirties the tree the next run checks) holds counts, project, form and workspace ids, plugin
ids, the region, the stacks and the checkout's commit, and the sort keys of Radar's settings rows other than its own
(``radar_settings_other``) when shaped like a setting's name (migration_families.py ``PLAIN_SORT_KEY``; any other is
only counted): no account, no sub, no name, no token's or link's id, no content, and no environment value but
``APP_VERSION``.
Exit status as S0's: 0 ready, 1 refused (each reason named), 2 an AWS error or a setup it cannot read (named).

Usage (from voc-datalake/, a clean checkout of the deployed release):
    .venv/bin/python scripts/workspaces/migrate_default.py [--prefix PREFIX] [--report PATH] [--region REGION]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Final, cast

# S0's script, and through it the backfill's (their keys and rules, never a copy; they put lambda/ there too, but
# script_paths below does it first).
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'projects'))
sys.path.insert(0, str(Path(__file__).resolve().parent))  # migration_families and script_paths, beside this script

import script_paths  # noqa: F401 — first: lambda/ on sys.path (shared.*, before S0 puts it there too; 7.605.00)

# isort: split
import migrate_hold_alarm as hold_alarm  # this folder: the names of M3's own schedules (its hold group)
import migration_families as families  # this folder, on the path just above
import migration_people as people  # this folder too
import migration_quiet as quiet  # this folder too
import switch_projects as s0  # pyright: ignore[reportMissingImports]  # found through the path set just above, at run time
from botocore.exceptions import BotoCoreError, ClientError

from shared import migration_lock
from shared.export_jobs import ERASURE_HOLDER_PREFIX
from shared.migration_freeze import M3_HOLDER_PREFIX, hold_row
from shared.platform_workspaces import MIGRATION_ACTOR
from shared.retention_defaults import RETENTION_DEFAULTS_KEY, STATE_STRIPPED
from shared.workspace_ids import ACTIVE, DEFAULT_WORKSPACE_SLUG, MIGRATING, RESERVED_WORKSPACE_SLUGS
from shared.ws_repo import DELETING, PROJECT_CLAIM_PREFIX, WorkspaceScope

DATALAKE: Final = Path(__file__).resolve().parents[2]
#: Where api/projects_handler.py, which holds ``NOT_YET``, is imported from.
API_DIR: Final = DATALAKE / 'lambda' / 'api'
#: The repo-root package.json: the one CDK sets ``APP_VERSION`` from (lib/utils/connector-version.ts).
PACKAGE_JSON: Final = DATALAKE.parent / 'package.json'
#: The plugins whose manifests name the webhooks (the checkout's: the release's, as the release check requires).
PLUGINS_DIR: Final = DATALAKE / 'plugins'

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
#: each to what shows it unbuilt): (precondition, name, why). Empty since 3g3-c slice 2b: 2's ``family_forms`` (the
#: engineering agents' form) left it with what its tie names (test_migrate_default_engineering_tie.py): the board API's
#: and the broker's writes refused under the freeze, a live engineering run counted busy, and an erasure by email
#: reaching M2's engineering copies before M3's step 7. Precondition 2 is judged by ``families_have_workspace_forms``.
DECLARED: Final = cast('tuple[tuple[int, str, str], ...]', ())  # its shape kept (a type checker narrows a bare ())
#: The parts of M1 not built yet, by precondition (0: M1's own counts), each refusing as not checked: none since
#: M1b-3 built the last six (kept, so a later part of M1 can name itself here first).
NOT_BUILT: tuple[tuple[int, str], ...] = ()  # not Final: a Final () would type its entries as never
#: ``--wait``: at most an hour, sampled every half minute (the design's bounded wait for running work to end).
MAX_WAIT: Final = 3600
WAIT_INTERVAL: Final = 30
#: The buckets whose objects the migration counts, by logical id prefix, and each one's prefix kinds.
BUCKETS: Final = {'raw': 'RawDataBucket', 'import': 'S3ImportBucket'}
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
    #: A workspace's ``META`` (its status and creator), or None: whether the slug's holder is the migration's own.
    workspace_meta: Callable[[str], Mapping[str, Any] | None]
    #: The claims counted (a page, the pages at most, the migration's own default's id: its claims not counted).
    claims: Callable[[int, int, str | None], tuple[int, list[str]]]
    retention_state: Callable[[], str | None]
    #: (7.610.00) voc-projects' ``TimeToLiveDescription`` (DescribeTimeToLive), or None when DynamoDB answered none.
    projects_ttl: Callable[[], Mapping[str, Any] | None]
    queue_depths: Callable[[], Mapping[str, int | None]]
    family_rows: Callable[[int], Iterable[families.Row]]
    work: Callable[[int, Iterable[str]], Mapping[str, int | None]]
    schedules: Callable[[int], Iterable[quiet.Schedule]]
    prefixes: Callable[[int], Mapping[str, quiet.PrefixCount]]
    #: M1b-3's (migration_people.py): the pool (None: no user pool in the core stack), whether an account owns
    #: deployment rows, each project's subjects, the tokens' rows, the review links' rows, the forms, the webhook
    #: plugins and each one's deliveries (None: not read).
    pool: Callable[[int], people.People | None]
    owns_rows: Callable[[str], bool]
    project_people: Callable[[int], Iterable[tuple[str, frozenset[str]]]]
    tokens: Callable[[int], Iterable[Mapping[str, Any]]]
    links: Callable[[int], Iterable[Mapping[str, Any]]]
    #: The deployment's review links whose project it deleted, by project (migration_people.py
    #: ``deleted_project_links``): their links' counts, never a link's id.
    deleted_links: Callable[[int], Mapping[str, int]]
    forms: Callable[[int], Iterable[tuple[str, bool]]]
    webhook_plugins: Callable[[], Iterable[str]]
    deliveries: Callable[[str], int | None]
    #: Precondition 7: the migration lock's live holder (shared/migration_lock.py ``holder``), or None.
    lock_holder: Callable[[], str | None]
    #: (7.596.00's landing fix) M3's freeze row's holder (shared/migration_freeze.py ``hold_row``: one strongly
    #: consistent GetItem), or None with no row or one not M3's; a failed read raises. The default reads no row, so a
    #: caller that wires none always counts the intake queue (the safe side).
    freeze_holder: Callable[[], str | None] = lambda: None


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


#: The checkout's files precondition 3's second half reads (``DATALAKE``-relative, read when the check runs).
S12A_FILES: Final = {
    'aspect': 'lib/utils/workspaces-native.ts',
    'record_read': 'lib/utils/deployed-record-read.ts',
    'workspaces_api': 'lambda/api/workspaces_handler.py',
    'web_list': 'frontend/src/api/workspacesApi.ts',
    'web_switch': 'frontend/src/workspace/workspacesRequired.ts',
}
#: The projects request the 409's probe sends (method, path, template), with no ``X-Workspace-Id``: nothing resolved.
_NO_WORKSPACE_ROUTE: Final = ('GET', '/projects', '/projects')
#: The web app reads this code to send a caller to the first run (frontend/src/workspace/workspacesRequired.ts).
WORKSPACE_REQUIRED_CODE: Final = 'workspace_required'


def _checkout_text(piece: str) -> str | None:
    """One of ``S12A_FILES`` as the checkout holds it, or None when it is not there."""
    path = DATALAKE / S12A_FILES[piece]
    return path.read_text('utf-8') if path.is_file() else None


def _switch_missing() -> str | None:
    """The projects' switch (S12a-1): ``PROJECTS_RESOLVE`` exactly ``true`` turns it on, anything else off."""
    from shared import project_request_scope

    decide = project_request_scope.resolve_switch
    on_alone = (decide({'PROJECTS_RESOLVE': 'true'}) is True and decide({}) is False
                and decide({'PROJECTS_RESOLVE': 'True'}) is False)
    return None if on_alone else 'resolve_switch does not turn on for PROJECTS_RESOLVE=true alone'


def _aspect_missing() -> str | None:
    """The CDK aspect that sets the switch on every Lambda (lib/utils/workspaces-native.ts), the names the Python
    side reads."""
    text = _checkout_text('aspect')
    if text is None:
        return f"{S12A_FILES['aspect']} is not in the checkout"
    sets = all(re.search(pattern, text) is not None for pattern in _ASPECT_NAMES)
    return None if sets else 'no aspect sets PROJECTS_RESOLVE=true'


#: What the aspect's file must hold (any quote, a type or ``as const`` tolerated): the variable's name and value, as
#: shared/project_request_scope.py ``RESOLVE_ENV`` and ``RESOLVE_ON`` read them, and the aspect setting them.
_ASPECT_NAMES: Final = (
    r"""PROJECTS_RESOLVE_ENV\b[^=\n]*=\s*(['"`])PROJECTS_RESOLVE\1""",
    r"""PROJECTS_RESOLVE_ON\b[^=\n]*=\s*(['"`])true\1""",
    r'addEnvironment\(\s*PROJECTS_RESOLVE_ENV\s*,\s*PROJECTS_RESOLVE_ON\s*[,)]',
)


def _defines(text: str, name: str) -> bool:
    """Whether TypeScript ``text`` defines ``name``: a function, or a const or let it is assigned to."""
    return re.search(rf'\bfunction\s+{name}\b|\b(?:const|let)\s+{name}\b\s*[:=]', text) is not None


def _workspace_required_missing() -> str | None:
    """The 409 ``workspace_required`` (S12a-2a): with the switch on, the projects API's seam refuses a request that
    names no workspace. Asked of the handler's own seam (api/projects_handler.py ``_request_scope_of``) on a stand-in
    request, the switch on for the call only (restored whatever it answers)."""
    from shared import project_request_scope
    from shared.exceptions import ApiError

    if str(API_DIR) not in sys.path:
        sys.path.insert(0, str(API_DIR))
    import projects_handler

    seam = getattr(projects_handler, '_request_scope_of', None)
    words = getattr(project_request_scope, 'WORKSPACE_REQUIRED', None)
    if not callable(seam) or not isinstance(words, str):
        return 'api/projects_handler.py has no seam that refuses (_request_scope_of, WORKSPACE_REQUIRED)'
    switch = project_request_scope.RESOLVE
    project_request_scope.RESOLVE = True
    try:
        seam({'headers': {}}, *_NO_WORKSPACE_ROUTE)
    except ApiError as refusal:
        if (refusal.status_code, refusal.code, refusal.message) == (409, WORKSPACE_REQUIRED_CODE, words):
            return None
        return f'a request naming no workspace is answered {refusal.status_code} {refusal.code}'
    finally:
        project_request_scope.RESOLVE = switch
    return 'a projects request naming no workspace is served with the switch on'


def _first_run_missing() -> str | None:
    """``GET /me/workspaces`` says ``workspaces_required`` with the switch on (S12a-2b), and the web app reads it: the
    list's schema takes ``workspaces_required: true`` and hands it to the store, which also takes the 409's code."""
    server = _checkout_text('workspaces_api') or ''
    if re.search(r"""(['"])workspaces_required\1\s*:""", server) is None:
        return f"{S12A_FILES['workspaces_api']} does not answer workspaces_required"
    web, store = _checkout_text('web_list') or '', _checkout_text('web_switch') or ''
    reads = (re.search(r'workspaces_required\s*:\s*z\.literal\(\s*true\s*\)', web) is not None
             and 'setWorkspacesRequired(' in web and _defines(store, 'setWorkspacesRequired')
             and re.search(rf"""(['"`]){WORKSPACE_REQUIRED_CODE}\1""", store) is not None)
    return None if reads else f"the web app ({S12A_FILES['web_list']}, {S12A_FILES['web_switch']}) does not read it"


def _deployed_record_missing() -> str | None:
    """The switch's deployed record (7.326.00): written while on, read back by a synth with it off."""
    text = _checkout_text('aspect') or ''
    if not (_defines(text, 'writeDeployedRecord') and _defines(text, 'checkDeployedRecord')):
        return f"{S12A_FILES['aspect']} does not write it and check it back (writeDeployedRecord, checkDeployedRecord)"
    if _checkout_text('record_read') is None:
        return f"{S12A_FILES['record_read']} is not in the checkout"
    return None


#: The workspace the agent part's stand-in run names: well formed, so the call may send it; nothing is sent.
_STAND_IN_WORKSPACE: Final = 'ws_00000000000000000000000000'
#: The variable naming the projects function ``principal.projects`` invokes (agents/principal.py): cleared for the call.
_AGENT_FUNCTION_ENV: Final = 'PROJECTS_FUNCTION'


def _agent_call_missing() -> str | None:
    """S12a-2's agent part: an agent's or workflow's call names the run's workspace (agents/principal.py ``call``,
    its ``X-Workspace-Id``), so with the switch on a run's project call is not the 409 of one naming none. Asked of
    ``projects`` itself, its claims naming a stand-in workspace, ``call_domain`` replaced for that call by one that
    builds the event as the real one does (shared/mcp_delegate.py ``build_proxy_event``) and sends nothing (restored
    whatever it answers). Nothing can be sent by construction: the stand-in replaces ``call_domain`` in
    shared/mcp_delegate.py too, and ``PROJECTS_FUNCTION`` is cleared for the call (the real one refuses a call naming
    no function before any invoke). Runs carrying a workspace are 3g3-r's: the run's Lambdas still refuse one."""
    from agents import principal
    from agents.plan_identity import WORKSPACE_CLAIM
    from shared import mcp_delegate
    from shared.mcp_delegate import DomainResult, build_proxy_event

    named: list[object] = []

    def stand_in(call: Any, *, claims: Mapping[str, str], workspace: str | None = None) -> Any:
        named.append(build_proxy_event(call, claims, workspace)['headers'].get('X-Workspace-Id'))
        return DomainResult(status_code=200, payload={})

    real, real_delegate = principal.call_domain, mcp_delegate.call_domain
    function = os.environ.pop(_AGENT_FUNCTION_ENV, None)
    principal.call_domain = mcp_delegate.call_domain = stand_in
    try:
        principal.projects('GET', '/projects', {'sub': 'agent:migration-check', WORKSPACE_CLAIM: _STAND_IN_WORKSPACE})
    finally:
        principal.call_domain, mcp_delegate.call_domain = real, real_delegate
        if function is not None:
            os.environ[_AGENT_FUNCTION_ENV] = function
    if named == [_STAND_IN_WORKSPACE]:
        return None
    return "an agent's project call names no workspace for a run whose claims name one"


#: S12a's parts (7.294.00's switch to 7.326.00's record, then its agent part), each piece precondition 3 asks of the
#: release: its name in a refusal, and what says it is missing (None: present), in the order they landed. The born
#: retention row (M0c's, 7.310.00) is a born deployment's: a migrated one's row is precondition 9's.
S12A_PIECES: Final = (
    ("the projects' switch (shared/project_request_scope.py resolve_switch)", _switch_missing),
    ("the switch's CDK aspect (lib/utils/workspaces-native.ts)", _aspect_missing),
    ('the 409 workspace_required (api/projects_handler.py)', _workspace_required_missing),
    ("GET /me/workspaces' workspaces_required and the web app's first run", _first_run_missing),
    ("the switch's deployed record (lib/utils/deployed-record-read.ts)", _deployed_record_missing),
    ("S12a-2's agent part (agents/principal.py call)", _agent_call_missing),
)
S12A_CONFIRMED: Final = ("S12a's server switch, its record, the 409, the web app's first run and its agent part are in "
                         "the checkout: the projects' switch, on for PROJECTS_RESOLVE=true alone, and the CDK aspect "
                         "that sets it; the 409 workspace_required for a projects request naming no workspace; GET "
                         "/me/workspaces' workspaces_required and the web app's reader; the switch's deployed record; "
                         "an agent's or workflow's call naming the run's workspace (runs carrying one: 3g3-r)")


def s12a_check(judged: bool) -> Check:
    """Precondition 3, its second half, S12a's built parts: its server switch, its record, the 409, the web app's
    first run and its agent part are in the release (``S12A_PIECES``, each judged from this checkout). Refuses naming
    the first piece missing; a piece that cannot be imported or read is missing, never a pass. The switch, the 409 and
    the agent's call run in this process on stand-in requests: nothing is read from AWS or sent. Not judged when the
    checkout is not the release. The web app's files are read from the checkout too: the web bundle carries no
    ``APP_VERSION``, so this assumes it was deployed from the same release as the functions."""
    if not judged:
        return Check(3, 's12a', False, 'not judged: the checkout is not the release')
    for piece, missing in S12A_PIECES:
        try:
            why = missing()
        except Exception as error:  # noqa: BLE001  a piece that cannot be imported or read is missing, named
            why = f'it could not be read: {type(error).__name__}'
        if why is not None:
            return Check(3, 's12a', False, f"S12a's built parts are not all in the checkout: {piece}: {why}")
    return Check(3, 's12a', True, S12A_CONFIRMED)


def migration_lock_check(read: Callable[[], str | None], own: str | None = None) -> Check:
    """Precondition 7: the migration lock (shared/migration_lock.py) is free: no erasure or retention window of the
    deployment's scope and no migration step holds it. A held lock refuses, naming the kind of holder only (a run's
    id is no one's, but the operator needs only to wait); a failed read is the run's AWS error, never free. ``own``:
    the holder of the run asking, M3's cut-over, which checks every precondition again under its own freeze and lock
    (scripts/workspaces/migrate_cutover.py); that one holder passes, any other still refuses."""
    held = read()
    if held is None:
        return Check(7, 'migration_lock', True, 'free')
    if own is not None and held == own:
        return Check(7, 'migration_lock', True, "held by this cut-over's own run")
    who = ('an erasure or a retention window of the deployment' if held.startswith(ERASURE_HOLDER_PREFIX)
           else 'a migration step' if held.startswith(migration_lock.MIGRATION_HOLDER_PREFIX) else 'an unknown holder')
    return Check(7, 'migration_lock', False, f'held by {who}: run the dry run again once it ends')


#: A well-formed workspace id that names no workspace: the erasure's decision is asked about it on stand-in answers.
PROBE_WORKSPACE: Final = 'ws_00000000000000000000000000'


class _StatusOnly:
    """A stand-in voc-workspaces that answers every read with one ``META`` holding ``status``: the erasure's own
    decision runs on it, in this process, and nothing is read from or written to AWS."""

    def __init__(self, status: str) -> None:
        self._status = status

    def get_item(self, **_request: Any) -> dict[str, Any]:
        return {'Item': {'status': self._status}}


#: Stand-in stream records the consumers' decision is asked about: (event, new image, old image, skipped?).
_MARK, _OTHER_MARK = {'S': '2026-12-05T00:00:00+00:00'}, {'S': '2026-12-05T01:00:00+00:00'}
_CONSUMER_PROBES: Final = (
    ('INSERT', {'migrated_at': _MARK}, None, True),  # the copy's insert
    ('MODIFY', {'migrated_at': _OTHER_MARK}, {'migrated_at': _MARK}, True),  # the delta's rewrite
    ('INSERT', {'pk': {'S': 'x'}}, None, False),  # an application's write
    ('MODIFY', {'migrated_at': _MARK, 'x': {'S': 'y'}}, {'migrated_at': _MARK}, False),  # an edit of a copied item
    ('MODIFY', {'pk': {'S': 'x'}}, {'migrated_at': _MARK}, False),  # an application's whole-item put over a copy
    ('REMOVE', None, {'migrated_at': _MARK}, False),  # never skipped, whoever deleted
)


def consumers_skip_check(judged: bool) -> Check:
    """Precondition 0 (the design's "Counts, digests and checkpoints"): every stream consumer skips the migration's
    own writes and only those. The aggregator, the one DynamoDB stream consumer, decides with
    shared/migration_writes.py ``is_migration_write`` (imported from this checkout), run here on stand-in records:
    the copy's insert and the delta's rewrite skipped, an application's write, an edit of a copied item and a removal
    never. A property of the code: not judged when the checkout is not the release; a module that cannot be imported
    is a setup error, never a pass."""
    if not judged:
        return Check(0, 'stream_consumers_skip', False, 'not judged: the checkout is not the release')
    try:
        from shared import migration_writes
    except Exception as error:  # any failure to import is a refusal to judge, named
        raise SetupError(f'shared/migration_writes.py could not be imported: {type(error).__name__}') from error
    decide = getattr(migration_writes, 'is_migration_write', None)
    if not callable(decide):
        raise SetupError('shared/migration_writes.py has no is_migration_write')
    right = all(decide(event, new, old) is skipped for event, new, old, skipped in _CONSUMER_PROBES)
    return Check(0, 'stream_consumers_skip', right,
                 "the consumers' rule (shared/migration_writes.py) skips the migration's own writes, and only those"
                 if right
                 else "the stream consumers' decision does not skip the migration's own writes alone")


def erasure_reaches_check(judged: bool) -> Check:
    """Precondition 8: the erasure reaches a ``migrating`` workspace as it reaches an active one: its exports step
    (jobs/retention/exports.py, the design's named one, imported from this checkout) takes default's export lock
    while the migration copies: its own decision, ``erasure_reaches``, is run on a stand-in ``META`` reading
    ``active`` and one reading ``migrating`` (each must be reached) and one reading ``deleting`` (must not). A
    property of the code: not judged when the checkout is not the release; a module that cannot be imported, or has no
    such decision, is a setup error, never a pass."""
    if not judged:
        return Check(8, 'erasure_migrating', False, 'not judged: the checkout is not the release')
    try:
        from jobs.retention import exports
    except Exception as error:  # any failure to import is a refusal to judge, named
        raise SetupError(f'jobs/retention/exports.py could not be imported: {type(error).__name__}') from error
    decide = getattr(exports, 'erasure_reaches', None)
    if not callable(decide):
        raise SetupError('jobs/retention/exports.py has no erasure_reaches')
    scope = WorkspaceScope(PROBE_WORKSPACE)
    reached = all(decide(_StatusOnly(status), scope) is expected
                  for status, expected in ((ACTIVE, True), (MIGRATING, True), (DELETING, False)))
    return Check(8, 'erasure_migrating', reached,
                 'the erasure reaches a migrating workspace as an active one' if reached
                 else "the erasure's exports step does not reach a 'migrating' workspace")


def is_migrations_default(meta: Mapping[str, Any] | None) -> bool:
    """A workspace M2's create-default made (scripts/workspaces/migrate_copy.py): ``migrating`` and created by the
    migration; a workspace an admin made never is (its ``created_by`` is a sub)."""
    return meta is not None and meta.get('status') == MIGRATING and meta.get('created_by') == MIGRATION_ACTOR


def migrations_default(readers: Readers) -> tuple[str | None, bool]:
    """The ``default`` slug's holder, and whether it is the migration's own default."""
    holder = readers.slug_holder(DEFAULT_WORKSPACE_SLUG)
    return holder, holder is not None and is_migrations_default(readers.workspace_meta(holder))


def slug_check(holder: str | None, judged: bool = True, ours: bool = False) -> Check:
    """Precondition 4: ``default`` is reserved (a property of the code: not judged when the checkout is not the
    release) and no workspace holds it but the migration's own default (``ours``: M2's create-default made it), so
    M1 run again after M2's first step still judges the rest (the data's: always read)."""
    if holder is not None and not ours:
        return Check(4, 'default_slug', False, f"the workspace {holder} holds the slug 'default': the maintainers' call")
    held = 'free' if holder is None else f"held by the migration's own default {holder}"
    if not judged:
        return Check(4, 'default_slug', False, f"{held}; reserved not judged: the checkout is not the release")
    if DEFAULT_WORKSPACE_SLUG not in RESERVED_WORKSPACE_SLUGS:
        return Check(4, 'default_slug', False, "'default' is not reserved in this release")
    return Check(4, 'default_slug', True, f'reserved and {held}')


def claims_check(read: Callable[[int, int, str | None], tuple[int, list[str]]], max_pages: int,
                 own_default: str | None = None) -> Check:
    """Precondition 5: no ``PROJECT_ID#`` claim (none can exist while no route passes a workspace) but those naming
    the migration's own default (``own_default``: M2's projects step claims each deployment project id for it, as a
    workspace's create does; M1 run again after it still judges the rest); a bound reached refuses this check,
    named, never a partial count."""
    try:
        found, first = read(CLAIM_PAGE, max_pages, own_default)
    except PageCapReached as bound:
        return Check(5, 'no_project_claims', False, f'not counted: {bound}')
    return Check(5, 'no_project_claims', found == 0,
                 'none' if found == 0 else f'{found} claims, the first: {", ".join(first)}')


def queues_check(depths: Mapping[str, int | None], prefix: str = '', samples: int = 1,
                 held: Mapping[str, int | None] | None = None) -> Check:
    """Precondition 6, its queues: the named failure queues are found, every count read, every queue empty (in the
    last of ``samples`` samples: ``--wait`` samples again while anything is busy). ``held``: the email intake's queue
    left out under M3's own freeze (``held_intake``), said in the detail."""
    sampled = 'one sample' if samples == 1 else f'the last of {samples} samples'
    if held:
        waiting = sum(count or 0 for count in held.values())
        sampled += f'; the email intake queue is held by its intake under the freeze: {waiting} waiting, not counted'
    missing = [name for name in FAILURE_QUEUES if not any(is_queue(found, name, prefix) for found in depths)]
    if missing:
        return Check(6, 'queues_empty', False, f'failure queues not found in the stacks: {", ".join(missing)}')
    unread = sorted(name for name, count in depths.items() if count is None)
    if unread:
        return Check(6, 'queues_empty', False, f'counts SQS did not answer: {", ".join(map(shown_queue, unread))}')
    busy = {name: count for name, count in sorted(depths.items()) if count}
    if not busy:
        return Check(6, 'queues_empty', True, f'{len(depths)} queues empty ({sampled}, SQS approximate counts)')
    failing = [name for name in busy if any(is_queue(name, base, prefix) for base in FAILURE_QUEUES)]
    named = ', '.join(f'{shown_queue(name)}: {count}' + (' (a failure queue)' if name in failing else
                                                          ' (work in flight)') for name, count in busy.items())
    return Check(6, 'queues_empty', False,
                 f'messages waiting ({sampled}; any scope: M1 cannot tell whose; approximate): {named}')


def work_check(counts: Mapping[str, int | None], samples: int = 1) -> Check:
    """Precondition 6, the rest of quiescence: no job, assist, agent run, plan, product extract, product document
    extraction, memory import, erasure, reprocess, run or state machine execution of the deployment's running
    (migration_quiet.WORK)."""
    passed, detail = quiet.work_verdict(counts)
    return Check(6, 'quiescence_work', passed, detail + ('' if samples == 1 else f' (the last of {samples} samples)'))


def schedules_check(read: Callable[[int], Iterable[quiet.Schedule]], max_pages: int,
                    own: frozenset[str] = frozenset()) -> Check:
    """Precondition 6, the schedules: each one that is on skips the deployment's branch while frozen
    (migration_quiet.py ``SCHEDULE_SKIPS`` and every plugin's tick); past a page cap it refuses. ``own``
    (``own_schedules``): the names of the schedules M3 made for its own run, left out and named (7.610.00)."""
    try:
        schedules, left = quiet.left_out_own(read(max_pages), own)
    except quiet.CapReached as bound:
        return Check(6, 'schedules', False, f'not listed: {bound}: raise --max-pages')
    passed, detail = quiet.schedules_verdict(schedules)
    return Check(6, 'schedules', passed, detail + (f' (left out, M3\'s own for this run: {", ".join(left)})'
                                                   if left else ''))


def own_schedules(readers: Readers, own_lock_holder: str | None) -> frozenset[str]:
    """(7.610.00) The names of the schedules M3 made in its hold group for the run checking under its own lock: its
    freeze check (put just before its freeze row lands) and its hold's end, for this run's holder and, while this run
    holds the lock, for the M3 freeze row it resumed (migrate_cutover.py ``_standing_freeze`` puts the check for that
    row's own holder). Nothing without ``own_lock_holder`` or when the lock is not this run's."""
    if own_lock_holder is None or readers.lock_holder() != own_lock_holder:
        return frozenset()
    standing = readers.freeze_holder()
    holders = {own_lock_holder} | ({standing} if standing and standing.startswith(M3_HOLDER_PREFIX) else set())
    names: set[str] = set()
    for holder in holders:
        try:
            names |= {hold_alarm.freeze_schedule_name(holder), hold_alarm.schedule_name(holder)}
        except ValueError:   # a holder that makes no schedule name has no schedule of its own
            continue
    return frozenset(names)


def prefixes_check(read: Callable[[int], Mapping[str, quiet.PrefixCount]], max_pages: int
                   ) -> tuple[Check, Mapping[str, quiet.PrefixCount] | None]:
    """M1's counts, the S3 prefixes: every object under a prefix the design places, none under a blocker's; past the
    page cap it refuses, never a partial count."""
    try:
        counts = read(max_pages)
    except quiet.CapReached as bound:
        return Check(0, 's3_prefixes', False, f'not counted: {bound}: raise --max-pages'), None
    passed, detail = quiet.prefixes_verdict(counts)
    return Check(0, 's3_prefixes', passed, detail), counts


def prefixes_block(counts: Mapping[str, quiet.PrefixCount] | None) -> dict[str, Any]:
    """The report's per-prefix counts (each prefix by its name or as hidden; counts only, never an object's key)."""
    return {name: {'kind': entry.kind, 'current': entry.current, 'noncurrent': entry.noncurrent,
                   'delete_markers': entry.markers,
                   # moves, but no M2 step copies it yet: refused with the blockers' objects (s3_prefixes)
                   **({'awaiting_step': True} if quiet.awaiting_step(name, entry.kind) else {})}
            for name, entry in sorted((counts or {}).items())}


def _not_read(bound: Exception) -> str:
    return f'not read: {bound}' + (': raise --max-pages' if isinstance(bound, quiet.CapReached) else '')


def members_check(readers: Readers, max_pages: int) -> tuple[Check, frozenset[str] | None, dict[str, Any]]:
    """M1's members (precondition 0): who becomes default's member, with no enabled admin to be or an account in
    neither group owning deployment rows refusing, and the projects naming someone who will not be one (counted, the
    first ids named). Any reading not made refuses; the members to be go on to the tokens' check (None: not read)."""
    try:
        found = readers.pool(max_pages)
        if found is None:
            return Check(0, 'members', False, f'not read: no {people.USER_POOL_LOGICAL_ID} in the core stack'), None, {}
        owning = {sub: readers.owns_rows(sub) for sub in people.outside(found)}
        projects = list(readers.project_people(max_pages))
    except (quiet.CapReached, people.NotRead) as bound:
        return Check(0, 'members', False, _not_read(bound)), None, {}
    members = frozenset(people.member_roles(found))
    counts = people.members_counts(found, owning)
    passed, detail = people.members_verdict(counts)
    naming = people.projects_naming_others(projects, members)
    detail += (f'; {len(naming)} of {len(projects)} projects name someone who will not be a member'
               + (f' (invite them before the cut-over), the first: {", ".join(naming[:FIRST_IDS])}' if naming else ''))
    return Check(0, 'members', passed, detail), members, {
        **counts, 'projects': len(projects), 'projects_naming_non_members': len(naming),
        'first_projects': naming[:FIRST_IDS]}


def tokens_check(readers: Readers, max_pages: int, members: frozenset[str] | None, now: datetime
                 ) -> tuple[Check, dict[str, Any]]:
    """The deployment's tokens and grants (precondition 0), counted: live, pinned or not, and those whose owner will
    not be a member of default. Refuses only on a reading not made (the members' too)."""
    if members is None:
        return Check(0, 'tokens_and_grants', False, 'not judged: the members were not read'), {}
    try:
        rows = list(readers.tokens(max_pages))
    except quiet.CapReached as bound:
        return Check(0, 'tokens_and_grants', False, _not_read(bound)), {}
    counts = people.token_counts(rows, members, now)
    return Check(0, 'tokens_and_grants', True, people.tokens_detail(counts)), counts


def links_and_forms_check(readers: Readers, max_pages: int, now: datetime) -> tuple[Check, dict[str, Any]]:
    """The deployment's live review links and enabled forms (precondition 0), each a route to write at M3; refuses on
    an enabled form whose id no public route routes, and on a reading not made."""
    try:
        links = people.live_links(readers.links(max_pages), now)
        forms = list(readers.forms(max_pages))
    except (quiet.CapReached, people.NotRead) as bound:
        return Check(0, 'review_links_and_forms', False, _not_read(bound)), {}
    passed, detail, block = people.forms_verdict(links, forms)
    return Check(0, 'review_links_and_forms', passed, detail), block


def deleted_links_check(read: Callable[[int], Mapping[str, int]], max_pages: int) -> Check:
    """Precondition 0: no review link of a project the deployment deleted. The projects' wave's ``docshares`` step
    refuses each (``deleted_project_link``: its secret id and its reviewers' addresses must never be copied where M3
    routes them), so M1 names them first, by project (never a link's id): the sweep removes them."""
    try:
        found = read(max_pages)
    except (quiet.CapReached, people.NotRead) as bound:
        return Check(0, 'no_deleted_project_links', False, _not_read(bound))
    if not found:
        return Check(0, 'no_deleted_project_links', True, 'no review link of a deleted project')
    first = ', '.join(list(found)[:FIRST_IDS])
    return Check(0, 'no_deleted_project_links', False,
                 f'{sum(found.values())} review links of {len(found)} deleted projects ({first}): run '
                 f'scripts/projects/sweep_deleted_project_reviews.py first (a project with no META: with '
                 f'--include-missing-meta, once no project import runs)')


def senders_checks(readers: Readers, counts: Mapping[str, families.FamilyCount] | None,
                   objects: Mapping[str, quiet.PrefixCount] | None) -> tuple[list[Check], dict[str, Any]]:
    """The webhook senders of the last 30 days, the public senders against the freeze, and the freeze's lower bound
    with its parts (the families' rows, the objects to copy: not estimated when either was not counted)."""
    plugins = list(readers.webhook_plugins())
    passed, detail = people.webhooks_verdict({plugin: readers.deliveries(plugin) for plugin in plugins})
    rows = None if counts is None else sum(entry.rows for entry in counts.values())
    copied = None if objects is None else sum(entry.current for entry in objects.values() if entry.kind == quiet.MOVES)
    estimated, estimate, block = people.freeze_estimate(rows, copied)
    return [Check(0, 'webhook_senders', passed, detail),
            Check(0, 'public_senders_retry', *people.senders_verdict(plugins)),
            Check(0, 'freeze_estimate', estimated, estimate)], block


def shown_queue(name: str) -> str:
    """A queue's name as the report shows it: its account id replaced (the report never holds an account)."""
    return re.sub(r'-\d{12}-', '-<account>-', name)


def is_queue(name: str, base: str, prefix: str = '') -> bool:
    """Whether a queue's name is ``base``'s as lib/utils/naming.ts ``uniqueName`` builds it: the deployment's prefix,
    the base, then the account and the region (``b-voc-processing-dlq-111122223333-eu-west-1``)."""
    return quiet.is_named(name, base, prefix)


#: (7.596.00) The email intake's base name (lib/stacks/ingestion-stack.ts): its queue's and its function's alike.
EMAIL_INTAKE_BASE: Final = 'voc-email-intake'
#: The first release whose email intake decides no email while M3's freeze row stands (8.00.00, the public release
#: of the branch work numbered 7.595.00; lambda/email_intake/intake.py ``deployment_context``): its waiting mail sits
#: in its queue, in flight. No earlier public release holds it (7.09.05 is the one before 8.00.00).
INTAKE_HOLDS_ITS_MAIL: Final = (8, 0, 0)


def _release(value: str | None) -> tuple[int, ...] | None:
    """An ``APP_VERSION`` as numbers (``8.0.0``), or None when it is none or not three numbers."""
    parts = (value or '').split('.')
    return tuple(int(part) for part in parts) if len(parts) == 3 and all(part.isdigit() for part in parts) else None


def intake_holds_its_mail(deployed: Mapping[str, str | None], prefix: str = '') -> bool:
    """Whether the stacks' one email intake function reports a release that decides no email under M3's freeze
    (``INTAKE_HOLDS_ITS_MAIL`` or later): no intake, two, or a version that cannot be read is not."""
    versions = [value for name, value in deployed.items() if is_queue(name, EMAIL_INTAKE_BASE, prefix)]
    release = _release(versions[0]) if len(versions) == 1 else None
    return release is not None and release >= INTAKE_HOLDS_ITS_MAIL


def held_intake(read: Callable[[], Mapping[str, int | None]], prefix: str, held: dict[str, int | None]
                ) -> Callable[[], dict[str, int | None]]:
    """``read`` (the queues' depths) without the email intake's queue, its count kept in ``held`` for the report: only
    under M3's own freeze (an M3 row standing and the lock this run's: ``run_dry_run``), with an intake that holds its
    mail (``intake_holds_its_mail``), whose queue then carries no work, only mail waiting for the row to go. Its DLQ
    is another base, counted as before; a count SQS did not answer stays in, so it refuses as any unread count does.
    ``held`` is each sample's own."""
    def depths() -> dict[str, int | None]:
        held.clear()
        kept: dict[str, int | None] = {}
        for name, count in read().items():
            if count is not None and is_queue(name, EMAIL_INTAKE_BASE, prefix):
                held[name] = count
            else:
                kept[name] = count
        return kept
    return depths


def freeze_row_holder(workspaces: Any) -> str | None:
    """M3's freeze row's holder (shared/migration_freeze.py ``hold_row``: one strongly consistent GetItem; None for no
    row or one not M3's). A failed read raises."""
    holder = (hold_row(workspaces) or {}).get('holder')
    return str(holder) if holder else None


#: (7.610.00) The attribute voc-projects' TTL must be on: the one its expiring rows carry (lib/stacks/core-stack.ts,
#: ``enableProjectsTtl``; shared/review_links.py and the reviewers' rate rows write it).
PROJECTS_TTL_ATTRIBUTE: Final = 'ttl'


def projects_ttl_check(description: Mapping[str, Any] | None) -> Check:
    """(7.610.00) voc-projects' TTL is on, on ``ttl``: M3's delta and routes take a row past its ``ttl`` for an expiry,
    which holds only once DynamoDB sweeps it (docs/multi-workspace.md). Off, turning on, or on another attribute
    refuses by what it read; nothing read refuses too."""
    if description is None:
        return Check(0, 'projects_ttl_on', False, "not read: DescribeTimeToLive answered no description")
    status, attribute = description.get('TimeToLiveStatus'), description.get('AttributeName')
    if status == 'ENABLED' and attribute == PROJECTS_TTL_ATTRIBUTE:
        return Check(0, 'projects_ttl_on', True, f"ENABLED on {PROJECTS_TTL_ATTRIBUTE!r}")
    if status == 'ENABLED':
        return Check(0, 'projects_ttl_on', False, f"ENABLED on {attribute!r}, not on {PROJECTS_TTL_ATTRIBUTE!r}")
    if status == 'ENABLING':
        return Check(0, 'projects_ttl_on', False, 'ENABLING: run again once DynamoDB reads it ENABLED')
    if not isinstance(status, str) or not status:
        return Check(0, 'projects_ttl_on', False, 'no status read: DescribeTimeToLive named none')
    return Check(0, 'projects_ttl_on', False,
                 f"{status}: deploy with -c enableProjectsTtl=true (docs/deployment.md, after the owner's go and "
                 "the scan), then run again")


def read_projects_ttl(client: Any, table_name: str) -> Mapping[str, Any] | None:
    """(7.610.00) voc-projects' ``TimeToLiveDescription``: one DescribeTimeToLive (a failed read raises, the dry
    run's error)."""
    description = client.describe_time_to_live(TableName=table_name).get('TimeToLiveDescription')
    return description if isinstance(description, Mapping) else None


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
    and no row of a family with no workspace form yet or no M2 step to copy it (precondition 2: M2 refuses while one
    holds rows; families.py ``awaiting_step``)."""
    if counts is None:
        return [Check(0, 'families_placed', False, why), Check(2, 'families_have_workspace_forms', False, why)]
    unplaced = {name: entry for name, entry in sorted(counts.items()) if entry.kind == families.UNPLACED}
    # A family M1 places ``moves`` but no M2 step copies yet is refused as a blocker is (families.py ``awaiting_step``)
    blocked = {name: entry for name, entry in sorted(counts.items())
               if entry.kind == families.BLOCKER or families.awaiting_step(name, entry.kind, entry.tables)}
    placed = ('every row placed' if not unplaced else 'forms no family claims: ' + ', '.join(
        f"{name.split(':', 2)[1]} {name.split(':', 2)[2]} ({entry.rows} rows)" for name, entry in unplaced.items()))
    forms = ('none' if not blocked else 'rows of families with no workspace form or no M2 step yet: ' + ', '.join(
        f'{name} ({entry.rows} rows, {entry.personal} may hold a person\'s data{_sort_keys_shown(entry)})'
        for name, entry in blocked.items()))
    return [Check(0, 'families_placed', not unplaced, placed),
            Check(2, 'families_have_workspace_forms', not blocked, forms)]


def _sort_keys_shown(entry: families.FamilyCount) -> str:
    """A family's rows by sort key, for one whose form names them (families.py ``Form.names_sort_key``): each plain
    one by name, the rest only counted."""
    if not entry.sort_keys:
        return ''
    plain = sorted(sk for sk in entry.sort_keys if sk != families.NOT_PLAIN)
    other = entry.sort_keys.get(families.NOT_PLAIN, 0)
    return '; sort keys: ' + ', '.join([*plain, *([f'{other} not a plain name'] if other else [])])


def families_block(counts: Mapping[str, families.FamilyCount] | None) -> dict[str, Any]:
    """The report's per-family counts: each family's kind, rows, rows that may hold a person's data, and by table."""
    return {name: {'kind': entry.kind, 'rows': entry.rows, 'personal': entry.personal,
                   'tables': dict(sorted(entry.tables.items())),
                   # a form that names its sort keys: its rows by plain sort key, any other under '' (never shown)
                   **({'sort_keys': dict(sorted(entry.sort_keys.items()))} if entry.sort_keys else {}),
                   # moves, but no M2 step copies it yet: refused with the blockers (precondition 2)
                   **({'awaiting_step': True} if families.awaiting_step(name, entry.kind, entry.tables) else {})}
            for name, entry in sorted((counts or {}).items())}


def as_row(check: Check) -> dict[str, Any]:
    """A check as the report writes it (its fields by name: the report's shape is this, never the class's)."""
    return {'precondition': check.precondition, 'name': check.name, 'passed': check.passed, 'detail': check.detail}


def declared_checks() -> list[Check]:
    return [Check(number, name, False, why) for number, name, why in DECLARED]


def not_built_checks() -> list[Check]:
    return [Check(number, name, False, 'not checked yet: M1b') for number, name in NOT_BUILT]


def sampler(readers: Readers, max_pages: int
            ) -> Callable[[], tuple[Mapping[str, int | None], Mapping[str, int | None]]]:
    """One sample of the queues and the running work: every queue each time, and each kind of work until it reads
    zero (a kind once quiet is not read again while another is busy: a whole-table Scan is not repeated every half
    minute). A sample that looks quiet on an earlier zero reads every kind again, so quiet is only ever judged on one
    whole, fresh reading."""
    seen: dict[str, int | None] = {}

    def sample() -> tuple[Mapping[str, int | None], Mapping[str, int | None]]:
        busy = [kind for kind in quiet.WORK if seen.get(kind) != 0]
        seen.update(readers.work(max_pages, busy) if busy else {})
        depths = readers.queue_depths()
        if len(busy) < len(quiet.WORK) and quiet.is_quiet(depths, seen):
            seen.update(readers.work(max_pages, quiet.WORK))  # the earlier zeros, read again before quiet is judged
            depths = readers.queue_depths()  # and the queues after them: work that ended meanwhile left its message
        return depths, dict(seen)
    return sample


def run_dry_run(readers: Readers, *, version: str, clean: bool, not_yet: list[str], now: Callable[[], datetime],
                max_pages: int = MAX_PAGES, prefix: str = '', context: Mapping[str, Any] | None = None,
                wait: float = 0, clock: Callable[[], float] = time.monotonic,
                sleep: Callable[[float], None] = time.sleep, own_lock_holder: str | None = None,
                projects_ttl: bool = True) -> dict[str, Any]:
    """The report: every check in order, each kept whatever the others answered, then the overall status (ready only
    when every one passed). A failed release check leaves the code checks not judged, and the data ones still run.
    ``wait`` seconds (``--wait``) let the queues and the running work be sampled again until they are quiet.
    ``own_lock_holder``: M3's run, checking again under its own lock (``migration_lock_check``). ``projects_ttl``
    (7.610.00): voc-projects' TTL among the checks, M3's precondition (M2's steps pass False: they only copy)."""
    def report(status: str, checks: list[Check], **more: Any) -> dict[str, Any]:
        return {'status': status, 'checked_at': now().isoformat(), 'version': version, **(context or {}),
                'checks': [as_row(check) for check in checks], **more}

    try:
        deployed = readers.deployed_versions()
        release = release_check(version, clean, deployed)
        # (7.596.00) under M3's own freeze an intake that holds its mail leaves its queue out: its mail only waits.
        # Its landing fix: only while M3's freeze row stands (read now) and this run holds the migration lock (read
        # now): the row this run froze under, or the first run's it resumes (migrate_cutover.py ``freeze_held``
        # refuses any other row, and only an M3 run holding the lock writes one). A failed read raises (the dry
        # run's error); no row, a row not M3's, or the lock not this run's, and the queue counts.
        held: dict[str, int | None] = {}
        if (own_lock_holder is not None and intake_holds_its_mail(deployed, prefix)
                and readers.freeze_holder() is not None and readers.lock_holder() == own_lock_holder):
            readers = replace(readers, queue_depths=held_intake(readers.queue_depths, prefix, held))
        outcome = readers.s0_outcome()
        if outcome.get('status') == s0.ERROR:  # S0 caught its own AWS error: the dry run's too, never a refusal
            return report(ERROR, [], error_code=outcome.get('error_code'))
        (depths, work), samples = quiet.settle(sampler(readers, max_pages), lambda sample: quiet.is_quiet(*sample),
                                               wait, WAIT_INTERVAL, clock, sleep)
        if samples > 1 and not quiet.is_quiet(depths, work):  # the wait ran out: report each kind as read now, not
            work = readers.work(max_pages, quiet.WORK)        # a zero from an earlier sample, and the queues after it
            depths = readers.queue_depths()                   # (work that ended meanwhile left its message)
        holder, ours = migrations_default(readers)
        checks = [release, s0_check(outcome, readers.s0_gap), not_yet_check(not_yet if release.passed else None),
                  s12a_check(release.passed), slug_check(holder, release.passed, ours),
                  claims_check(readers.claims, max_pages, holder if ours else None),
                  queues_check(depths, prefix, samples, held), work_check(work, samples),
                  schedules_check(readers.schedules, max_pages, own_schedules(readers, own_lock_holder)),
                  migration_lock_check(readers.lock_holder, own_lock_holder),
                  erasure_reaches_check(release.passed), retention_check(readers.retention_state()),
                  *([projects_ttl_check(readers.projects_ttl())] if projects_ttl else [])]
        counts, why = family_counts(readers.family_rows, max_pages)
        prefixes, objects = prefixes_check(readers.prefixes, max_pages)
        members, member_subs, members_info = members_check(readers, max_pages)
        tokens, tokens_info = tokens_check(readers, max_pages, member_subs, now())
        links, links_info = links_and_forms_check(readers, max_pages, now())
        leftovers = deleted_links_check(readers.deleted_links, max_pages)
        senders, freeze_info = senders_checks(readers, counts, objects)
        checks += [*family_checks(counts, why), prefixes, members, tokens, links, leftovers, *senders,
                   consumers_skip_check(release.passed), *declared_checks(), *not_built_checks()]
    except (ClientError, BotoCoreError, RuntimeError, ValueError) as error:  # S0's own errors, as run_check maps them
        return report(ERROR, [], error_code=s0.error_code(error))
    return report(READY if all(check.passed for check in checks) else REFUSED, checks, families=families_block(counts),
                  prefixes=prefixes_block(objects), members=members_info, tokens=tokens_info,
                  links_and_forms=links_info, freeze=freeze_info)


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


def is_logical(found: object, logical: str) -> bool:
    """Whether a resource's logical id is ``logical``'s as CDK makes it for a construct on its stack: the construct's
    id and CloudFormation's eight-character hash, exactly (``FeedbackTable1A2B3C4D``; never ``FeedbackTableOld…``)."""
    return re.fullmatch(rf'{re.escape(logical)}[0-9A-F]{{8}}', str(found)) is not None


def _resource(resources: Iterable[Mapping[str, Any]], kind: str, logical: str) -> str | None:
    """The physical id of the one resource of ``kind`` whose logical id is ``logical``'s, or None."""
    return next((str(r['PhysicalResourceId']) for r in resources
                 if r.get('ResourceType') == kind and is_logical(r.get('LogicalResourceId', ''), logical)), None)


def lambda_function(resources: Iterable[Mapping[str, Any]], logical: str) -> str | None:
    """The physical name of the stack's one Lambda function whose logical id is ``logical``'s, or None."""
    return _resource(resources, 'AWS::Lambda::Function', logical)


def user_pool(resources: Iterable[Mapping[str, Any]]) -> str | None:
    """The core stack's user pool's id (migration_people.py ``USER_POOL_LOGICAL_ID``), or None."""
    return _resource(resources, 'AWS::Cognito::UserPool', people.USER_POOL_LOGICAL_ID)


#: The core stack's customer-managed key (lib/stacks/core-stack.ts ``new kms.Key(this, 'VocKmsKey', …)``): the copy's
#: data key is generated under it (scripts/workspaces/migrate_copy.py, M2d).
KMS_KEY_LOGICAL_ID: Final = 'VocKmsKey'


def kms_key(resources: Iterable[Mapping[str, Any]]) -> str | None:
    """The core stack's customer-managed key's id, or None."""
    return _resource(resources, 'AWS::KMS::Key', KMS_KEY_LOGICAL_ID)


def table_names(resources: Iterable[Mapping[str, Any]]) -> dict[str, str]:
    """Each table this part reads, by its logical id, exactly; raises SetupError when one is missing."""
    names: dict[str, str] = {}
    for role, logical in TABLE_LOGICAL_IDS.items():
        match = _resource(resources, 'AWS::DynamoDB::Table', logical)
        if match is None:
            raise SetupError(f'no {logical} in the core stack')
        names[role] = str(match)
    return names


def family_table_names(resources: Iterable[Mapping[str, Any]]) -> dict[str, str]:
    """Each table the families are counted in, by its name in migration_families (``voc-feedback``…) to its physical
    one; an optional table the deployment does not have is left out; any other missing raises SetupError."""
    names: dict[str, str] = {}
    for base in families.TABLES:  # every table the classifier knows: one it knows but no id maps is a KeyError
        logical = FAMILY_TABLE_LOGICAL_IDS[base]
        match = _resource(resources, 'AWS::DynamoDB::Table', logical)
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


def workspace_meta(workspaces: Any, ws: str) -> Mapping[str, Any] | None:
    """A workspace's ``META`` status and creator (``is_migrations_default``'s fields), or None (strongly consistent)."""
    return workspaces.get_item(Key={'pk': f'WS#{ws}', 'sk': 'META'}, ConsistentRead=True,
                               ProjectionExpression='#s, created_by',
                               ExpressionAttributeNames={'#s': 'status'}).get('Item')


def project_claims(projects: Any, page: int, max_pages: int, own_default: str | None = None) -> tuple[int, list[str]]:
    """How many ``PROJECT_ID#`` claims voc-projects holds but those naming ``own_default`` (the migration's own
    default, when given), and the first ``FIRST_IDS`` ids; raises RuntimeError past ``max_pages`` (never a partial
    count)."""
    found, first, start = 0, [], None
    others = {} if own_default is None else {
        'FilterExpression': 'begins_with(pk, :claim) AND (attribute_not_exists(#ws) OR #ws <> :own)',
        'ExpressionAttributeNames': {'#ws': 'workspace_id'},
        'ExpressionAttributeValues': {':claim': PROJECT_CLAIM_PREFIX, ':own': own_default}}
    for _ in range(max_pages):
        kwargs: dict[str, Any] = {'ProjectionExpression': 'pk', 'Limit': page,
                                  'FilterExpression': 'begins_with(pk, :claim)',
                                  'ExpressionAttributeValues': {':claim': PROJECT_CLAIM_PREFIX}, **others}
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


def work_counts(reads: Mapping[str, Callable[[], int | None]]) -> dict[str, int | None]:
    """Each kind of work's count, or None when its reading reached its page cap (then the check refuses)."""
    counts: dict[str, int | None] = {}
    for kind, read in reads.items():
        try:
            counts[kind] = read()
        except quiet.CapReached:
            counts[kind] = None
    return counts


def _bucket(resources: Iterable[Mapping[str, Any]], logical: str) -> str | None:
    return _resource(resources, 'AWS::S3::Bucket', logical)


def blocker_bucket(resources: Iterable[Mapping[str, Any]], name: str) -> str | None:
    """A blocker bucket of the stacks by its name (``quiet.BLOCKER_BUCKETS``), or None when it is not deployed (its
    feature off): M2's engineering objects step finds the engineering workspace bucket as ``bucket_names`` does."""
    return _bucket(resources, quiet.BLOCKER_BUCKETS[name])


def bucket_names(resources: Iterable[Mapping[str, Any]]) -> dict[str, str]:
    """The raw data and the import buckets of the stacks, by their logical ids (each required), and the blocker
    buckets that are deployed (their features on), by name."""
    found = {}
    for name, logical in BUCKETS.items():
        match = _bucket(resources, logical)
        if match is None:
            raise SetupError(f'no {logical} in the stacks: check --prefix and the credentials')
        found[name] = match
    return found | {name: match for name, logical in quiet.BLOCKER_BUCKETS.items()
                    if (match := _bucket(resources, logical)) is not None}


def object_counts(s3: Any, buckets: Mapping[str, str], max_pages: int) -> dict[str, quiet.PrefixCount]:
    """The raw data bucket's prefixes and the import bucket's, by name (the import bucket's prefixed ``import:``),
    the inbound mail bucket's objects together, a blocker's, by the bucket's name, and the engineering workspace
    bucket's by key (``quiet.engineering_bucket_counts``)."""
    raw = quiet.bucket_counts(s3, buckets['raw'], quiet.RAW_PREFIXES, quiet.UNPLACED, max_pages)
    if quiet.ENGINEERING_CACHE_PREFIX in raw and quiet.cache_expires(s3, buckets['raw']):
        raw = quiet.cache_left_to_expiry(raw)  # else the cache stays the engineering agents' blocker
    imported = quiet.bucket_counts(s3, buckets['import'], quiet.IMPORT_PREFIXES, quiet.KEPT, max_pages)
    mail = quiet.INBOUND_EMAIL_BUCKET
    blocked = {mail + ':': quiet.blocker_bucket_count(s3, buckets[mail], max_pages)} if mail in buckets else {}
    engineering = (quiet.engineering_bucket_counts(s3, buckets[quiet.ENGINEERING_BUCKET], max_pages)
                   if quiet.ENGINEERING_BUCKET in buckets else {})
    return {**raw, **{f'import:{name}': entry for name, entry in imported.items()}, **blocked, **engineering}


def readers_for(aws: Any, resources: list[dict[str, Any]], tables: Mapping[str, str], prefix: str,
                family_tables: Mapping[str, str], now: Callable[[], datetime] = lambda: datetime.now(UTC)) -> Readers:
    """The boto3 readers. S0's check runs with ``apply=False``: the dry run writes nothing (a test pins it)."""
    cloudformation, dynamodb = aws.client('cloudformation'), aws.resource('dynamodb')
    projects = dynamodb.Table(tables['projects'])
    aggregates = dynamodb.Table(family_tables['voc-aggregates'])
    conversations = dynamodb.Table(family_tables['voc-conversations'])
    memory = dynamodb.Table(family_tables['voc-memory'])
    buckets = bucket_names(resources)
    pool = user_pool(resources)

    def work(pages: int, kinds: Iterable[str]) -> dict[str, int | None]:
        reads: dict[str, Callable[[], int | None]] = {
            'jobs': lambda: quiet.jobs_running(dynamodb.Table(family_tables['voc-jobs']), pages),
            'agent_runs': lambda: quiet.agent_runs_active(dynamodb.Table(family_tables['voc-agents']), pages),
            'plans': lambda: quiet.plans_live(dynamodb.Table(family_tables['voc-agents']), pages),
            'engineering_runs': lambda: quiet.engineering_runs_live(
                dynamodb.Table(family_tables['voc-engineering']) if 'voc-engineering' in family_tables else None,
                pages),
            'memory_imports': lambda: quiet.memory_imports_live(memory, pages),
            'voice_sessions': lambda: quiet.voice_sessions_live(aggregates, now()),
            'product_extracts': lambda: quiet.extract_locks_held(dynamodb, projects, pages, now()),
            'product_docs': lambda: quiet.product_docs_extracting(projects, pages),
            'erasures': lambda: quiet.erasures_live(aggregates, pages, now()),
            'reprocess': lambda: quiet.reprocess_held(aggregates),
            'runs': lambda: quiet.runs_running(aggregates, pages),
            'scheduled_runs': lambda: quiet.scheduled_runs_running(aggregates, pages, now()),
            'job_runs': lambda: quiet.job_runs_live(aggregates, pages, now()),
            'executions': lambda: quiet.executions_running(aws.client('stepfunctions'), resources, pages, prefix),
            'import_files': lambda: quiet.import_files_waiting(aws.client('s3'), buckets['import'], aggregates, pages,
                                                               now())}
        return work_counts({kind: reads[kind] for kind in kinds})

    return Readers(
        s0_outcome=lambda: s0.run_check(
            projects, apply=False, identity=lambda: str(aws.client('sts').get_caller_identity()['Arn']),
            deployed=lambda: s0.backfill.link_writers(cloudformation, aws.client('lambda'),
                                                      stack_name(prefix, API_STACK))),
        s0_gap=lambda: s0.gap_check(projects),
        deployed_versions=lambda: deployed_versions(aws.client('lambda'), resources),
        slug_holder=lambda slug: slug_holder(dynamodb.Table(tables['workspaces']), slug),
        workspace_meta=lambda ws: workspace_meta(dynamodb.Table(tables['workspaces']), ws),
        claims=lambda page, pages, own: project_claims(projects, page, pages, own),
        retention_state=lambda: retention_state(dynamodb.Table(tables['aggregates'])),
        projects_ttl=lambda: read_projects_ttl(dynamodb.meta.client, tables['projects']),
        queue_depths=lambda: queue_depths(aws.client('sqs'), resources),
        family_rows=lambda pages: table_keys(dynamodb, family_tables, CLAIM_PAGE, pages),
        work=work,
        schedules=lambda pages: quiet.stack_schedules(aws.client('events'), aws.client('scheduler'), resources, pages,
                                                      frozenset({hold_alarm.GROUP_LOGICAL_PREFIX})),
        prefixes=lambda pages: object_counts(aws.client('s3'), buckets, pages),
        pool=lambda pages: None if pool is None else people.pool_people(aws.client('cognito-idp'), pool, pages),
        owns_rows=lambda sub: people.owns_rows(conversations, aggregates, memory, sub),
        project_people=lambda pages: people.project_people(dynamodb, projects, pages),
        tokens=lambda pages: people.token_rows(projects, pages),
        links=lambda pages: people.link_rows(dynamodb, projects, pages),
        deleted_links=lambda pages: people.deleted_project_links(dynamodb, projects, pages),
        forms=lambda pages: people.form_rows(aggregates, pages),
        webhook_plugins=lambda: people.webhook_plugins(PLUGINS_DIR),
        deliveries=lambda plugin: people.deliveries(aws.client('cloudwatch'), plugin, now()),
        lock_holder=lambda: migration_lock.holder(aggregates, now()),
        freeze_holder=lambda: freeze_row_holder(dynamodb.Table(tables['workspaces'])))


def wait_seconds(text: str) -> int:
    """``--wait``: whole seconds from 0 to ``MAX_WAIT``."""
    try:
        seconds = int(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f'whole seconds, 0 to {MAX_WAIT}') from None
    if not 0 <= seconds <= MAX_WAIT:
        raise argparse.ArgumentTypeError(f'whole seconds, 0 to {MAX_WAIT}')
    return seconds


def add_dry_run_arguments(parser: argparse.ArgumentParser, report_name: str) -> argparse.ArgumentParser:
    """The dry run's flags (M1's command line, and each M2 step's, which runs it first); ``report_name``: the default
    report's name before its time."""
    parser.add_argument('--prefix', default='', help="the deployment's stack prefix (as the deploy's deploymentPrefix)")
    parser.add_argument('--report', default=None,
                        help=f'the JSON report (default: ~/voc-migrate-reports/{report_name}-<time>.json)')
    parser.add_argument('--max-pages', type=int, default=MAX_PAGES, help='a Scan page cap (past it: that check refuses)')
    parser.add_argument('--region', default=None)
    parser.add_argument('--wait', type=wait_seconds, default=0, metavar=f'0..{MAX_WAIT}',
                        help='seconds to sample the queues and the running work again until quiet (every '
                             f'{WAIT_INTERVAL} s; default 0: one sample)')
    return parser


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="The migration's dry run (it changes nothing).")
    return add_dry_run_arguments(parser, 'migrate-default-m1').parse_args(argv)


def utc_now() -> datetime:
    return datetime.now(UTC)


def report_path(report: Mapping[str, Any], path: str | None, reports_dir: Path = REPORTS_DIR) -> Path:
    """``--report``, or ``~/voc-migrate-reports/migrate-default-m1-<time>.json``: never inside the checkout by default,
    where an untracked report would fail the next run's clean-checkout check."""
    if path:
        return Path(path)
    return reports_dir / f"migrate-default-m1-{str(report['checked_at']).replace(':', '')}.json"


def write_report(report: Mapping[str, Any], target: Path, reports_dir: Path = REPORTS_DIR) -> Path:
    """The report, a new file readable by its operator alone (0600), in a folder only they can open when it is the
    reports' own (0700). Opened with ``O_EXCL | O_NOFOLLOW``: a file or a link already there is refused, never written
    through or over (raises, as any OSError, and main exits 2)."""
    folder = target.parent
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    if folder.resolve() == reports_dir.resolve():
        folder.chmod(0o700)
    handle = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(handle, 'w', encoding='utf-8') as out:
        out.write(json.dumps(report, indent=2) + '\n')
    return target


@dataclass(frozen=True)
class Deployment:
    """The deployment's stacks as read: every resource, the core stack's tables by role and the family tables."""

    resources: list[dict[str, Any]]
    tables: dict[str, str]
    family_tables: dict[str, str]


def deployment_stacks(prefix: str) -> list[str]:
    return [stack_name(prefix, name) for name in STACKS]


def run_context(options: argparse.Namespace) -> dict[str, Any]:
    """A run's context for its report and its dry run: the options' region and the deployment's stacks."""
    return {'region': options.region, 'stacks': deployment_stacks(options.prefix)}


def control_tables(dynamodb: Any, deployment: Any) -> tuple[Any, Any]:
    """The deployment's voc-workspaces and voc-aggregates tables on the boto3 resource ``dynamodb``: the control
    plane's and the migration's lock and records."""
    return (dynamodb.Table(deployment.tables['workspaces']),
            dynamodb.Table(deployment.family_tables['voc-aggregates']))


def read_deployment(aws: Any, prefix: str) -> Deployment:
    """The stacks' resources (the core stack's first) and its tables; SetupError when a stack or a table is missing."""
    cloudformation, core_name = aws.client('cloudformation'), stack_name(prefix, CORE_STACK)
    core = stack_resources(cloudformation, [core_name])
    rest = stack_resources(cloudformation, [name for name in deployment_stacks(prefix) if name != core_name])
    return Deployment(core + rest, table_names(core), family_table_names(core))


def wired_dry_run(options: argparse.Namespace, context: dict[str, Any],
                  own_lock_holder: str | None = None, projects_ttl: bool = True) -> dict[str, Any]:
    """The dry run on the boto3 readers, from this checkout (its commit and region put in ``context``): ``main``'s,
    M2's steps' (scripts/workspaces/migrate_copy.py, ``projects_ttl=False``: voc-projects' TTL is M3's precondition) and
    M3's (scripts/workspaces/migrate_cutover.py, which passes its own lock holder when it checks again under its
    freeze)."""
    import boto3  # deferred: the module imports, and its tests run, with no AWS configuration

    sha, clean = checkout_commit()
    context['commit'] = sha
    not_yet = not_yet_entries(handler_not_yet())
    aws = boto3.session.Session(region_name=options.region)
    context['region'] = aws.region_name
    deployment = read_deployment(aws, options.prefix)
    readers = readers_for(aws, deployment.resources, deployment.tables, options.prefix, deployment.family_tables)
    return run_dry_run(readers, version=checkout_version(), clean=clean, not_yet=not_yet, now=utc_now,
                       max_pages=options.max_pages, prefix=options.prefix, context=context, wait=options.wait,
                       own_lock_holder=own_lock_holder, projects_ttl=projects_ttl)


def main(argv: list[str] | None = None) -> int:
    """Wire the readers, run the dry run, write the report on every outcome, print its summary."""
    options = parse_args(argv)
    context: dict[str, Any] = {'region': options.region, 'stacks': deployment_stacks(options.prefix)}
    try:
        report = wired_dry_run(options, context)
    except SetupError as error:  # its message is the dry run's own, safe to report
        report = error_report(context, str(error))
    except (ClientError, BotoCoreError) as error:
        report = error_report(context, s0.error_code(error))
    except Exception as error:  # noqa: BLE001  anything else: its type only (a message may carry a path), exit 2
        report = error_report(context, type(error).__name__)
    print(summary(report))
    try:
        written = write_report(report, report_path(report, options.report))
        print('report: ' + shown_path(written))
    except OSError as error:
        print(f'the report could not be written: {type(error).__name__}', file=sys.stderr)
        return 2
    return exit_code(report)


def shown_path(written: Path, home: Path | None = None) -> str:
    """Where the report went, as stdout may say it: under the home folder as ``~/…``, else its file name alone."""
    written, home = written.resolve(), (Path.home() if home is None else home).resolve()
    return f'~/{written.relative_to(home)}' if written.is_relative_to(home) else written.name


def error_report(context: Mapping[str, Any], code: str) -> dict[str, Any]:
    return {'status': ERROR, 'checked_at': utc_now().isoformat(), **context, 'checks': [], 'error_code': code}


if __name__ == '__main__':
    sys.exit(main())
