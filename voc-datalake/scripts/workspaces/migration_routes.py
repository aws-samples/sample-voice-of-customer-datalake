"""3h-M3-4, the routes (docs/multi-workspace.md, "The cut-over mark", step 5): after M3's mark names default as where
the deployment moved, the rows that route a request to its workspace are pointed at default, in pages, each write
conditional on the row still being the deployment's. M3's runner (migrate_cutover.py) will call each ``route_*``
under its lock and freeze, after the mark, once it lands; this module holds the routes and their record.

- **The record:** every row that now serves default (routed by this run, or already default's) is recorded with its
  keyed digest (``serving_digest``: the migration key's HMAC of the canonical form of its routing fields only, the
  ones that send a request to default and decide what it may do, never one a read rewrites, such as a token's
  ``last_used_at``, since reads go on during the hold), one record a page in default's control partition
  (``WS#{d}`` / ``MIGRATION#serving#{route}#{page}``), and a closing record (``…#end``: the pages and ``done``), put
  not done when a walk starts and done when it ends. M4's rollback (scripts/workspaces/migration_unroute.py
  ``recorded_digests``) checks each row naming default against every page's digests, whatever the closing record
  says (a page's record is put even when the page stops, so a route stopped partway is undone as far as it went),
  and the cleanup never deletes one while it serves. Digests only: no secret, no
  address, no key of a row is kept in it. A page holds a fixed number of rows (``page_rows``) of a partition no write
  changes under the freeze, so a rerun pages it alike.
- **A route stops by name** (``RouteStopped``, its report ``stopped`` with its ``reason``): the run's guard (the lock
  lost, the freeze gone) before each page, a row changed between the read and its conditional write, more pages
  than ``max_pages``. What a stopped page routed before it is recorded, the closing record left not done; run again,
  the route counts what it routed ``already``.

Routes:

- ``tokens``: each API token and MCP grant minted in the deployment (voc-projects ``MCPGTOKEN`` / ``TOKEN#{id}``, no
  ``workspace``: shared/mcp_global_tokens.py ``token_workspace``) gets default's id, so it acts in default from the
  next request (``token_scope``); one whose ``workspace`` is stored null (read as the deployment's) too. One minted in
  another workspace, or holding a value that names none (it fails closed, never a deployment-wide token), is left as
  it is and counted ``elsewhere``. Only the ``TOKEN#`` rows are read (the ``CREATOR#`` pointers beside them hold no
  workspace), and of them only their routing fields (``TOKEN_ROUTING_FIELDS``: never a secret's hash). A token whose
  creator is not default's member stops acting once routed, refused by default's membership check (M1 counts these:
  ``owner_not_member``); a deployment admin's stops being one that runs agents (``can_run_agents``: a workspace's
  token runs none until the runs move, 3g3-r), as default's agents are copied off.
- ``participant-tokens``: each participant token's row (voc-participants ``TOKEN#{sha}`` / ``RESPONSE`` or
  ``UNSUB``, deployment-wide by design: the emailed link carries the token alone) naming no workspace gets default's
  id in ``workspace_id`` (shared/participants_asks.py ``token_workspace``), after its index row in default
  (``WS#{d}#PARTICIPANTS`` / ``TOKEN#{sha}``, shared/participants_keys.py ``token_index_key``), as a workspace's own
  token is listed before it is written (7.480.00): from the next request a one-click unsubscribe by it reaches
  default's copy of its person, and default's hard delete and erasure release it. Without it, every opt-out after the
  move would land on the deployment's row for good (voc-lead's 18:06 of 12-15: the design's stamp,
  migration_families.py ``participant_tokens``). A form answer by a stamped ``RESPONSE`` token is no longer
  attributed to its recipient (shared/feedback_form_participants.py refuses a token naming a workspace, and a
  workspace form attributes none yet): the answer is kept, its person unnamed. Only a row with no ``workspace_id`` is
  the deployment's: one naming another workspace (a workspace's own token, 7.480.00), or holding any other value, a
  stored null included (``token_workspace`` refuses it: a token that fails closed, which a stamp would bring back),
  is left (``elsewhere``), and the stamp's condition is ``attribute_not_exists`` alone (M1 classifies such a row
  as the deployment's ``participant_tokens``, by its key: no code writes one, and the route's ``elsewhere`` count
  names any); a row whose partition is no token's hash, or whose sort key is neither ``RESPONSE`` nor ``UNSUB``,
  stops the route (``participant_token_malformed``: default's index could not name it, or no token is so shaped). The tokens have
  no partition of their own to query, so the route reads them by a strongly consistent Scan of the table, filtered to
  ``TOKEN#`` partitions, its routing fields only (``PARTICIPANT_TOKEN_ROUTING_FIELDS``: never a person's address,
  which no token row holds). A Scan's ``Limit`` counts the rows it reads before the filter, across the whole table,
  and the table changes under the freeze (the route's own index rows, an opt-out in default, the send counts'
  expiry), so a rerun's pages need not fall alike: this route's page records are cumulative (a page's digests added
  to the ones already recorded there, ``Route.cumulative``), so a row an earlier walk recorded stays recorded. Its
  ``max_pages`` must cover the whole table (its items, plus a token's index row each, over ``PAGE_ROWS``, with a
  margin): the runner's to size, piece 5d-3.
- ``plans`` (8.00.00): each assistant plan's ``META`` (voc-agents ``PLAN#{id}`` / ``META``, the deployment's, outside
  every workspace's keys: shared/plans_store.py; a plan approved in a workspace since 8.00.00 is keyed in its layer and
  is never read here) naming no workspace gets default's id in ``workspace_id``, after its row in default's agents
  registry (``WS#{d}#AGENT_REGISTRY`` / ``PLAN#{id}``, ``registry_row``, as a workspace's plan is listed with its
  create): since 8.00.00 a plan is listed and read only in the scope it was approved in, so without it every plan
  approved before the move would leave its approvers' view in default, and default's export and hard delete would not
  find it. Its steps and events name no scope and stay as they are. No plan is live by then (M1's quiescence,
  migration_quiet.py ``plans_live``). One naming another workspace, or holding any other value, is left
  (``elsewhere``); a ``PLAN#`` partition naming no id stops the route (``plan_malformed``). The plans have no partition
  of their own to query, so the route reads them by a strongly consistent Scan filtered to ``PLAN#`` partitions, their
  routing fields only (``PLAN_ROUTING_FIELDS``: never a plan's steps or text), its page records cumulative as the
  participant tokens' are, its pages capped as theirs (the whole table).
- ``voice-sessions``: each voice session row (voc-projects ``VOICE#{s}`` / ``SESSION``, the relay's partition, kept in
  place) that a session pointer of default's names (``WS#{d}#PROJECT#{id}`` / ``VOICE#{s}``, moved by M2's projects
  step, for each project in default's registry ``WS#{d}#PROJECT_IDS``) gets default's id in ``workspace_id``, only
  while it names none and its ``project_id`` is the pointer's (docs/multi-workspace.md, "The voice sessions"): then
  default's hard delete releases it (shared/voice_sessions.py ``release_workspace_session``). One naming another
  workspace is left (``elsewhere``); a pointer whose row is gone (saved as a document when it ended) is counted
  ``missing``; a row naming another project than its pointer stops the route (``session_project_differs``), for the
  operator to look at. A session no pointer of default's names is never read. Only its routing fields are read,
  never its transcript.
- ``deleted-projects``: each row of default's registry (``WS#{d}#PROJECT_IDS`` / ``{id}``, copied by M2's projects
  step without its ``deleted_at``, P1) whose deployment project is deleted (its ``META`` a tombstone,
  shared/project_writes.py ``is_project_tombstone``, or gone) gets ``deleted_at``: the ``META``'s delete start, or the
  run's time when it has none, only while the row has none, as a workspace's delete marks it (api/projects.py
  ``_mark_registry_row_deleted``). Without it the export and the adoption roll-up would read a deleted project as
  live once default is active (shared/project_walk.py ``registry_page``). A live project is counted ``live``; a row
  marked already keeps its mark; the persona library's reserved id is not read; a row whose id is not shaped like a
  project's stops the route (``registry_row_malformed``), as does a row marked deleted in default whose project the
  deployment holds live (``live_project_marked``: never left hidden from the export) and one marked between its read
  and its write (``registry_changed``). The run's time is read once. These rows are default's own: each marked one
  is recorded, as a serving row is, for the hold's rollback to set its change apart from the copy's digests.
- ``forms``: each of default's forms (voc-aggregates ``WS#{d}#FEEDBACK_FORM`` / ``FORM#{id}``, copied by M2's forms
  step, its id kept) whose id the public routes route (``ff_`` and 32 hex, M1's ``ROUTABLE_FORM_ID``: M1 refuses
  while any enabled form has another) gets its lookup row in voc-workspaces (``FORM#{id}`` / ``META``, naming
  default, ``created_at`` the run's time: shared/workspace_routing.py ``claim_lookup``'s row), a conditional put, so
  a public submission to it reaches default (``route_public_id``). Any other id (a disabled deployment form's
  ``fd_``, an older one) is counted ``unroutable`` and stays the deployment's; a deployment pin form's id (``pf_``)
  waits on 7.356.00's Open item, gets none here and is counted apart (``pin_forms``). A lookup already naming
  default is ``already``; one naming another
  workspace stops the route (``form_routed_elsewhere``), as does one put between the read and the write
  (``lookup_changed``). Each lookup is recorded by its keys and workspace.
- ``plugins``: each plugin a plugins step enabled for default (its ``PLUGIN#{plugin}`` / ``WS#{d}`` row in
  voc-workspaces, which the ingestors' fan-out and a webhook's delivery read; the runner names the plugins: every
  ready plugins run record's ``enabled`` for default, M2's and each M3 delta pass's) is read and recorded as serving
  default. The route writes no plugin row: M2
  writes a plugin's settings before its row, and a row alone would run a plugin with none. A plugin with no row
  stops the route (``plugin_not_enabled``), as do an id not shaped like a plugin's (``plugin_id_malformed``) and a
  deployment-only plugin (``plugin_deployment_only``: never a workspace's; one a later release made
  deployment-only, named by an older plugins record, stops so too: a safe refusal). The runner names every plugins step's own
  list for default (M2's and each M3 delta pass's run records' ``enabled``: migration_wiring.py ``enabled_plugins``),
  not today's ceiling; each row is recorded by its keys, ``enabled_by`` and ``enabled_at``.
- ``review-links``: each link in default's registry (voc-projects ``WS#{d}#DOCSHARE_IDS`` / ``{id}``, M2's docshares
  step's) whose deployment row (``DOCSHARE#{id}`` / ``META``) still names no workspace is saved whole to default's
  control partition (voc-workspaces ``WS#{d}`` / ``MIGRATION#docshare#{id}``, ``link`` the row as it was) and then
  overwritten with default's routing row (``workspace_id``, ``routed_at``, the link's ``ttl``: shared/ws_repo.py
  ``route_share_id``'s row), conditionally, so a reviewer's request reads default's copy (``find_share_route``). A
  link whose copy default lacks, or holds unlike it, stops the route (``link_not_copied``, ``link_copy_differs``;
  a link past its ``ttl`` whose copy voc-projects' TTL swept first, ``ttl_passed``, is instead counted ``missing``,
  an expiry), as do one routed to another workspace
  (``link_routed_elsewhere``), a ``ttl`` that is no epoch second, a saved row not equal to the link
  (``saved_link_differs``) and one routed between the read and the write (``link_changed``); a link whose deployment
  row has expired is counted ``missing``. The saved rows hold a link's secret and its reviewers' addresses: they are
  never printed or logged, and M3-5 deletes them before it releases the lock, or the rollback after it writes the
  links back (``drop_saved_links``, voc-lead's 2026-12-08 03:09 (b)). Each routing row is recorded by its routing
  fields.
"""
from __future__ import annotations

import re
import sys
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any, Final

sys.path.insert(0, str(Path(__file__).resolve().parent))  # migration_copy.py, beside this module

import migration_copy as copier
from botocore.exceptions import ClientError
from migration_people import FORM_SK_PREFIX, ROUTABLE_FORM_ID  # M1's: a form's sort key, the id the routes route

from shared.aws import is_conditional_check_failure
from shared.company_personas import COMPANY_PERSONAS_CONTAINER
from shared.mcp_global_tokens import GLOBAL_TOKEN_PK, WORKSPACE_ATTRIBUTE, token_sk
from shared.onboarding import FEEDBACK_FORM_PK
from shared.participants_asks import RESPONSE_SK, UNSUBSCRIBE_SK
from shared.participants_keys import token_index_key
from shared.plans_store import PLAN_PK_PREFIX
from shared.plans_store import registry_row as plan_registry_row
from shared.plugin_identity import is_valid_plugin_identifier
from shared.project_keys import project_pk, project_registry_pk, review_link_registry_pk
from shared.project_walk import is_project_id
from shared.project_writes import PROJECT_DELETION_ATTRIBUTE, is_project_tombstone, project_meta_key
from shared.review_share_audience import ROUTE_WORKSPACE_FIELD, is_stored_share_id, share_key, workspace_link_key
from shared.voice_sessions import SESSION_PREFIX, session_key
from shared.workspace_ids import WORKSPACE_FIELD
from shared.workspace_plugin_settings import DEPLOYMENT_ONLY_PLUGINS, plugin_key
from shared.workspace_routing import lookup_key
from shared.ws_repo import WorkspaceScope

ROUTE_TOKENS: Final = 'tokens'
ROUTE_PARTICIPANT_TOKENS: Final = 'participant-tokens'
ROUTE_VOICE_SESSIONS: Final = 'voice-sessions'
ROUTE_PLANS: Final = 'plans'
ROUTE_DELETED_PROJECTS: Final = 'deleted-projects'
ROUTE_FORMS: Final = 'forms'
ROUTE_PLUGINS: Final = 'plugins'
ROUTE_REVIEW_LINKS: Final = 'review-links'
#: M3-5's deletion of the review links' saved rows (not a route: it serves nothing and records nothing).
DROP_SAVED_LINKS: Final = 'drop-saved-links'
#: voc-projects, the tokens', the sessions' and default's projects' table (M1's family table name, the stack's).
PROJECTS_TABLE: Final = 'voc-projects'
TOKENS_TABLE: Final = PROJECTS_TABLE
#: voc-aggregates, the forms' table.
AGGREGATES_TABLE: Final = 'voc-aggregates'
#: voc-participants, the participant tokens' table, and a token's own partition's head (``TOKEN#{sha}``).
PARTICIPANTS_TABLE: Final = 'voc-participants'
PARTICIPANT_TOKENS_HEAD: Final = 'TOKEN#'
#: A participant token's sort keys (shared/participants_asks.py: a form answer's, an unsubscribe's).
PARTICIPANT_TOKEN_KINDS: Final = frozenset({RESPONSE_SK, UNSUBSCRIBE_SK})
#: A participant token's fields that route it and decide what it may do (shared/participants_asks.py: the workspace
#: it names, the person it unsubscribes, the ask and project a form answer by it is attributed to): what the route
#: reads and its record digests.
PARTICIPANT_TOKEN_ROUTING_FIELDS: Final = ('pk', 'sk', WORKSPACE_FIELD, 'person_id', 'ask_id', 'project_id')
TOKEN_SK_PREFIX: Final = token_sk('')
#: A token's or grant's fields that route it and decide what it may do (shared/mcp_global_tokens.py,
#: mcp_oauth_grants.py ``grant_item``): what the route reads and its record digests. A request's own writes
#: (``last_used_at``, the rate counters, a grant's ``origin_jtis`` and ``chain_open_until``) are not among them.
TOKEN_ROUTING_FIELDS: Final = ('pk', 'sk', WORKSPACE_ATTRIBUTE, 'created_by', 'created_by_username', 'kind', 'scope',
                               'minted_by_admin', 'project_id', 'expires_at', 'revoked_at', 'client_id')
#: The stamps, one closed list: what a live token's or grant's use writes (api/mcp_global_handler.py's rate and
#: engineering windows; shared/mcp_oauth_store.py's chain record, which a grant's revoke clears too). None is a routing
#: field, so step 7's last check (migration_last_check_tokens.py) neither reads nor compares them.
TOKEN_STAMP_FIELDS: Final = ('last_used_at', 'rate_count', 'rate_window', 'eng_count', 'eng_window', 'origin_jtis',
                             'chain_open_until', 'consent_challenge_sha256')
#: A voice session row's fields that route it (shared/voice_sessions.py: its workspace and project, which default's
#: hard delete keys its release on): what the route reads and its record digests, never the talk's transcript.
SESSION_ROUTING_FIELDS: Final = ('pk', 'sk', WORKSPACE_FIELD, 'project_id')
#: A registry row's mark of a deleted project (api/projects.py ``_mark_registry_row_deleted``), and the fields that
#: make the row read live or deleted (shared/project_walk.py ``registry_page``): what the route reads and records.
DELETED_AT: Final = 'deleted_at'
REGISTRY_ROUTING_FIELDS: Final = ('pk', 'sk', DELETED_AT)
#: What decides a deployment project deleted (shared/project_writes.py ``is_project_tombstone``): its status and its
#: delete's start, never its content.
META_ROUTING_FIELDS: Final = ('pk', 'sk', 'status', PROJECT_DELETION_ATTRIBUTE)
#: A form's lookup row's fields (shared/workspace_routing.py ``claim_lookup``): its keys and the workspace it routes
#: to, what the route reads and records (never ``created_at``, which a rerun would not write again).
LOOKUP_ROUTING_FIELDS: Final = ('pk', 'sk', WORKSPACE_FIELD)
#: A prototype pin form's id (api/feedback_form_handler.py ``_ROUTABLE_FORM_ID``'s ``pf_`` half): a copied one waits
#: on 7.356.00's Open item and is counted apart (``pin_forms``).
PIN_FORM_ID: Final = re.compile(r'pf_[0-9a-f]{16}')
#: A plugin's row for default (shared/workspace_plugin_settings.py ``plugin_key``): its keys, which route the
#: ingestors' fan-out and a webhook's delivery to default, and who enabled it; what the route reads and records.
PLUGIN_ROUTING_FIELDS: Final = ('pk', 'sk', 'enabled_by', 'enabled_at')
#: A review link's routing row's fields (shared/ws_repo.py ``route_share_id``'s row): what the route records.
LINK_ROUTING_FIELDS: Final = ('pk', 'sk', ROUTE_WORKSPACE_FIELD, 'routed_at', 'ttl')
#: Where the deployment's link row a routing row overwrites is kept, in default's control partition (the design's
#: ``MIGRATION#docshare#{id}``): for the hold's rollback to write it back.
SAVED_LINK_SK_PREFIX: Final = 'MIGRATION#docshare#'
#: The saved row's copy of the link (what ``drop_saved_links`` deletes only a row holding).
SAVED_LINK_ATTRIBUTE: Final = 'link'
#: The serving record's sort key head in default's control partition, its closing record's tail, a digest's bytes.
SERVING_SK_PREFIX: Final = 'MIGRATION#serving#'
END_SK: Final = 'end'
DIGEST_BYTES: Final = 32
#: Rows a page (a fixed count, so a rerun pages the frozen partition alike), and at most this many pages unless the
#: runner says more: 10,000 rows. Revoked and expired tokens are kept for good, so M3's runner passes ``max_pages``
#: from M1's count of the partition (its rows / ``PAGE_ROWS``, plus one) rather than meet the cap under the freeze;
#: the one more also covers DynamoDB's empty last page (a ``LastEvaluatedKey`` at the limit, on the last row too).
PAGE_ROWS: Final = 100
MAX_PAGES: Final = 100
#: The reasons a route stops (besides the guard's own).
CHANGED_SINCE_READ: Final = 'token_changed'
PARTICIPANT_ROW_CHANGED: Final = 'participant_token_changed'
PARTICIPANT_ROW_MALFORMED: Final = 'participant_token_malformed'
#: (8.00.00) voc-agents, the plans' table; a plan's row that routes it and its fields (its ``created_at`` dates its
#: registry row, as the create's own stamp does).
AGENTS_TABLE: Final = 'voc-agents'
PLAN_META_SK: Final = 'META'
PLAN_ROUTING_FIELDS: Final = ('pk', 'sk', WORKSPACE_FIELD, 'approver_sub', 'created_at')
PLAN_ROW_CHANGED: Final = 'plan_changed'
PLAN_ROW_MALFORMED: Final = 'plan_malformed'
SESSION_CHANGED: Final = 'session_changed'
SESSION_PROJECT_DIFFERS: Final = 'session_project_differs'
REGISTRY_CHANGED: Final = 'registry_changed'
REGISTRY_ROW_MALFORMED: Final = 'registry_row_malformed'
LIVE_PROJECT_MARKED: Final = 'live_project_marked'
FORM_ROUTED_ELSEWHERE: Final = 'form_routed_elsewhere'
LOOKUP_CHANGED: Final = 'lookup_changed'
PLUGIN_ID_MALFORMED: Final = 'plugin_id_malformed'
PLUGIN_NOT_ENABLED: Final = 'plugin_not_enabled'
PLUGIN_DEPLOYMENT_ONLY: Final = 'plugin_deployment_only'
LINK_ROUTED_ELSEWHERE: Final = 'link_routed_elsewhere'
LINK_NOT_COPIED: Final = 'link_not_copied'
LINK_TTL_MALFORMED: Final = 'link_ttl_malformed'
SAVED_LINK_DIFFERS: Final = 'saved_link_differs'
LINK_CHANGED: Final = 'link_changed'
LINK_COPY_DIFFERS: Final = 'link_copy_differs'
#: A link and default's copy differ in their key and the migration's own marks only (migration_copy.py).
COPY_KEY_FIELDS: Final = frozenset({'pk', *copier.MIGRATION_ATTRIBUTES})
PAGE_CAP_REACHED: Final = 'page_cap_reached'
#: A project's session pointers past the cap (the registry's own pages stop by ``PAGE_CAP_REACHED``).
POINTER_PAGE_CAP_REACHED: Final = 'pointer_page_cap_reached'

Row = dict[str, Any]
Cursor = Mapping[str, Any] | None


class RouteStopped(Exception):
    """A route stopped by name (``reason``, a fixed code): the run's guard, a changed row, the page cap."""

    def __init__(self, reason: str) -> None:
        super().__init__(f'the route stopped: {reason}')
        self.reason = reason


@dataclass(frozen=True)
class Store:
    """What the routes read and write (``dynamodb_store`` over boto3; a test's fakes otherwise)."""

    #: One strongly consistent page of a family table's partition, of the rows whose sort key starts with a prefix,
    #: projected to the fields named: its rows and the next page's start (None: the end).
    query_page: Callable[[str, str, str, tuple[str, ...], Cursor], tuple[list[Row], Cursor]]
    #: One strongly consistent Scan page of a family table, of the rows whose partition starts with a prefix,
    #: projected to the fields named: its rows and the next page's start (None: the end).
    scan_page: Callable[[str, str, tuple[str, ...], Cursor], tuple[list[Row], Cursor]]
    #: A row put into a family table as it is (an index row the route lists before it stamps: a put of the same key
    #: and nothing else, so a rerun writes it alike).
    put_row: Callable[[str, Mapping[str, Any]], None]
    #: In a family table, ``attribute`` set to ``value`` on the row at ``key`` only while the row exists, has none
    #: (absent, or stored null) and holds each keyword's value (``project_id=…``): False when the condition failed.
    set_if_absent: Callable[..., bool]
    #: ``set_if_absent`` without its null: only while the row exists and has no such attribute at all (a participant
    #: token, whose stored null fails closed).
    set_if_missing: Callable[[str, dict[str, str], str, str], bool]
    #: A family table's row at ``key``, strongly consistent, projected to the fields named, or None.
    read_row: Callable[[str, dict[str, str], tuple[str, ...]], Row | None]
    #: A serving record put into voc-workspaces (the run's lock holder is its one writer: a plain put).
    put_record: Callable[[Mapping[str, Any]], None]
    #: A routing row put into voc-workspaces only if its key is new (a form's lookup): False when one is there.
    put_control: Callable[[Mapping[str, Any]], bool]
    #: A voc-workspaces row at ``key``, strongly consistent, projected to the fields named, or None.
    read_control: Callable[[dict[str, str], tuple[str, ...]], Row | None]
    #: In a family table, ``item`` put over the row at its key only while that row exists and has no ``absent``
    #: attribute (a deployment link overwritten by its routing row): False when the condition failed.
    put_over: Callable[[str, Mapping[str, Any], str], bool]
    #: A family table's whole row at ``key``, strongly consistent, or None: only for a row the route saves as it is
    #: (a review link's, its secret and audience included, never printed or logged).
    read_full: Callable[[str, dict[str, str]], Row | None]
    #: One strongly consistent page of a voc-workspaces partition's rows whose sort key starts with a prefix,
    #: projected to the fields named (``query_page``'s, in the control table).
    query_control: Callable[[str, str, tuple[str, ...], Cursor], tuple[list[Row], Cursor]]
    #: A voc-workspaces row deleted only while it holds the attribute named (a saved link row its ``link``): False
    #: when it is gone, or not such a row.
    delete_control: Callable[[dict[str, str], str], bool]


def _no_guard() -> None:
    return None


def serving_digest(key: bytes, row: Mapping[str, Any], fields: tuple[str, ...] = TOKEN_ROUTING_FIELDS) -> str:
    """A serving row's keyed digest: of its routing ``fields`` only (the module docstring)."""
    return copier.keyed_digest(key, copier.canonical({name: row[name] for name in fields if name in row}))


#: A token's or grant's revoke (api/mcp_tokens_handler.py, shared/mcp_oauth_store.py ``revoke_grant``): the one routing
#: field the freeze lets change on a serving token, once, and never back.
REVOKED_AT: Final = 'revoked_at'
#: Step 7's last check's carry records of a revoke, under a route's record (``…#{route}#revoked#{ref}``): never one
#: of step 5's pages (those are ``#{page:06d}`` and ``#end``), and M4's rollback reads none of them.
CARRY_INFIX: Final = 'revoked#'


def digest_before_revoke(key: bytes, row: Mapping[str, Any]) -> str | None:
    """A revoked token row's serving digest as it was before its revoke (``revoked_at`` left out), or None for a row
    not revoked (none, null or empty: as shared/mcp_global_tokens.py reads it). Step 7's last check and M4's rollback
    both judge a revoke during the hold by it: this digest among step 5's record."""
    if not row.get(REVOKED_AT):
        return None
    return serving_digest(key, {name: value for name, value in row.items() if name != REVOKED_AT})


def serving_record(ws: str, route: str, page: int, serving: Iterable[Mapping[str, Any]], key: bytes,
                   fields: tuple[str, ...] = TOKEN_ROUTING_FIELDS) -> Row:
    """One page's record of the rows that serve default: their keyed digests (of ``fields``), sorted, packed."""
    digests = sorted(serving_digest(key, row, fields) for row in serving)
    return {'pk': f'WS#{ws}', 'sk': f'{SERVING_SK_PREFIX}{route}#{page:06d}', 'route': route, 'page': page,
            'count': len(digests), 'digests': b''.join(bytes.fromhex(digest) for digest in digests)}


def closing_record(ws: str, route: str, *, pages: int, done: bool) -> Row:
    """A route's closing record: the pages its last walk recorded, and whether that walk ended (``done``)."""
    return {'pk': f'WS#{ws}', 'sk': f'{SERVING_SK_PREFIX}{route}#{END_SK}', 'route': route, 'pages': pages,
            'done': done}


def unpacked_digests(record: Mapping[str, Any]) -> list[str]:
    """A serving record's digests as hex, in their stored (sorted) order (DynamoDB answers the bytes as a Binary)."""
    raw = record['digests']
    packed = bytes(getattr(raw, 'value', raw))
    return [packed[start:start + DIGEST_BYTES].hex() for start in range(0, len(packed), DIGEST_BYTES)]


Counts = dict[str, int]
#: A route's page reader: the page after ``cursor`` (its rows and the next start, None at the end).
PageReader = Callable[[Cursor], tuple[list[Row], Cursor]]
#: A route's page router: one page's rows counted and, when applying, routed, each row that serves default after it
#: added to the list it is given as it goes (so a page stopped partway records what it routed).
PageRouter = Callable[[list[Row], Counts, list[Row]], None]


@dataclass(frozen=True)
class Route:
    """One route's walk: its name, its counts' names, how it reads a page and routes it, and the fields its record
    digests."""

    name: str
    counted: tuple[str, ...]
    read: PageReader
    route: PageRouter
    fields: tuple[str, ...]
    #: A page's record adds its digests to those already recorded under it, never replacing them (a Scan's pages,
    #: which need not fall alike on a rerun: the module docstring's ``participant-tokens``).
    cumulative: bool = False


def run_route(store: Store, ws: str, key: bytes, route: Route, *, apply: bool, guard: Callable[[], None],
              max_pages: int) -> dict[str, Any]:
    """``route`` walked (``_walk``) into its report: ``ready`` (``routed``, or ``would_route`` for a dry run) or
    ``stopped`` with its reason, and its counts either way."""
    counts = dict.fromkeys(route.counted, 0)
    try:
        _walk(store, ws, key, route, counts, apply=apply, guard=guard, max_pages=max_pages)
    except RouteStopped as stopped:
        return {'route': route.name, 'status': 'stopped', 'reason': stopped.reason, **counts}
    return {'route': route.name, 'status': 'ready', 'outcome': 'routed' if apply else 'would_route', **counts}


def _walk(store: Store, ws: str, key: bytes, route: Route, counts: Counts, *, apply: bool, guard: Callable[[], None],
          max_pages: int) -> None:
    """``route``'s pages, ``guard`` before each, each recorded and the closing record put (the module docstring);
    RouteStopped past ``max_pages``, or by a page."""
    cursor: Cursor = None
    for page in range(max_pages):
        guard()
        if apply and not page:
            store.put_record(closing_record(ws, route.name, pages=0, done=False))
        rows, cursor = route.read(cursor)
        serving: list[Row] = []
        try:
            route.route(rows, counts, serving)
        finally:
            if apply:
                record = serving_record(ws, route.name, page, serving, key, route.fields)
                store.put_record(_with_earlier(store, record) if route.cumulative else record)
        if cursor is None:
            if apply:
                store.put_record(closing_record(ws, route.name, pages=page + 1, done=True))
            return
    raise RouteStopped(PAGE_CAP_REACHED)


def route_tokens(store: Store, ws: str, key: bytes, *, apply: bool, guard: Callable[[], None] = _no_guard,
                 max_pages: int = MAX_PAGES) -> dict[str, Any]:
    """The route ``tokens`` (the module docstring): a dry run (``apply`` False) counts what it would route and writes
    nothing; ``--apply`` routes and records each page, ``guard`` called before each."""
    route = Route(
        name=ROUTE_TOKENS, counted=('read', 'routed', 'already', 'elsewhere'),
        read=lambda cursor: store.query_page(TOKENS_TABLE, GLOBAL_TOKEN_PK, TOKEN_SK_PREFIX, TOKEN_ROUTING_FIELDS,
                                             cursor),
        route=lambda rows, counts, serving: _route_token_page(store, ws, rows, counts, serving, apply=apply),
        fields=TOKEN_ROUTING_FIELDS)
    return run_route(store, ws, key, route, apply=apply, guard=guard, max_pages=max_pages)


def _route_token_page(store: Store, ws: str, rows: Iterable[Row], counts: dict[str, int], serving: list[Row], *,
                      apply: bool) -> None:
    """One page's tokens counted and, with ``apply``, routed; each row that serves default after it added to
    ``serving`` as it goes (so a page stopped partway records what it routed)."""
    for row in rows:
        counts['read'] += 1
        _route_row(store, Target(TOKENS_TABLE, WORKSPACE_ATTRIBUTE, CHANGED_SINCE_READ), ws, row, counts, serving,
                   apply=apply)


@dataclass(frozen=True)
class Target:
    """Where a route writes default's id: its table, the attribute naming a row's workspace, the reason it stops
    when a row changed since its read, and what else the row must still hold (``expect``)."""

    table: str
    attribute: str
    changed: str
    expect: Mapping[str, str] = field(default_factory=dict)


def _route_row(store: Store, target: Target, ws: str, row: Row, counts: Counts, serving: list[Row], *,
               apply: bool) -> None:
    """One row: ``already`` default's, ``elsewhere`` (another workspace's, or a value naming none), or routed (with
    ``apply``, conditionally: RouteStopped by ``target.changed`` when the row changed since its read); a row that
    serves default after it added to ``serving``."""
    current = row.get(target.attribute)
    if current == ws:
        counts['already'] += 1
        serving.append(row)
    elif current is not None:
        counts['elsewhere'] += 1
    else:
        counts['routed'] += 1
        if apply:
            key = {'pk': str(row['pk']), 'sk': str(row['sk'])}
            if not store.set_if_absent(target.table, key, target.attribute, ws, **target.expect):
                raise RouteStopped(target.changed)
            serving.append({**row, target.attribute: ws})


def _with_earlier(store: Store, record: Row) -> Row:
    """``record`` with the digests already recorded under its key added (each once, sorted)."""
    earlier = store.read_control({'pk': str(record['pk']), 'sk': str(record['sk'])}, ('digests',))
    if earlier is None or 'digests' not in earlier:
        return record
    digests = sorted({*unpacked_digests(earlier), *unpacked_digests(record)})
    return {**record, 'count': len(digests), 'digests': b''.join(bytes.fromhex(digest) for digest in digests)}


def route_participant_tokens(store: Store, ws: str, key: bytes, *, apply: bool,
                              guard: Callable[[], None] = _no_guard, max_pages: int = MAX_PAGES) -> dict[str, Any]:
    """The route ``participant-tokens`` (the module docstring): the table's token rows a Scan page, each naming no
    workspace listed in default's index and stamped; a dry run counts and writes nothing."""
    route = Route(
        name=ROUTE_PARTICIPANT_TOKENS, counted=('read', 'routed', 'already', 'elsewhere'),
        read=lambda cursor: store.scan_page(PARTICIPANTS_TABLE, PARTICIPANT_TOKENS_HEAD,
                                            PARTICIPANT_TOKEN_ROUTING_FIELDS, cursor),
        route=lambda rows, counts, serving: _route_participant_token_page(store, ws, rows, counts, serving,
                                                                          apply=apply),
        fields=PARTICIPANT_TOKEN_ROUTING_FIELDS, cumulative=True)
    return run_route(store, ws, key, route, apply=apply, guard=guard, max_pages=max_pages)


def _route_participant_token_page(store: Store, ws: str, rows: Iterable[Row], counts: Counts, serving: list[Row], *,
                                  apply: bool) -> None:
    """One page's participant tokens: each one's hash checked (else RouteStopped ``participant_token_malformed``);
    ``already`` default's, ``elsewhere`` (any other value, a stored null included), or, with no ``workspace_id``,
    routed: with ``apply``, its index row put in default, then its stamp, only while it still has none (RouteStopped
    ``participant_token_changed`` otherwise)."""
    scope = WorkspaceScope(ws)
    for row in rows:
        counts['read'] += 1
        try:
            index = token_index_key(str(row['pk']).removeprefix(PARTICIPANT_TOKENS_HEAD), workspace=scope)
        except ValueError:
            raise RouteStopped(PARTICIPANT_ROW_MALFORMED) from None
        if row.get('sk') not in PARTICIPANT_TOKEN_KINDS:
            raise RouteStopped(PARTICIPANT_ROW_MALFORMED)
        _stamp_unless_named(store, PARTICIPANTS_TABLE, ws, row, {'pk': str(row['pk']), 'sk': str(row['sk'])},
                            lambda found=index: found, counts, serving, apply=apply, changed=PARTICIPANT_ROW_CHANGED)


def _stamp_unless_named(store: Store, table: str, ws: str, row: Row, key: dict[str, str], index: Callable[[], Row],
                        counts: Counts, serving: list[Row], *, apply: bool, changed: str) -> None:
    """One read row of a stamping route: ``already`` when it names default (it serves), ``elsewhere`` when it names
    any other value (a stored null included), else ``routed``: with ``apply``, its ``index`` row put in default, then
    its stamp at ``key``, only while it still has none (RouteStopped ``changed`` otherwise)."""
    if WORKSPACE_FIELD in row:
        named = row[WORKSPACE_FIELD] == ws
        counts['already' if named else 'elsewhere'] += 1
        if named:
            serving.append(row)
        return
    counts['routed'] += 1
    if apply:
        store.put_row(table, index())
        if not store.set_if_missing(table, key, WORKSPACE_FIELD, ws):
            raise RouteStopped(changed)
        serving.append({**row, WORKSPACE_FIELD: ws})


def route_plans(store: Store, ws: str, key: bytes, *, apply: bool, guard: Callable[[], None] = _no_guard,
                max_pages: int = MAX_PAGES) -> dict[str, Any]:
    """The route ``plans`` (the module docstring): the table's ``PLAN#`` rows a Scan page, each ``META`` naming no
    workspace listed in default's agents registry and stamped; a dry run counts and writes nothing."""
    route = Route(
        name=ROUTE_PLANS, counted=('read', 'routed', 'already', 'elsewhere'),
        read=lambda cursor: store.scan_page(AGENTS_TABLE, PLAN_PK_PREFIX, PLAN_ROUTING_FIELDS, cursor),
        route=lambda rows, counts, serving: _route_plan_page(store, ws, rows, counts, serving, apply=apply),
        fields=PLAN_ROUTING_FIELDS, cumulative=True)
    return run_route(store, ws, key, route, apply=apply, guard=guard, max_pages=max_pages)


def _route_plan_page(store: Store, ws: str, rows: Iterable[Row], counts: Counts, serving: list[Row], *,
                     apply: bool) -> None:
    """One page's plans (their ``META`` rows; a step's or an event's row is not one): each one's id checked (else
    RouteStopped ``plan_malformed``); ``already`` default's, ``elsewhere`` (any other value), or, with no
    ``workspace_id``, routed: with ``apply``, its registry row put in default, then its stamp, only while it still has
    none (RouteStopped ``plan_changed`` otherwise)."""
    for row in rows:
        if row.get('sk') != PLAN_META_SK:
            continue
        counts['read'] += 1
        plan_id = str(row['pk']).removeprefix(PLAN_PK_PREFIX)
        if not plan_id or '#' in plan_id:
            raise RouteStopped(PLAN_ROW_MALFORMED)
        _stamp_unless_named(store, AGENTS_TABLE, ws, row, {'pk': str(row['pk']), 'sk': PLAN_META_SK},
                            lambda found=row, plan=plan_id: plan_registry_row(ws, plan,
                                                                             str(found.get('created_at') or '')),
                            counts, serving, apply=apply, changed=PLAN_ROW_CHANGED)


def route_voice_sessions(store: Store, ws: str, key: bytes, *, apply: bool, guard: Callable[[], None] = _no_guard,
                         max_pages: int = MAX_PAGES) -> dict[str, Any]:
    """The route ``voice-sessions`` (the module docstring): default's projects a page (its registry), each one's
    session pointers, each pointed-to session stamped; a dry run counts and writes nothing."""
    route = Route(
        name=ROUTE_VOICE_SESSIONS, counted=('read', 'routed', 'already', 'elsewhere', 'missing'),
        read=lambda cursor: store.query_page(PROJECTS_TABLE, project_registry_pk(workspace=WorkspaceScope(ws)), '',
                                             ('pk', 'sk'), cursor),
        route=lambda rows, counts, serving: _route_session_page(store, ws, rows, counts, serving, apply=apply,
                                                                guard=guard, max_pages=max_pages),
        fields=SESSION_ROUTING_FIELDS)
    return run_route(store, ws, key, route, apply=apply, guard=guard, max_pages=max_pages)


def _route_session_page(store: Store, ws: str, projects: Iterable[Row], counts: Counts, serving: list[Row], *,
                        apply: bool, guard: Callable[[], None], max_pages: int) -> None:
    """One page of default's projects: each project's session pointers, each session counted and, with ``apply``,
    stamped; ``guard`` before each project too (a project may point to many sessions)."""
    for registry_row in projects:
        guard()
        project = str(registry_row['sk'])
        for session in _pointed_sessions(store, ws, project, max_pages):
            counts['read'] += 1
            _route_session(store, ws, project, session, counts, serving, apply=apply)


def _pointed_sessions(store: Store, ws: str, project: str, max_pages: int) -> list[str]:
    """The session ids ``project``'s partition in default points to (its ``VOICE#{s}`` rows), every page of them."""
    pk = project_pk(project, workspace=WorkspaceScope(ws))
    sessions: list[str] = []
    cursor: Cursor = None
    for _page in range(max_pages):
        rows, cursor = store.query_page(PROJECTS_TABLE, pk, SESSION_PREFIX, ('pk', 'sk'), cursor)
        sessions.extend(str(row['sk']).removeprefix(SESSION_PREFIX) for row in rows)
        if cursor is None:
            return sessions
    raise RouteStopped(POINTER_PAGE_CAP_REACHED)


def _route_session(store: Store, ws: str, project: str, session: str, counts: Counts, serving: list[Row], *,
                   apply: bool) -> None:
    """One pointed-to session: ``missing`` (no row), ``already`` default's, ``elsewhere`` (another workspace's), or
    stamped; RouteStopped for a row naming another project than its pointer's."""
    key = session_key(session)
    row = store.read_row(PROJECTS_TABLE, key, SESSION_ROUTING_FIELDS)
    if row is None:
        counts['missing'] += 1
        return
    current = row.get(WORKSPACE_FIELD)
    if current is not None and current != ws:
        counts['elsewhere'] += 1  # another workspace's (or a value naming none), whatever its project: never read on
        return
    if row.get('project_id') != project:
        raise RouteStopped(SESSION_PROJECT_DIFFERS)
    _route_row(store, Target(PROJECTS_TABLE, WORKSPACE_FIELD, SESSION_CHANGED, {'project_id': project}), ws, row,
               counts, serving, apply=apply)


def route_deleted_projects(store: Store, ws: str, key: bytes, *, apply: bool, now: Callable[[], datetime],
                           guard: Callable[[], None] = _no_guard, max_pages: int = MAX_PAGES) -> dict[str, Any]:
    """The route ``deleted-projects`` (the module docstring): default's registry a page, each project's deployment
    ``META`` read, each deleted one's registry row marked; a dry run counts and writes nothing. ``now`` is read once:
    the time a deleted project with no delete start is marked with."""
    at = now().isoformat()
    route = Route(
        name=ROUTE_DELETED_PROJECTS, counted=('read', 'routed', 'already', 'live'),
        read=lambda cursor: store.query_page(PROJECTS_TABLE, project_registry_pk(workspace=WorkspaceScope(ws)), '',
                                             REGISTRY_ROUTING_FIELDS, cursor),
        route=lambda rows, counts, serving: _mark_deleted_page(store, rows, counts, serving, apply=apply, at=at),
        fields=REGISTRY_ROUTING_FIELDS)
    return run_route(store, ws, key, route, apply=apply, guard=guard, max_pages=max_pages)


def _mark_deleted_page(store: Store, rows: Iterable[Row], counts: Counts, serving: list[Row], *, apply: bool,
                       at: str) -> None:
    """One page of default's registry: each project ``live`` (its deployment ``META`` there and no tombstone),
    ``already`` marked, or marked (with ``apply``, conditionally: RouteStopped by ``registry_changed`` when the row
    was marked since its read); the persona library's reserved id is not a project and is not read."""
    for row in rows:
        project = str(row['sk'])
        if project == COMPANY_PERSONAS_CONTAINER:
            continue
        if not is_project_id(project):
            raise RouteStopped(REGISTRY_ROW_MALFORMED)
        counts['read'] += 1
        meta = store.read_row(PROJECTS_TABLE, project_meta_key(project, workspace=None), META_ROUTING_FIELDS)
        if meta is not None and not is_project_tombstone(meta):
            if row.get(DELETED_AT) is not None:  # default marks deleted a project the deployment holds live
                raise RouteStopped(LIVE_PROJECT_MARKED)
            counts['live'] += 1
        elif row.get(DELETED_AT) is not None:
            counts['already'] += 1
            serving.append(row)
        else:
            counts['routed'] += 1
            started = str((meta or {}).get(PROJECT_DELETION_ATTRIBUTE) or at)
            if apply:
                if not store.set_if_absent(PROJECTS_TABLE, {'pk': str(row['pk']), 'sk': project}, DELETED_AT, started):
                    raise RouteStopped(REGISTRY_CHANGED)
                serving.append({**row, DELETED_AT: started})


def route_forms(store: Store, ws: str, key: bytes, *, apply: bool, now: Callable[[], datetime],
                guard: Callable[[], None] = _no_guard, max_pages: int = MAX_PAGES) -> dict[str, Any]:
    """The route ``forms`` (the module docstring): default's forms a page, each routable one's lookup written (its
    ``created_at`` the run's time, read once); a dry run counts and writes nothing."""
    at = now().isoformat()
    route = Route(
        name=ROUTE_FORMS, counted=('read', 'routed', 'already', 'unroutable', 'pin_forms'),
        read=lambda cursor: store.query_page(AGGREGATES_TABLE, WorkspaceScope(ws).key(FEEDBACK_FORM_PK),
                                             FORM_SK_PREFIX, ('pk', 'sk'), cursor),
        route=lambda rows, counts, serving: _route_form_page(store, ws, rows, counts, serving, apply=apply, at=at),
        fields=LOOKUP_ROUTING_FIELDS)
    return run_route(store, ws, key, route, apply=apply, guard=guard, max_pages=max_pages)


def _route_form_page(store: Store, ws: str, rows: Iterable[Row], counts: Counts, serving: list[Row], *, apply: bool,
                     at: str) -> None:
    """One page of default's forms: each one ``unroutable`` (an id the public routes never look up), ``already``
    routed to default, or given its lookup (with ``apply``, a conditional put: RouteStopped by ``lookup_changed``
    when one appeared since the read); a lookup naming another workspace stops the route."""
    for row in rows:
        form = str(row['sk']).removeprefix(FORM_SK_PREFIX)
        counts['read'] += 1
        if PIN_FORM_ID.fullmatch(form):
            counts['pin_forms'] += 1  # 7.356.00's Open item decides a deployment pin form's route first
            continue
        if not ROUTABLE_FORM_ID.fullmatch(form):
            counts['unroutable'] += 1
            continue
        lookup = store.read_control(lookup_key(form), LOOKUP_ROUTING_FIELDS)
        if lookup is not None:
            if lookup.get(WORKSPACE_FIELD) != ws:
                raise RouteStopped(FORM_ROUTED_ELSEWHERE)
            counts['already'] += 1
            serving.append(lookup)
            continue
        counts['routed'] += 1
        if apply:
            routed = {**lookup_key(form), WORKSPACE_FIELD: ws, 'created_at': at}
            if not store.put_control(routed):
                raise RouteStopped(LOOKUP_CHANGED)
            serving.append(routed)


def route_plugins(store: Store, ws: str, key: bytes, *, plugins: Sequence[str], apply: bool,
                  guard: Callable[[], None] = _no_guard, max_pages: int = MAX_PAGES) -> dict[str, Any]:
    """The route ``plugins`` (the module docstring): each plugin a plugins step enabled for default (``plugins``,
    the runner's: migration_wiring.py ``enabled_plugins``) read and recorded; nothing written but the record."""
    named = tuple(dict.fromkeys(plugins))  # a plugin named twice is read and recorded once
    route = Route(
        name=ROUTE_PLUGINS, counted=('read', 'already'),
        read=lambda _cursor: (_plugin_rows(store, ws, named), None),
        route=_record_plugin_page,
        fields=PLUGIN_ROUTING_FIELDS)
    return run_route(store, ws, key, route, apply=apply, guard=guard, max_pages=max_pages)


def _plugin_rows(store: Store, ws: str, plugins: Sequence[str]) -> list[Row]:
    """Default's row of each plugin (``PLUGIN#{plugin}`` / ``WS#{d}``), read strongly consistent; RouteStopped for an id
    not shaped like a plugin's (``plugin_id_malformed``) or a plugin M2 did not enable (``plugin_not_enabled``):
    enabling is M2's, with the plugin's settings first, never this route's."""
    rows: list[Row] = []
    for plugin in plugins:
        if not is_valid_plugin_identifier(plugin):
            raise RouteStopped(PLUGIN_ID_MALFORMED)
        if plugin in DEPLOYMENT_ONLY_PLUGINS:  # never a workspace's (shared/workspace_plugin_settings.py)
            raise RouteStopped(PLUGIN_DEPLOYMENT_ONLY)
        row = store.read_control(plugin_key(plugin, ws), PLUGIN_ROUTING_FIELDS)
        if row is None:
            raise RouteStopped(PLUGIN_NOT_ENABLED)
        rows.append(row)
    return rows


def _record_plugin_page(rows: Iterable[Row], counts: Counts, serving: list[Row]) -> None:
    """Each of default's plugin rows serves it already (M2 wrote it): counted and recorded."""
    for row in rows:
        counts['read'] += 1
        counts['already'] += 1
        serving.append(row)


def route_review_links(store: Store, ws: str, key: bytes, *, apply: bool, now: Callable[[], datetime],
                       guard: Callable[[], None] = _no_guard, max_pages: int = MAX_PAGES) -> dict[str, Any]:
    """The route ``review-links`` (the module docstring): default's link registry a page, each link's deployment row
    saved to default's control partition and overwritten with default's routing row (``routed_at`` the run's time,
    read once); a dry run counts and writes nothing."""
    at = now().isoformat()
    route = Route(
        name=ROUTE_REVIEW_LINKS, counted=('read', 'routed', 'already', 'missing'),
        read=lambda cursor: store.query_page(PROJECTS_TABLE, review_link_registry_pk(workspace=WorkspaceScope(ws)),
                                             '', ('pk', 'sk'), cursor),
        route=lambda rows, counts, serving: _route_link_page(store, ws, rows, counts, serving, apply=apply, at=at),
        fields=LINK_ROUTING_FIELDS)
    return run_route(store, ws, key, route, apply=apply, guard=guard, max_pages=max_pages)


def _route_link_page(store: Store, ws: str, rows: Iterable[Row], counts: Counts, serving: list[Row], *, apply: bool,
                     at: str) -> None:
    """One page of default's link registry: each link ``missing`` (no deployment row: it expired), ``already``
    routed to default, or saved and routed (``_route_link``); RouteStopped for a registry row naming no link id."""
    for registry_row in rows:
        share = str(registry_row['sk'])
        if not is_stored_share_id(share):
            raise RouteStopped(REGISTRY_ROW_MALFORMED)
        counts['read'] += 1
        link = store.read_full(PROJECTS_TABLE, share_key(share))
        if link is None:
            counts['missing'] += 1
            continue
        if ROUTE_WORKSPACE_FIELD in link:  # a route (routing_of): a null one routes nowhere
            if link.get(ROUTE_WORKSPACE_FIELD) != ws:
                raise RouteStopped(LINK_ROUTED_ELSEWHERE)
            counts['already'] += 1
            serving.append(link)
            continue
        _route_link(store, ws, share, link, counts, serving, apply=apply, at=at)


def _route_link(store: Store, ws: str, share: str, link: Row, counts: Counts, serving: list[Row], *, apply: bool,
                at: str) -> None:
    """A deployment link default holds a copy of (else ``link_not_copied``: a reviewer routed to default would meet
    a 404) equal to it but for its key and the migration's marks (else ``link_copy_differs``), its ``ttl`` a positive
    whole epoch second (else ``link_ttl_malformed``): with ``apply``, saved whole to
    ``WS#{d}`` / ``MIGRATION#docshare#{id}`` (a put if new; one there already must hold this very link, else
    ``saved_link_differs``), then overwritten with the routing row, only while it names no workspace (else
    ``link_changed``)."""
    copy = store.read_full(PROJECTS_TABLE, workspace_link_key(share, ws))
    if copy is None and ttl_passed(link, at):  # voc-projects' TTL swept the copy first: an expired link
        counts['missing'] += 1
        return
    if copy is None:
        raise RouteStopped(LINK_NOT_COPIED)
    if {name: value for name, value in copy.items() if name not in COPY_KEY_FIELDS} != \
            {name: value for name, value in link.items() if name not in COPY_KEY_FIELDS}:
        raise RouteStopped(LINK_COPY_DIFFERS)  # changed after M2 copied it: never served as it was
    ttl = link.get('ttl')
    if isinstance(ttl, bool) or not isinstance(ttl, int | Decimal) or ttl <= 0 or ttl != int(ttl):
        raise RouteStopped(LINK_TTL_MALFORMED)
    counts['routed'] += 1
    if not apply:
        return
    saved_key = {'pk': f'WS#{ws}', 'sk': f'{SAVED_LINK_SK_PREFIX}{share}'}
    if not store.put_control({**saved_key, 'link': link, 'saved_at': at}):
        saved = store.read_control(saved_key, ('pk', 'sk', 'link'))
        if saved is None or saved.get('link') != link:
            raise RouteStopped(SAVED_LINK_DIFFERS)
    routing = {**share_key(share), ROUTE_WORKSPACE_FIELD: ws, 'routed_at': at, 'ttl': ttl}
    if not store.put_over(PROJECTS_TABLE, routing, ROUTE_WORKSPACE_FIELD):
        raise RouteStopped(LINK_CHANGED)
    serving.append(routing)


#: DynamoDB's TTL never deletes an item whose ``ttl`` is more than five years past.
TTL_SWEEP_WINDOW_SECONDS: Final = 5 * 365 * 86_400


def ttl_passed(item: Mapping[str, Any], at: str | float) -> bool:
    """Whether voc-projects' TTL may have swept ``item`` by ``at`` (an ISO time, or epoch seconds): its ``ttl`` a
    positive whole epoch second, at or before ``at`` and within DynamoDB's sweep window (``TTL_SWEEP_WINDOW_SECONDS``);
    a link and its default copy are swept on their own days. A ``ttl`` that is no number, a fraction, zero or below,
    or older than the window is never swept: False, so a row gone with such a ``ttl`` still stops by name. The run's
    time is the caller's: M3-4's route reads it once at its start, M4's rollback per row."""
    ttl = item.get('ttl')
    if isinstance(ttl, bool) or not isinstance(ttl, int | Decimal) or ttl <= 0 or ttl != int(ttl):
        return False
    if isinstance(at, int | float):
        now = float(at)
    else:
        when = datetime.fromisoformat(at)
        now = (when if when.tzinfo else when.replace(tzinfo=UTC)).timestamp()  # a time with no zone is UTC
    return now - TTL_SWEEP_WINDOW_SECONDS <= ttl <= now


def drop_saved_links(store: Store, ws: str, *, apply: bool, guard: Callable[[], None] = _no_guard,
                     max_pages: int = MAX_PAGES) -> dict[str, Any]:
    """The review links' saved rows (``route_review_links``: voc-workspaces ``WS#{d}`` / ``MIGRATION#docshare#{id}``)
    deleted, M3-5's open-writes step's last write before it releases the lock (voc-lead, 2026-12-08 03:09, R4's (b)):
    they hold a link's secret and its reviewers' addresses, no erasure by email reaches them, no rollback can use them
    once writes open, and no erasure of the deployment's scope runs while M3 holds the lock (a drop that stops leaves
    the rest for a rerun: the design's named gap). A page at a time, ``guard`` before each; a dry run
    counts them and deletes nothing. Only default's own saved link rows are read: no other control row, no other
    workspace's; each is deleted only while it holds its ``link``. The rollback (M4) calls it too, after it writes the
    links back. The report holds counts only."""
    counts = {'read': 0, 'dropped': 0}
    try:
        _drop_pages(store, ws, counts, apply=apply, guard=guard, max_pages=max_pages)
    except RouteStopped as stopped:
        return {'route': DROP_SAVED_LINKS, 'status': 'stopped', 'reason': stopped.reason, **counts}
    return {'route': DROP_SAVED_LINKS, 'status': 'ready', 'outcome': 'dropped' if apply else 'would_drop', **counts}


def _drop_pages(store: Store, ws: str, counts: Counts, *, apply: bool, guard: Callable[[], None],
                max_pages: int) -> None:
    """Default's saved link rows page by page; RouteStopped past ``max_pages`` (what it did not reach is kept)."""
    cursor: Cursor = None
    for _page in range(max_pages):
        guard()
        rows, cursor = store.query_control(f'WS#{ws}', SAVED_LINK_SK_PREFIX, ('pk', 'sk'), cursor)
        for row in rows:
            counts['read'] += 1
            if apply and store.delete_control({'pk': str(row['pk']), 'sk': str(row['sk'])}, SAVED_LINK_ATTRIBUTE):
                counts['dropped'] += 1
        if cursor is None:
            return
    raise RouteStopped(PAGE_CAP_REACHED)


def _written(write: Callable[[], Any]) -> bool:
    """``write`` (a conditional one) sent: True when it was, False when its condition failed (any other error
    raises)."""
    try:
        write()
    except ClientError as error:
        if is_conditional_check_failure(error):
            return False
        raise
    return True


def dynamodb_store(resource: Any, tables: Mapping[str, str], workspaces_table: str, *,
                   page_rows: int = PAGE_ROWS) -> Store:
    """The routes' store over boto3: ``tables`` maps a family table's logical name (``voc-projects``) to its
    deployed name (M1's ``family_tables``); ``page_rows`` rows a page."""
    workspaces = resource.Table(workspaces_table)

    def query_page(table: str, pk: str, sk_prefix: str, fields: tuple[str, ...],
                   cursor: Cursor) -> tuple[list[Row], Cursor]:
        return query_from(resource.Table(tables[table]), pk, sk_prefix, fields, cursor)

    def query_from(target: Any, pk: str, sk_prefix: str, fields: tuple[str, ...],
                   cursor: Cursor) -> tuple[list[Row], Cursor]:
        projected = {f'#f{index}': name for index, name in enumerate(dict.fromkeys(('pk', 'sk', *fields)))}
        by_prefix = bool(sk_prefix)  # DynamoDB refuses an empty prefix: none reads the whole partition
        request: dict[str, Any] = {
            'KeyConditionExpression': '#pk = :pk' + (' AND begins_with(#sk, :prefix)' if by_prefix else ''),
            'ExpressionAttributeNames': {'#pk': 'pk', **({'#sk': 'sk'} if by_prefix else {}), **projected},
            'ExpressionAttributeValues': {':pk': pk, **({':prefix': sk_prefix} if by_prefix else {})},
            'ConsistentRead': True, 'ProjectionExpression': ', '.join(projected), 'Limit': page_rows}
        if cursor:
            request['ExclusiveStartKey'] = dict(cursor)
        response = target.query(**request)
        return list(response.get('Items', [])), response.get('LastEvaluatedKey')

    def set_if_absent(table: str, key: dict[str, str], attribute: str, value: str, **expect: str) -> bool:
        held = ''.join(f' AND #e{index} = :e{index}' for index in range(len(expect)))
        return _written(lambda: resource.Table(tables[table]).update_item(
            Key=key, UpdateExpression='SET #attribute = :value',
            ConditionExpression=('attribute_exists(#pk) AND (attribute_not_exists(#attribute) '
                                 f'OR attribute_type(#attribute, :null)){held}'),
            ExpressionAttributeNames={'#attribute': attribute, '#pk': 'pk',
                                      **{f'#e{index}': name for index, name in enumerate(expect)}},
            ExpressionAttributeValues={':value': value, ':null': 'NULL',
                                       **{f':e{index}': held_value
                                          for index, held_value in enumerate(expect.values())}}))

    def read_from(target: Any, key: dict[str, str], fields: tuple[str, ...]) -> Row | None:
        projected = {f'#f{index}': name for index, name in enumerate(dict.fromkeys(('pk', 'sk', *fields)))}
        item = target.get_item(Key=key, ConsistentRead=True, ProjectionExpression=', '.join(projected),
                               ExpressionAttributeNames=projected).get('Item')
        return dict(item) if item is not None else None

    def put_control(item: Mapping[str, Any]) -> bool:
        return _written(lambda: workspaces.put_item(Item=dict(item), ConditionExpression='attribute_not_exists(pk)'))

    def put_over(table: str, item: Mapping[str, Any], absent: str) -> bool:
        return _written(lambda: resource.Table(tables[table]).put_item(
            Item=dict(item), ConditionExpression='attribute_exists(#pk) AND attribute_not_exists(#absent)',
            ExpressionAttributeNames={'#pk': 'pk', '#absent': absent}))

    def read_full(table: str, key: dict[str, str]) -> Row | None:
        item = resource.Table(tables[table]).get_item(Key=key, ConsistentRead=True).get('Item')
        return dict(item) if item is not None else None

    def scan_page(table: str, pk_prefix: str, fields: tuple[str, ...], cursor: Cursor) -> tuple[list[Row], Cursor]:
        projected = {f'#f{index}': name for index, name in enumerate(dict.fromkeys(('pk', 'sk', *fields)))}
        request: dict[str, Any] = {
            'FilterExpression': 'begins_with(#pk, :prefix)', 'ExpressionAttributeNames': {'#pk': 'pk', **projected},
            'ExpressionAttributeValues': {':prefix': pk_prefix}, 'ConsistentRead': True,
            'ProjectionExpression': ', '.join(projected), 'Limit': page_rows}
        if cursor:
            request['ExclusiveStartKey'] = dict(cursor)
        response = resource.Table(tables[table]).scan(**request)
        return list(response.get('Items', [])), response.get('LastEvaluatedKey')

    def set_if_missing(table: str, key: dict[str, str], attribute: str, value: str) -> bool:
        return _written(lambda: resource.Table(tables[table]).update_item(
            Key=key, UpdateExpression='SET #attribute = :value',
            ConditionExpression='attribute_exists(#pk) AND attribute_not_exists(#attribute)',
            ExpressionAttributeNames={'#attribute': attribute, '#pk': 'pk'}, ExpressionAttributeValues={':value': value}))

    return Store(query_page=query_page, scan_page=scan_page, set_if_missing=set_if_missing,
                 put_row=lambda table, item: resource.Table(tables[table]).put_item(Item=dict(item)),
                 set_if_absent=set_if_absent, put_over=put_over, read_full=read_full,
                 read_row=lambda table, key, fields: read_from(resource.Table(tables[table]), key, fields),
                 put_record=lambda record: workspaces.put_item(Item=dict(record)), put_control=put_control,
                 read_control=lambda key, fields: read_from(workspaces, key, fields),
                 query_control=lambda pk, prefix, fields, cursor: query_from(workspaces, pk, prefix, fields, cursor),
                 delete_control=lambda key, held: _written(lambda: workspaces.delete_item(
                     Key=key, ConditionExpression='attribute_exists(#held)', ExpressionAttributeNames={'#held': held})))
