"""3h-M2, the copy into ``default`` (docs/multi-workspace.md, "The migration into `default` (3h-M0 to M4)", M2): its
steps, run by an operator one at a time: ``create-default`` (M2b), then ``members`` (M2c), then the family copies
(``COPY_STEPS``; the copy's engine is migration_copy.py, beside this script): ``runs`` (M2d), ``settings`` (M2e,
whose ``sources`` is copied by its own rule, ``settings_item``: without the profiles' window fields, ``default_pii``
written explicitly, a profile a workspace refuses refused here too), ``forms`` (M2f: the feedback forms, their test
responses and the prototypes' pins, without the short-lived rows: a visit's dedupe, a person's hourly AI counters),
``objects`` (M2g2: the raw data bucket's ``raw/`` and ``silver/`` objects into default's ``ws/{d}/raw/`` and
``ws/{d}/silver/``, at the same keys, as they were; the engine is migration_objects.py, beside this script; an
erasure reaches those copies since 7.386.00), ``feedback`` (M2h2: the feedback items, after ``objects``:
their partitions under default's prefix, their object links rewritten to the copies, default's earliest-date
watermark lowered before each page; ``feedback_item``; an erasure reaches them since 7.388.00), ``objectives``,
``category-access`` (7.457.00: each person's category restriction into default's own row), ``model-picks`` (8.00.00:
the deployment's AI-model picks into default's ``WS#{d}#SETTINGS#model``, the deployment's row kept as the floor),
``briefs`` (8.00.00: the
morning brief's briefs, subscribers and preferences into default's ``WS#{d}#BRIEF``), ``participants``, ``memory``, ``conversations`` and ``watermarks`` (M2 #3 to #6 and the plugins' watermarks:
``COPY_STEPS``' notes), ``engineering`` (3g3-c E1: the engineering agents' rows),
``engineering-agents`` (E3: their rows in voc-agents, default's id in the scope's place after each head),
``engineering-settings`` (8.00.00: the hard cap, the roles' models and the Fable switch into default's
``WS#{d}#SETTINGS#engineering``, and since stream A4 the setup guide's progress into its
``WS#{d}#SETTINGS#engineering_setup``, each registry row first), ``engineering-audit`` (8.00.00, stream A3: the
deployment's engineering audit trails in voc-agents, and since stream A4 the settings' history from before 8.00.00,
into default's ``WS#{d}#AUDIT#engineering…``, and the agents' pause and resume history since 8.00.00 into default's
``WS#{d}#AUDIT#agent#…``, the originals kept),
``engineering-objects`` (E2: the engineering workspace bucket's ``ws/default/…`` objects into ``ws/{d}/…``, by the
``objects`` step's walk, ``ENGINEERING_PLAN``; the rules are migration_engineering_objects.py), ``projects`` and
``project_links`` (the projects' wave, P1: each row's project
registered in default, with its id's claim, before the row; the rules are migration_projects.py, beside this script,
and the step's page guard is ``ProjectRegistries``), ``docshares`` (P3: each review link's registry row put before the
link; migration_links.py, its guard ``LinkRegistries``), ``library`` (P4: each passage's item row put before it,
each item's files copied under ``ws/{d}/library/`` once a run; migration_library.py, its guard ``LibraryRegistries``),
``company-personas`` (the company persona library, a fixed container: its ``META`` and personas, each avatar copied
under ``ws/{d}/avatars/`` before its row by P2's rules, no registry row and no claim; its guard
``PersonaLibraryObjects``), ``feature-boards`` (B5: the feedback boards, their slug guards, the seed marker and every
request with its +1s and enrichments, in default's own listings; the rate counters left to expire; then, with
``--apply`` once the walk ended, default's board audience rebuilt from its copied boards, a listed board with no copy
yet left out and named, ``boards_without_copy``: migration_feature_boards.py,
``AFTER_COPY``); then ``plugins`` (each plugin's settings and its enable in default:
``plugins_step``), ``design-tools`` (the design-tool tokens: ``design_tools_step``) and ``radar-exa`` (the
deployment's Radar Exa key into default's own: ``radar_exa_step``), each under one hold of the lock, default read
again under it before its first write. ``memory`` copies the company's and each person's memories,
their events, the extraction cursors and the imports' records, refusing a row default's hard delete could not find
(``memory_item``, ``EventMemories``); ``conversations`` copies each person's conversations, each owner listed in
``WS#{d}#CONVERSANTS`` first and refused unless default's member (``owners_are_members``). Each step's whole-page rule
is its ``page_guard``, run after the transforms and before the page's rows are written, in the dry run too; one
transform writes before it: with ``--apply``, ``feedback``'s copies an item's object written since the ``objects``
walk as it meets the item (``_object_ready``), so a page the guard or a later item refuses may leave such a copy
(put only if new, under default's prefix, where the hard delete and the erasure reach it).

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

``members`` (M2c) makes default's members from the deployment's groups (docs/multi-workspace.md, "The members"):
``admins`` admins, ``users`` editors, an account in both once as an admin (migration_people.py ``members_to_be``);
an account in neither group is not made a member (M1 refuses while one owns deployment rows). In order: default must
be the migration's own (none: ``no_default``, create-default first; another's: ``default_taken``); M1 must be ready;
then with ``--apply``, under the migration lock (held for the whole pass: an erasure that waits is yielded to before
it, and one that comes during it waits for it and then reaches every row it made, unless the pass stalls past the
lock's hour: see ``_add_members``), each member is added by the
members store (shared/workspace_members.py ``add_migration_member``: the audit row first, then the ``MEMBER#`` and
``USER#`` rows in one transaction checked against default still ``migrating``; actor and ``invited_by`` the
migration; no notice sent). A rerun adds only who is missing. A member already there at another role is left as it is
and the step refuses (``role_differs``) for the operator to look at. A disabled account gets its membership too (it
still cannot sign in). The report counts by outcome and role; it names no account. In M3's delta pass (7.603.00,
voc-lead's ruling B) the step then settles default to the groups under the same hold (``_settle_members``): a member
no group lists any more is removed and a role the groups changed is set, each by the user's own writes with an audit
row (shared/workspace_members.py ``remove_migration_member``, ``set_migration_role``), and named by sub in the report,
a raise to admin first and on its own; a member changed under the hold stops it (``members_changed``).

Every applied step is recorded in the deployment (``record_run``: voc-aggregates ``MIGRATION#runs`` /
``{at}#{holder}``, the step, its outcome, the counts, the operator and the release), so who ran what is traceable in
the lake, not only in the report file. ``create-default`` holds the migration lock for its one transaction; the
member pass holds it for the whole pass and the copy steps per page (``_held_for_a_page``: before each, an erasure
that waits for the lock is yielded to, and the step stops, its checkpoint kept, for a rerun).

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
    .venv/bin/python scripts/workspaces/migrate_copy.py
        {create-default,members,runs,settings,model-picks,forms,objects,feedback,objectives,category-access,briefs,
         participants,
         participant-settings,participant-asks,
         memory,conversations,
         watermarks,email-intake,email-intake-dedupe,engineering,engineering-agents,engineering-settings,
         engineering-audit,engineering-objects,projects,
         project_links,docshares,library,company-personas,radar,radar-reviews,agents,agent-runs,board,
         feature-boards,plugins,design-tools,radar-exa,memory-imports,import-processed} [--apply]
        [--prefix PREFIX]
        [--report PATH]
"""
from __future__ import annotations

import argparse
import hmac
import json
import secrets
import sys
import threading
from collections.abc import Callable, Generator, Iterable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from functools import partial
from pathlib import Path
from typing import Any, Final, Protocol

sys.path.insert(0, str(Path(__file__).resolve().parent))  # migrate_default, beside this script

import script_paths  # noqa: F401 — first: lambda/ on sys.path, so a clean checkout starts (7.605.00)

# isort: split
import migrate_default as m1  # this folder, on the path just above (it puts S0's folder there too)
import migration_agent_runs as run_rules  # this folder too: the agents' runs' checks (3g3-r1)
import migration_agents as agent_rules  # this folder too: the agents' and workflows' checks
import migration_audit_people as audit_people  # this folder too: the audit copies' people (R3A)
import migration_board as board_rules  # this folder too: the prioritization board's checks
import migration_briefs as brief_rules  # this folder too: the morning brief's keys (8.00.00)
import migration_copy as copier  # this folder too: the copy's engine (M2d)
import migration_engineering_objects as eng_objects  # this folder too: the engineering objects' rules (E2)
import migration_feature_boards as boards_rules  # this folder too: the feedback boards' checks (B5)
import migration_library as library_rules  # this folder too: the documents library's checks (P4)
import migration_links as link_rules  # this folder too: the review links' registry and checks (P3)
import migration_objects as objects  # this folder too: the object copy's engine (M2g2)
import migration_objects_gone as objects_gone  # this folder too: delta-gone's object half (7.603.00)
import migration_projects as project_rules  # this folder too: the projects' registries and checks (P1)
import migration_radar as radar_rules  # this folder too: the Radar's checks
import migration_radar_reviews as radar_review_rules  # this folder too: the Radar reviews' rules
import migration_row_objects as row_objects  # this folder too: the objects the projects' rows name (P2)
from boto3.dynamodb.conditions import Key
from botocore.exceptions import BotoCoreError, ClientError

from operator_common import projects_table_named  # scripts/, on the path script_paths puts there
from shared import gone_labels, memory_store, migration_lock
from shared.aws import is_conditional_check_failure
from shared.briefing_citations import backfill_done
from shared.company_personas import COMPANY_PERSONAS_CONTAINER
from shared.deleted_sources import DOCUMENT_SORT_KEY_PREFIXES
from shared.dynamo_paging import query_all
from shared.earliest_date import lower_watermark_request, parse_iso_date
from shared.exceptions import ConflictError, NotFoundError, ValidationError
from shared.feature_boards_audience import write_derived_row
from shared.feature_boards_store import board_key, list_boards
from shared.feedback_partitions import (
    CHANNEL_INDEX_PARTITION,
    FEEDBACK_ID_INDEX_PARTITION,
    REVIEW_DATE_INDEX_PARTITION,
    channel_partition,
    date_partition,
    feedback_id_partition,
)
from shared.feedback_rekey import REKEY_OF, REKEYED_TO, is_moved_original
from shared.memory_policy import SCOPE_COMPANY, SCOPE_PERSONAL, STATUSES
from shared.participants_settings import board_audience_key
from shared.platform_workspaces import DEFAULT_WORKSPACE_NAME, MIGRATION_ACTOR, create_default
from shared.plugin_configs import checked_configs, delete_configs, read_plugin_values
from shared.plugin_identity import is_valid_plugin_identifier
from shared.project_keys import project_pk
from shared.project_writes import PROJECT_DELETED_STATUS, is_project_tombstone, project_meta_key
from shared.prototype_pins import PIN_FORM_SK_PREFIX, is_pin_form_id, pins_pk
from shared.radar_exa_key import validate_exa_key
from shared.retention import FEEDBACK_SK_PREFIX, migration_copy_key, uri_key
from shared.retention_defaults import WINDOW_FIELDS
from shared.review_citations import CITATIONS_INDEXED, WALK_STATE_KEY, WALK_STEP_NO
from shared.review_copies import MEMORY_CITED
from shared.review_date_index import item_index_keys
from shared.review_share_audience import SHARE_PK_PREFIX, SHARE_SK
from shared.row_ids import LONG_OPAQUE_ID_RE
from shared.source_profiles import PII_ALLOW, PII_POLICIES, SOURCES_SETTINGS_KEY, workspace_profiles_problem
from shared.workspace import ROLES as WORKSPACE_ROLES
from shared.workspace import stored_role
from shared.workspace_credentials import (
    DESIGN_TOOLS_CREDENTIALS,
    DESIGN_TOOLS_TOKENS,
    MalformedCredentials,
    checked_credentials,
    delete_credentials,
    delete_design_tools,
    delete_radar_exa_key,
    read_design_tools,
    read_object_parameter,
    read_radar_exa_key,
    save_design_tools,
    save_radar_exa_key,
)
from shared.workspace_ids import DEFAULT_WORKSPACE_SLUG
from shared.workspace_members import (
    MEMBER_PREFIX,
    MIGRATION_ADDED,
    MIGRATION_CHANGED,
    MIGRATION_INCONSISTENT,
    MIGRATION_REMOVED,
    MIGRATION_ROLE_DIFFERS,
    MIGRATION_ROLE_SET,
    add_migration_member,
    listed_account,
    membership_ended_by_audit,
    my_workspaces_row_exists,
    remove_migration_member,
    set_migration_role,
)
from shared.workspace_plugin_settings import (
    DEPLOYMENT_ONLY_PLUGINS,
    MIGRATION_PLUGIN_ENABLED,
    enable_migration_plugin,
    workspace_ceiling,
)
from shared.workspace_plugin_store import SharedSecretStore, StoreClients, WorkspaceStore
from shared.ws_repo import WorkspaceScope, claim_project_id, project_claim, ws_table

CREATE_DEFAULT: Final = 'create-default'
MEMBERS: Final = 'members'
#: The roles the deployment's groups give (migration_people.py ``GROUP_ROLES``), in the report's order.
MEMBER_ROLES: Final = ('admin', 'editor')
#: The member pass's adds between two renewals of its one hold (each add an audit put, a read and a transaction, well
#: under a second): the lock's ``locked_at`` moves on long before its hour (shared/migration_lock.py ``STALE_AFTER``).
RENEW_EVERY: Final = 25
#: A copy step's row page renews its hold before a write once this long has passed since its last renewal
#: (``_paced_writes``): no call a row while the page runs at its usual pace (seconds), and a page that stalled past
#: the lock's stale hour finds a takeover at its next write.
PAGE_RENEW_PACE: Final = timedelta(minutes=5)
#: The store's writes a row page makes (``_copy_one_page``), each paced by ``_paced_writes``; its row objects renew
#: through the engine's own ``renew``, and its checkpoint after a renewal of its own.
PACED_WRITES: Final = ('lower_earliest_date', 'put_copy', 'replace_copy', 'put_registered', 'put_claim')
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
NO_DEFAULT: Final = 'no_default'
#: A step yielded the lock to an erasure of the deployment's scope that waits for it (rerun once it has run).
ERASURE_WAITING: Final = 'erasure_waiting'
#: Another run of the same copy step moved its checkpoint while this one waited between pages: this one stops.
CHECKPOINT_MOVED: Final = 'checkpoint_moved'
#: The member pass's add found default no longer the migration's ``migrating`` workspace (opened, deleted).
DEFAULT_NOT_MIGRATING: Final = 'default_not_migrating'
WOULD_ADD: Final = 'would_add'
MEMBERS_ADDED: Final = 'members_added'
#: shared/workspace_members.py ``MIGRATION_ROLE_DIFFERS``: a member already there at another role.
ROLE_DIFFERS: Final = MIGRATION_ROLE_DIFFERS


def _unwired_delete(_ws: str, move: row_objects.Move, _record: Callable[[str], None]) -> str:
    """A store with no object delete wired refuses rather than answer ``absent`` (``delete_row_copy``)."""
    raise objects.ObjectRefused(move.family, 'object_delete_not_wired')


def _unwired_head(_bucket: str, _key: str) -> Mapping[str, Any] | None:
    """A store with no HEAD wired refuses rather than answer gone (``bucket_head``)."""
    raise objects.ObjectRefused('processed', 'object_head_not_wired')


def _unwired_member() -> str:
    """A store with no member write wired refuses rather than answer done (``remove_member``, ``set_member_role``)."""
    raise NotImplementedError('member write not wired')


def _unwired_member_read() -> bool:
    """A store with no member read wired refuses rather than answer (``has_my_workspaces_row``, ``neither_group``)."""
    raise NotImplementedError('member read not wired')


class LabelReadNotWired(RuntimeError):
    """A store with one of the gone labels' reads not wired: the labels unread (``labelled_gone`` says so, by name),
    never read as nothing erased."""


def _unwired_label_read() -> Any:
    raise LabelReadNotWired('a gone label read is not wired')


def _unwired_read(_bucket: str, _key: str) -> objects.ReadBack | None:
    """A store with no object read-back wired refuses rather than answer gone (``read_back_object``)."""
    raise objects.ObjectRefused('objects', 'object_read_not_wired')


def _unwired_listing(_ws: str, _persona: str) -> list[tuple[str, str | None]]:
    """A store with no avatar listing wired refuses rather than answer none (``persona_avatar_copies``)."""
    raise objects.ObjectRefused('company_personas', 'object_delete_not_wired')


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
    #: M2c: each member to be (its account, its role), sorted; add one to default (its outcome,
    #: shared/workspace_members.py ``add_migration_member``).
    members: Callable[[], Sequence[tuple[Any, str]]] = lambda: ()
    add_member: Callable[[str, Any, str], str] = lambda _ws, _account, _role: ''
    #: M3's delta settling default's members to the groups (ruling B, 7.603.00; shared/workspace_members.py
    #: ``remove_migration_member``, ``set_migration_role``): a member no group lists removed at the role read, a role
    #: the groups changed set from the role read. Unwired, each refuses: a pass never reads one as done.
    remove_member: Callable[[str, str, str], str] = lambda _ws, _sub, _role: _unwired_member()
    set_member_role: Callable[[str, str, str, str], str] = lambda _ws, _sub, _before, _role: _unwired_member()
    #: Whether a member of default has its "my workspaces" row (shared/workspace_members.py
    #: ``my_workspaces_row_exists``): the delta's members step checks every member before any write. Unwired, it
    #: refuses.
    has_my_workspaces_row: Callable[[str, str], bool] = lambda _ws, _sub: _unwired_member_read()
    #: Whether default's newest audit row naming a member records that member's membership ended by anyone but the
    #: migration (shared/workspace_members.py ``membership_ended_by_audit``): step 7's last check takes a member
    #: default lost only so. Unwired, it refuses.
    membership_ended: Callable[[str, str, Callable[[], object]], bool] = (
        lambda _ws, _sub, _before_page: _unwired_member_read())
    #: How many of the pool's accounts are in neither group (migration_people.py ``outside``): the verify's note.
    #: Unwired, it refuses: never a silent nought.
    neither_group: Callable[[], int] = lambda: int(_unwired_member_read())
    #: Record an applied step's run in the deployment (``record_run``): True when written.
    record_run: Callable[[str, Mapping[str, Any]], bool] = lambda _holder, _report: True
    #: M2d: the migration's data key for default (``migration_key``: made on first use with ``create`` True), as
    #: plaintext bytes held in this process only.
    migration_key: Callable[[str, bool], bytes] = lambda _ws, _create: b''
    #: One Scan page of a table's whole items (the deployment's and anything else: classified here) from a cursor,
    #: and the next cursor (None at the end).
    scan_page: Callable[[str, Mapping[str, Any] | None], tuple[list[dict[str, Any]], dict[str, Any] | None]] = (
        lambda _table, _cursor: ([], None))
    #: Whether the deployment has a table (False only for one it may leave out: voc-engineering under
    #: -c engineeringAgents=false).
    has_table: Callable[[str], bool] = lambda _table: True
    #: Default's table for a copy: a conditional put (False: the key is taken) and a strongly consistent read.
    put_copy: Callable[[str, Mapping[str, Any]], bool] = lambda _table, _item: True
    read_copy: Callable[[str, Mapping[str, Any]], Mapping[str, Any] | None] = lambda _table, _item: None
    #: M3's delta pass (3h-M3-3b), named for the freeze it runs under (scripts/workspaces/migrate_cutover.py
    #: ``held_store`` sets it to the freeze row's holder): each walk keyed on that pass's own checkpoint
    #: (migration_copy.py ``walk_step``), so each freeze's delta walks again from its first page and a rerun under the
    #: same freeze resumes it, and the migration's own copy of a source changed since put again over itself
    #: (``replace_copy``). A delta walk is not yet the whole delta: a source deleted since is judged by ``delta-gone``
    #: (part 3a) and its copy removed only by part 3b, so no verify may take its ``copied`` for complete. A dry run in a delta pass counts as M2's does (every row, no ``recopied``).
    #: Empty: M2.
    delta: str = ''
    #: Default's table: ``copied`` put over ``there``, the migration's own copy read at the same key, only if that copy
    #: is still the one read (False when it is not; anything else raises).
    replace_copy: Callable[[str, Mapping[str, Any], Mapping[str, Any]], bool] = lambda _table, _copied, _there: False
    #: M3's delta, ``delta-gone`` (M3-3b part 3): one strongly consistent Scan page of default's own items in a
    #: table (its partition attribute under ``WS#{d}#``), and the next cursor; and whether a source item is still in
    #: the deployment (a strongly consistent GetItem of its keys, the table's own key attributes).
    scan_default: Callable[[str, str, Mapping[str, Any] | None], tuple[list[dict[str, Any]], dict[str, Any] | None]] = (
        lambda _table, _ws, _cursor: ([], None))
    source_exists: Callable[[str, Mapping[str, Any]], bool] = lambda _table, _keys: True
    #: ``delta-gone``'s apply (M3-3b part 3b-1): a copy deleted only while it is the migration's copy read (its
    #: ``migrated_at`` and ``migrated_from``; False when not).
    delete_copy: Callable[[str, Mapping[str, Any]], bool] = lambda _table, _copy: True
    #: Part 3b-2: whether a partition of a table holds no item (one strongly consistent Query, at most one item), and
    #: the tombstones in default's control partition (voc-workspaces): put only if new, put as it is, removed only while
    #: ``pending``, and those still ``pending``.
    partition_empty: Callable[[str, str], bool] = lambda _table, _pk: False
    put_tombstone: Callable[[Mapping[str, Any]], bool] = lambda _row: True
    save_tombstone: Callable[[Mapping[str, Any]], None] = lambda _row: None
    drop_pending_tombstone: Callable[[Mapping[str, Any]], None] = lambda _row: None
    pending_tombstones: Callable[[str], list[dict[str, Any]]] = lambda _ws: []
    #: The step's checkpoint (voc-workspaces, default's control partition): read, and written after each page with
    #: the page's digests beside it.
    checkpoint: Callable[[Mapping[str, str]], Mapping[str, Any] | None] = lambda _key: None
    #: A one-record step's records, M2's and every delta pass's (``step_records``): the plugins' and design tools'
    #: delta judges default's copy against every digest the migration recorded.
    step_records: Callable[[str, str], list[dict[str, Any]]] = lambda _ws, _sort_key: []
    #: (7.603.00) Every row of default's control partition whose sort key begins with a prefix, a Query page at a time
    #: (``records_pages``, strongly consistent): M3's verify reads a walk's digest records so.
    records: Callable[[str, str], Iterable[list[dict[str, Any]]]] = lambda _ws, _prefix: iter(())
    #: Whether an erasure of the deployment's scope is waiting for the migration lock (it was refused it lately: the
    #: lock row's mark, shared/migration_lock.py ``wanted``): a step yields to it before its next page, or before the
    #: member pass.
    erasure_waiting: Callable[[], bool] = lambda: False
    #: Renew the lock's ``locked_at`` while the holder still has it (shared/migration_lock.py ``renew``): the member
    #: pass's one hold, every ``RENEW_EVERY`` adds, so a long pass never lets its lock go stale; False when the hold
    #: was lost, and the pass stops there (``migration_lock``).
    renew_lock: Callable[[str], bool] = lambda _holder: True
    put_checkpoint: Callable[[Mapping[str, Any], Sequence[Mapping[str, Any]]], None] = lambda _row, _records: None
    #: (8.00.00, stream R3A) The ``engineering-audit`` step's people: the sub of the account whose sub or username a
    #: recorded name is, None for none (migration_audit_people.py ``cognito_person_sub``). Unwired, nobody's: a copy
    #: then names no one, never a username in a guarded audit partition.
    person_sub: Callable[[str], str | None] = lambda _name: None
    #: M2 #4: whether a sub is default's member (its ``MEMBER#`` row, strongly consistent). Unwired, no one is: a store
    #: without the check copies no conversation.
    is_member: Callable[[str, str], bool] = lambda _ws, _sub: False
    #: The plugins step: the deployment's ceiling (the workspaces API's ``ENABLED_SOURCES``), the shared secret's
    #: object, default's stored settings of a plugin (bare, its ``configs`` included; ``{}`` when none), their write
    #: (``WorkspaceStore``), and a plugin's enable in default (shared/workspace_plugin_settings.py
    #: ``enable_migration_plugin``).
    ceiling: Callable[[], Sequence[str]] = lambda: ()
    #: The ids voc-retention's erasure walks besides ``default`` (``erasure_reach``: -c migrationDefault's variable, or
    #: after M3's step 7 deploy ``ENGINEERING_WORKSPACE``): the engineering row steps run only once default's id is
    #: one, so an erasure by email reaches their copies (``ERASURE_NOT_READY``).
    erasure_reach: Callable[[], frozenset[str]] = frozenset
    #: (8.00.00, W7b) Whether voc-retention's backfill has indexed every brief written before 8.00.00
    #: (shared/briefing_citations.py ``backfill_done``): the ``briefs`` step refuses until it has
    #: (``BRIEF_CITATIONS_NOT_INDEXED``), so no brief is copied without its citation index. Unwired, it has not.
    brief_citations_indexed: Callable[[], bool] = lambda: False
    #: (8.00.00, W7b item 6) voc-retention's walk of the conversations' and memories' citation index started again
    #: (``restart_review_walk``), once the ``conversations`` or ``memory`` step copied: the index
    #: is rebuilt in default, never copied. Unwired, nothing.
    restart_review_citations: Callable[[], None] = lambda: None
    #: Every plugin this checkout has (``checkout_plugins``): the shared secret's keys are given to their plugins over
    #: these too, so a plugin the ceiling no longer names keeps its own keys.
    known_plugins: Callable[[], Sequence[str]] = lambda: ()
    shared_secret: Callable[[], Mapping[str, Any]] = dict
    default_plugin_values: Callable[[str, str], Mapping[str, Any]] = lambda _ws, _plugin: {}
    save_plugin_values: Callable[[str, str, dict[str, Any]], None] = lambda _ws, _plugin, _values: None
    #: M3's delta mirroring a plugin whose settings the deployment cleared (the "mirror" decision, 2026-12-10):
    #: default's config row deleted with its history row, then its credentials parameter.
    clear_plugin_values: Callable[[str, str, Mapping[str, Any]], None] = lambda _ws, _plugin, _held: None
    enable_plugin: Callable[[str, str], str] = lambda _ws, _plugin: ''
    #: The design-tools step: the deployment's design-tool tokens' object (its SecureString
    #: ``/[<prefix>-]voc/design/integrations`` since 8.00.00, the secret before), default's stored tokens (``{}``
    #: when none), and their write into a default that holds none (shared/workspace_credentials.py
    #: ``save_design_tools``, one put).
    design_secret: Callable[[], Mapping[str, Any]] = dict
    default_design_tools: Callable[[str], Mapping[str, Any]] = lambda _ws: {}
    save_design_tools: Callable[[str, Mapping[str, Any]], None] = lambda _ws, _tokens: None
    clear_design_tools: Callable[[str], None] = lambda _ws: None
    #: The radar-exa step: the deployment's Exa key (``RADAR_EXA_PARAMETER``'s value, decrypted; None when none is
    #: stored), default's own (shared/workspace_credentials.py ``read_radar_exa_key``: None when none,
    #: ``MalformedCredentials`` for a value that is not ``{"api_key": text}``), and its write into a default that holds
    #: none (``save_radar_exa_key``, one put under the core stack's key).
    deployment_exa_key: Callable[[], str | None] = lambda: None
    default_exa_key: Callable[[str], str | None] = lambda _ws: None
    save_default_exa_key: Callable[[str, str], None] = lambda _ws, _key: None
    clear_default_exa_key: Callable[[str], None] = lambda _ws: None
    #: M2g2: one listing page of the raw data bucket's current objects under a prefix after a key (None: its start),
    #: and the last key when more follow (migration_objects.py ``listing_page``).
    object_page: Callable[[str, str | None], tuple[list[objects.Listed], str | None]] = (
        lambda _prefix, _after: ([], None))
    #: A workspace's ``META`` ``created_at`` (strongly consistent), or None: default's is backdated (create-default).
    created_at: Callable[[str], str | None] = lambda _ws: None
    #: M2h2: the raw data bucket's name (the feedback items' ``s3_raw_uri`` names it); whether a key in it holds a
    #: current object (the object copy's copy of an item's link); and default's earliest-date watermark lowered to a
    #: day when that is earlier (shared/earliest_date.py: default's hard delete walks its days from it).
    raw_bucket_name: Callable[[], str] = lambda: ''
    object_copied: Callable[[str], bool] = lambda _key: False
    #: M2h2: a copy already in default checked against its source (migration_objects.py ``copy_matches``).
    copy_matches: Callable[[str, str, str], None] = lambda _family, _key, _copied: None
    #: The deployment's current object at a key (its size and ETag, for the object copy to read that version), or None.
    object_listed: Callable[[str], objects.Listed | None] = lambda _key: None
    lower_earliest_date: Callable[[str, str], None] = lambda _ws, _day: None
    #: M2g2: copy one listed object of a prefix into default, the hold renewed by the callable right before each write
    #: (the put, each multipart part, the completion: migration_objects.py ``copy_object``).
    copy_object: Callable[[str, str, objects.Listed, Callable[[], None]], objects.Copied] = (
        lambda _ws, _family, _listed, _renew: objects.Copied(objects.COPIED, '', ''))
    #: The projects' steps (P1): every row of one partition of a table, strongly consistent (the deployment's two
    #: registries; m1.PageCapReached past ``--max-pages``).
    query_partition: Callable[[str, str], list[dict[str, Any]]] = lambda _table, _pk: []
    #: In voc-projects, for default: a registry row's copy and its project id's claim (naming default, its time) in
    #: one transaction, each only if absent (False when cancelled); the workspace id a claim names (None: no claim;
    #: ``''``: a claim naming none); the claim alone, only if absent (False when one exists).
    put_registered: Callable[[Mapping[str, Any], str, str, str], bool] = lambda _item, _project, _ws, _at: True
    project_claim: Callable[[str], str | None] = lambda _project: None
    put_claim: Callable[[str, str, str], bool] = lambda _project, _ws, _at: True
    #: P3: a deployment row by its key in a family table (a project's ``META``), strongly consistent, or None.
    read_source: Callable[[str, Mapping[str, Any]], Mapping[str, Any] | None] = lambda _table, _key: None
    #: The row objects (P2's projects', P4's library's): one's copy into default under the migration's data key, the
    #: hold renewed by the callable before each write (its outcome and keyed digest, migration_row_objects.py
    #: ``copy_row_object``).
    copy_row_object: Callable[[str, row_objects.Move, bytes, Callable[[], None]], tuple[str, str]] = (
        lambda _ws, _move, _key, _renew: (row_objects.COPIED, ''))
    #: 3g3-c, E2: the engineering workspace bucket's name, or None when the deployment has none (it is made only with
    #: the engineering agents, absent under -c engineeringAgents=false: migrate_default.py ``blocker_bucket``).
    #: Unwired, none: the step copies nothing.
    engineering_bucket: Callable[[], str | None] = lambda: None
    #: 7.436.00: the S3 import bucket's name (M1's lookup, migrate_default.py ``bucket_names``: SetupError when absent),
    #: read when the ``import-processed`` step first needs it.
    import_bucket_name: Callable[[], str] = lambda: ''
    #: E2, on a bucket the caller names: one listing page (``object_page``'s), a listed object's bytes read whole
    #: (migration_objects.py ``read_listed``: the rules' check before a page writes), and one object's copy at its
    #: key in default with its bytes rewritten (migration_objects.py ``copy_object``'s ``target`` and ``rewrite``).
    bucket_page: Callable[[str, str, str | None], tuple[list[objects.Listed], str | None]] = (
        lambda _bucket, _prefix, _after: ([], None))
    bucket_object: Callable[[str, str, objects.Listed], bytes] = lambda _bucket, _family, _listed: b''
    #: M3's delta-gone object half (7.603.00): one object's HEAD on a bucket the caller names, None when it is gone
    #: (migration_processed_expiry.py ``head_or_none``: a processed copy's source date). Unwired, it refuses: a None
    #: would read every gone processed source's copy as gone since the listing.
    bucket_head: Callable[[str, str], Mapping[str, Any] | None] = _unwired_head
    #: M3's naming of the gone sources (7.603.00, shared/gone_labels.py): of the items named, those a deployment
    #: tombstone records erased (``erased_ids``), the whole-source erasures (``source_runs``), and default's copy's
    #: versions of a raw or Silver source key (on a bucket the caller names). Unwired, each refuses: the labels
    #: unread, every key ``gone (no tombstone)``, the report saying so and why (``objects_gone_labels``).
    gone_erased: Callable[[list[tuple[str, str]]], Mapping[Any, Any]] = lambda _labels: _unwired_label_read()
    source_erasure_runs: Callable[[], Sequence[Any]] = _unwired_label_read
    copy_versions: Callable[[str, str, str], list[dict[str, Any]]] = (
        lambda _bucket, _ws, _key: _unwired_label_read())
    #: M3's verify, the objects read back (7.603.00): one copy on a bucket the caller names read whole, streamed
    #: (migration_objects.py ``read_back_copy``), None when it is gone. Unwired, it refuses.
    read_back_object: Callable[[str, str], objects.ReadBack | None] = _unwired_read
    bucket_copy: Callable[[str, str, str, objects.Listed, Callable[[], None], str,
                           Callable[[bytes], bytes] | None], objects.Copied] = (
        lambda _bucket, _ws, _family, _listed, _renew, _target, _rewrite: objects.Copied(objects.COPIED, '', ''))
    #: M3's delta pass (M3-3b part 2): ``copy_row_object``, putting the migration's own differing copy of a row's
    #: object changed since again over itself (migration_objects.py ``copy_object``'s ``recopy``, ``If-Match`` on the
    #: copy compared). The only objects that change in place: ``raw/``, ``silver/`` and the engineering objects are
    #: append-only (lib/stacks/core-buckets.ts ``APPEND_ONLY_PREFIXES``, ``DenyWorkspaceWritesWithoutIfNoneMatch``).
    recopy_row_object: Callable[[str, row_objects.Move, bytes, Callable[[], None]], tuple[str, str]] = (
        lambda _ws, _move, _key, _renew: (row_objects.RECOPIED, ''))
    #: B5, after the feedback boards' walk: the deployment's boards as its own listing gives them
    #: (shared/feature_boards_store.py ``list_boards``, the deployment's scope: only their ids are used, each board then
    #: read by key through ``read_source``), default's board audience row (voc-participants ``WS#{d}#SETTINGS`` /
    #: ``board_audience``, strongly consistent; None: none), and that row's write (shared/feature_boards_audience.py
    #: ``write_derived_row``).
    deployment_boards: Callable[[], Sequence[Mapping[str, Any]]] = lambda: ()
    board_audience: Callable[[str], Mapping[str, Any] | None] = lambda _ws: None
    write_board_audience: Callable[[str, Mapping[str, Any]], None] = lambda _ws, _row: None
    #: M3's delta-gone apply (7.524.00): default's copy of a row object deleted for good, every version, recorded by
    #: the caller (migration_row_objects.py ``delete_row_copy``). Unwired, it refuses: never a row's delete without its
    #: objects'.
    delete_row_copy: Callable[[str, row_objects.Move, Callable[[str], None]], str] = _unwired_delete
    #: M3's delta-gone apply (7.531.00): every copy in default's folder of one persona's avatars with its owner
    #: stamp (migration_row_objects.py ``persona_avatar_copies``). Unwired, it refuses, as the delete does.
    persona_avatar_copies: Callable[[str, str], list[tuple[str, str | None]]] = _unwired_listing
    #: The object records of a family's copies (``OBJECT_DELETE_SK``) in default's control partition, by prefix.
    object_records: Callable[[str, str], list[dict[str, Any]]] = lambda _ws, _prefix: []


class DefaultReads(Protocol):
    """What ``own_default`` reads of a store: M2's ``Store`` and M3's (scripts/workspaces/migrate_cutover.py)."""

    @property
    def default_holder(self) -> Callable[[], str | None]: ...

    @property
    def meta(self) -> Callable[[str], Mapping[str, Any] | None]: ...


def own_default(store: DefaultReads) -> tuple[str | None, bool]:
    """The slug's holder, and whether it is the migration's own default (True with no holder: the slug is free)."""
    holder = store.default_holder()
    return holder, holder is None or m1.is_migrations_default(store.meta(holder))


def failed_checks(report: Mapping[str, Any]) -> list[str]:
    return [str(check.get('name')) for check in report.get('checks', []) if not check.get('passed')]


def new_holder() -> str:
    """This run's lock holder: the prefix and a random id, so two runs never share a holder (the lock lets its holder
    take it again, and a run's release would free another's)."""
    return HOLDER_PREFIX + secrets.token_hex(6)


class Reporter:
    """One step's report: its name, whether it applies, when, and M1's answer once ``dry_run`` has asked for it."""

    def __init__(self, step: str, apply: bool, now: Callable[[], datetime]) -> None:
        self.step, self.apply, self.now = step, apply, now
        self.checked: Mapping[str, Any] = {}
        self.noted: dict[str, Any] = {}

    def __call__(self, status: str, **more: Any) -> dict[str, Any]:
        # noted fields first: the report's own keys and this report's ``more`` always win over a note
        return {**self.noted, 'status': status, 'step': self.step, 'applied': self.apply,
                'checked_at': self.now().isoformat(),
                'dry_run': {'status': self.checked.get('status'), 'refused': failed_checks(self.checked)}, **more}

    def note(self, **fields: Any) -> None:
        """(7.612.00) Fields every later report of the step carries, a fault's too (``_recorded``: the record of a
        step that faulted under the lock keeps what it had read, as M3's TTL warning)."""
        self.noted.update(fields)

    def dry_run(self, run: Callable[[], Mapping[str, Any]]) -> dict[str, Any] | None:
        """M1's answer kept; the step's report when it is not ready (an error is the step's error), else None."""
        self.checked = run()
        if self.checked.get('status') == m1.ERROR:
            return self(m1.ERROR, error_code=self.checked.get('error_code'))
        if self.checked.get('status') != m1.READY:
            return self(m1.REFUSED, reason=DRY_RUN_REFUSED)
        return None


def create_default_step(store: Store, dry_run: Callable[[], Mapping[str, Any]], *, apply: bool,
                        holder: str, now: Callable[[], datetime]) -> dict[str, Any]:
    """The step's report (the module docstring's order). ``dry_run``: M1's report (M1 reads the migration's own
    default as holding the slug rightly, migrate_default.py ``is_migrations_default``)."""
    report = Reporter(CREATE_DEFAULT, apply, now)
    found, ours = own_default(store)
    if not ours:
        return report(m1.REFUSED, reason=DEFAULT_TAKEN, workspace_id=found)
    refused = report.dry_run(dry_run)
    if refused is not None:
        return refused
    if found is not None:
        return report(m1.READY, outcome=REUSED, workspace_id=found)
    first = store.first_item_time()
    if first is None:
        return report(m1.REFUSED, reason=FIRST_DAY_UNKNOWN)
    if not apply:
        return report(m1.READY, outcome=WOULD_CREATE, created_at=first)
    return _under_lock(store, holder, report, lambda: _create_under_lock(store, first, report))


def _under_lock(store: Store, holder: str, report: Callable[..., dict[str, Any]],
                work: Callable[[], dict[str, Any]]) -> dict[str, Any]:
    """``work``'s report, run holding the migration lock as ``holder`` (held elsewhere: refused, nothing run), with
    who ran it (``operator``), the run recorded in the deployment (``record_run``), a fault's too, and the lock
    released whatever happened."""
    try:
        store.take_lock(holder)
    except migration_lock.MigrationLockHeld:
        return report(m1.REFUSED, reason=MIGRATION_LOCK)
    released = False
    try:
        result = _recorded(store, holder, report, work)
    finally:
        released = _release(store, holder)
    # A release that failed hides nothing: the outcome stands, and the lock frees itself once stale.
    return result if released else {**result, 'lock_released': False}


def under_lock(store: Any, holder: str, report: Callable[..., dict[str, Any]],
               work: Callable[[], dict[str, Any]]) -> dict[str, Any]:
    """``_under_lock`` for M3's steps (scripts/workspaces/migrate_cutover.py), whose store has the same lock, operator
    and record callables: one hold of the migration lock, the run recorded, the lock released whatever happened."""
    return _under_lock(store, holder, report, work)


def _recorded(store: Store, holder: str, report: Callable[..., dict[str, Any]],
              work: Callable[[], dict[str, Any]]) -> dict[str, Any]:
    """``work``'s report with who ran it (``operator``) and the run recorded in the deployment (``record_run``), a
    fault's too (recorded as an error before the fault goes on: a step that faulted part-way may have written)."""
    operator = store.operator()
    try:
        result = {**work(), 'operator': operator}
    except Exception as error:
        store.record_run(holder, report(m1.ERROR, error_code=type(error).__name__, operator=operator))
        raise
    return {**result, 'run_recorded': store.record_run(holder, result)}


def _dry_run(report: Callable[..., dict[str, Any]], found: str, count: Callable[[], dict[str, Any] | None],
             stops: tuple[type[Exception], ...], fields: Callable[[Any], dict[str, Any]],
             shown: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """A copy step's dry run: ``count()``'s families, ready; refused by ``fields(stopped)`` when it meets one of
    ``stops`` (what --apply would stop on, named as it would), or ``PAGE_CAP`` when its walk did not end within
    --max-pages (never a part count). Writes nothing."""
    try:
        counted = count()
    except stops as stopped:
        return report(m1.REFUSED, **fields(stopped), workspace_id=found)
    if counted is None:
        return report(m1.REFUSED, reason=PAGE_CAP, workspace_id=found)
    return report(m1.READY, outcome=WOULD_COPY, workspace_id=found, families=counted, **(shown or {}))


class PageLockHeld(Exception):
    """A copy step stops before its next page, or the member pass before it starts or at a renewal that finds its hold
    lost: another holder has the migration lock, or an erasure of the deployment's scope waits for it (``reason``, a
    fixed code). The step stops there, a copy step's checkpoint kept, and a rerun resumes (the member pass adds whoever
    is still missing)."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


@dataclass
class LockState:
    """What a step's page holds told its report: whether every release of the lock succeeded."""

    released: bool = True

    def shown(self) -> dict[str, bool]:
        return {} if self.released else {'lock_released': False}


def _held_for_a_page(store: Store, holder: str, work: Callable[[], Any], state: LockState) -> Any:
    """``work`` run holding the migration lock as ``holder`` for one page (or the whole member pass), then released
    (shared/migration_lock.py: M2 holds it while it copies a page). Before the take, an erasure that waits for the
    lock is yielded to (``erasure_waiting``: it retries only every 30 seconds, so it would seldom find the gap
    between two pages free): PageLockHeld(``erasure_waiting``), as when another holder has it
    (``migration_lock``). A failed release is kept in ``state`` for the report, the work's outcome standing (the
    lock frees itself once stale)."""
    if store.erasure_waiting():
        raise PageLockHeld(ERASURE_WAITING)
    try:
        store.take_lock(holder)
    except migration_lock.MigrationLockHeld as held:
        raise PageLockHeld(MIGRATION_LOCK) from held
    try:
        return work()
    finally:
        if not _release(store, holder):
            state.released = False


def _apply_stop(stopped: Exception) -> dict[str, Any]:
    """The delta-gone apply's stop as its report names it: a gone pin form's pins copied since the walk judged it
    (``delta_gone_pins_kept``), a gone library item's passage standing in the deployment (``delta_gone_chunks_kept``),
    a gone row no route deletes as it stands now, or of a project whose delete is under way (``delta_source_gone``,
    ``delta_project_deleting``, its family named: ``NotARoute``),
    an item's passages past the step's page cap, nothing of the item deleted yet (``page_cap``), or an object copy's
    delete refused or found changed (by the object engine's names)."""
    if isinstance(stopped, PinsKept):
        return {'reason': DELTA_GONE_PINS_KEPT}
    if isinstance(stopped, ChunksKept):
        return {'reason': DELTA_GONE_CHUNKS_KEPT}
    if isinstance(stopped, NotARoute):
        return {'reason': stopped.reason, 'family': stopped.family}
    if isinstance(stopped, m1.PageCapReached):
        return {'reason': PAGE_CAP}
    return _object_stop(stopped)


def _page_stop(report: Callable[..., dict[str, Any]], ws: str, pages: int,
               lock: LockState) -> Callable[..., dict[str, Any]]:
    """A page loop's stop: its step's report of ``status`` for ``ws`` at ``pages`` (the pages done when the page
    began), with the lock's state as shown, and the stop's own fields."""

    def stop(status: str, *, pages: int = pages, **fields: Any) -> dict[str, Any]:
        return report(status, workspace_id=ws, pages=pages, **fields, **lock.shown())

    return stop


def _held_or_stopped(store: Store, holder: str, work: Callable[[], Any], state: LockState,
                     stop: Callable[..., dict[str, Any]],
                     differs: Callable[[str], dict[str, Any]] | None = None) -> dict[str, Any] | None:
    """``work`` under one hold (``_held_for_a_page``); None when it ran to its end, else the step's report through
    ``stop`` (which adds what was done so far): the lock yielded or held (its reason); default no longer the
    migration's ``migrating`` workspace (``default_not_migrating``); an AWS fault, a throttle or a conflict (the step's
    error, by its code); a family default holds otherwise (``differs``, for a step that compares; else it goes up); in
    the delta-gone apply, a gone pin form whose pins hold rows now (``delta_gone_pins_kept``), a gone library
    item whose passages stand (``delta_gone_chunks_kept``), and an object copy's delete refused or found changed (by
    the object engine's names)."""
    try:
        _held_for_a_page(store, holder, work, state)
    except PageLockHeld as yielded:  # an erasure waits, the lock is held, or the hold was lost: a rerun does the rest
        return stop(m1.REFUSED, reason=yielded.reason)
    except copier.FamilyDiffers as found:
        if differs is None:
            raise
        return differs(found.family)
    except _APPLY_STOPS as stopped:  # the delta-gone apply's own stops, each by name (``_apply_stop``)
        return stop(m1.REFUSED, **_apply_stop(stopped))
    except NotFoundError:  # default stopped being the migration's migrating workspace
        return stop(m1.REFUSED, reason=DEFAULT_NOT_MIGRATING)
    except (ClientError, BotoCoreError) as error:
        return stop(m1.ERROR, error_code=m1.s0.error_code(error))
    return None


#: Each applied step's record in voc-aggregates (D4: who ran a migration step, with which release, and what it did,
#: traceable in the deployment, not only in the operator's report file): ``MIGRATION#runs`` / ``{at}#{holder}``. The
#: deployment's own row (migration_families.py places it, kept): no workspace's export reaches it, so the operator's
#: account and role stay out of default's rows and exports. No ``ttl``: it is the migration's audit trail.
MIGRATION_RUNS_PARTITION: Final = 'MIGRATION#runs'
#: The feedback boards' rebuild's report field (``_rebuild_board_audience``): the deployment's listed boards default
#: holds no copy of yet, left out of the row (their ids, which name no person), in the run record too.
BOARDS_WITHOUT_COPY: Final = 'boards_without_copy'
#: The report's fields the record keeps: what the step did, never a person's data (the counts hold none).
RUN_FIELDS: Final = ('step', 'status', 'outcome', 'reason', 'error_code', 'workspace_id', 'created_at', 'members',
                     'families', 'family', 'pages', 'left_behind', 'objects_copied', 'operator', 'plugins', 'enabled',
                     'tokens', 'copied', 'gone', 'read', 'expired', 'deleted', 'waiting', 'board_audience',
                     'objects_deleted', 'judged', BOARDS_WITHOUT_COPY,
                     # delta-gone's object half (7.603.00): its counts by family, never a key (the walk's records)
                     'objects_gone', 'objects_expired', 'gone_to_apply')


def run_record(holder: str, report: Mapping[str, Any], release: str, at: str,
               fields: Iterable[str] = RUN_FIELDS) -> dict[str, Any]:
    """The run's row: its key, the release the step ran from, and ``fields`` (M2's ``RUN_FIELDS``; M3's its own) as
    the report has them."""
    kept = {name: report[name] for name in fields if report.get(name) is not None}
    return {'pk': MIGRATION_RUNS_PARTITION, 'sk': f'{at}#{holder}', 'holder': holder, 'release': release, 'at': at,
            **kept}


def record_run(table: Any, holder: str, report: Mapping[str, Any], release: str, at: str,
               fields: Iterable[str] = RUN_FIELDS) -> bool:
    """Put the run's row (on a new key only); False, said on stderr, when it could not be written: the step's outcome
    stands (its writes are made) and the report says the record is missing (``run_recorded: false``)."""
    try:
        table.put_item(Item=run_record(holder, report, release, at, fields),
                       ConditionExpression='attribute_not_exists(pk)')
    except (ClientError, BotoCoreError) as error:
        print(f'the run could not be recorded in the deployment ({m1.s0.error_code(error)}): keep this report',
              file=sys.stderr)
        return False
    return True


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
    return report(m1.READY, outcome=CREATED, workspace_id=made, created_at=first)


def _own_default_ready(store: Store, report: Reporter, dry_run: Callable[[], Mapping[str, Any]]
                       ) -> str | dict[str, Any]:
    """A step's opening checks after create-default: the migration's own default's id, else the refusal's report (no
    default, or another holder's), then M1's dry run, whose refusal stops the step too."""
    found, ours = own_default(store)
    if found is None:
        return report(m1.REFUSED, reason=NO_DEFAULT)
    if not ours:
        return report(m1.REFUSED, reason=DEFAULT_TAKEN, workspace_id=found)
    refused = report.dry_run(dry_run)
    return found if refused is None else refused


class DefaultNotMigrating(NotFoundError):
    """Default is no longer the migration's ``migrating`` workspace (``_still_migrating``). A NotFoundError, so
    ``_held_or_stopped`` names it as before (it reads every NotFoundError so: the delta-gone walks, the member pass,
    the plugins and the credentials); the row and object walks catch this one alone, so there a missing item never
    reads as it."""


def _still_migrating(store: Store, ws: str) -> None:
    """Under the lock, before each hold's first read or write (each page of a walk; the plugins' and credentials'
    one hold; the member pass checks ``META`` in each add's own transaction instead): default's ``META`` read again,
    DefaultNotMigrating when it is no longer the migration's ``migrating`` workspace (opened or deleted since the
    opening checks or the last page), so nothing more is written."""
    if not m1.is_migrations_default(store.meta(ws)):
        raise DefaultNotMigrating(DEFAULT_NOT_MIGRATING)


def members_step(store: Store, dry_run: Callable[[], Mapping[str, Any]], *, apply: bool, holder: str,
                 now: Callable[[], datetime]) -> dict[str, Any]:
    """M2c, ``members`` (the module docstring): default's members from the deployment's groups, counted by outcome and
    role (never a sub or an address)."""
    report = Reporter(MEMBERS, apply, now)
    found = _own_default_ready(store, report, dry_run)
    if not isinstance(found, str):
        return found
    members = store.members()
    if not apply:
        # Every member to be, whether or not a run already added them: a dry run reads no membership.
        return report(m1.READY, outcome=WOULD_ADD, workspace_id=found,
                      members={'to_be': _by_role(role for _account, role in members)})
    # The lock is taken once inside the pass, for the whole pass (_add_members: never between two adds).
    return _recorded(store, holder, report, lambda: _add_members(store, found, members, holder, report))


def _by_role(roles: Iterable[str]) -> dict[str, int]:
    counts: dict[str, int] = dict.fromkeys(MEMBER_ROLES, 0)
    for role in roles:
        counts[role] = counts.get(role, 0) + 1
    return counts


def _add_members(store: Store, ws: str, members: Sequence[tuple[Any, str]], holder: str,
                 report: Callable[..., dict[str, Any]]) -> dict[str, Any]:
    """Each member added in turn (a rerun adds only who is missing), the whole pass under ONE hold of the migration
    lock (an erasure that waits for it is yielded to before the pass, never between two adds); refused when a member
    already holds another role (left as it is: the operator's call, the design's "The members").

    One hold, not one per batch: a member's row copies their address from the user directory, so an erasure by
    email that ran between two batches would leave a later batch's copy of the erased address in default after it
    ended. Held throughout, the erasure waits for the pass and then de-identifies every row it made. The hold is
    renewed every ``RENEW_EVERY`` adds and once more after the last, so a long pass never lets its lock go stale (an
    hour unrenewed), and a renewal that finds the hold lost (a pass stalled past the hour, its lock taken over) stops
    the pass there, refused (``migration_lock``): a takeover is always seen, never reported as ``members_added``.
    What the hold cannot cover is the stall itself: up to ``RENEW_EVERY`` adds made after the takeover and before the
    renewal that sees it (the lock's stale rule, as for every holder)."""
    outcomes: dict[str, list[str]] = {}
    settled = Settled()
    lock = LockState()

    def add_all() -> None:
        if store.delta and _unreadable_member(store, ws):   # before any write, the adds included
            settled.inconsistent = True
            return
        for done, (account, role) in enumerate(members, start=1):
            outcome = store.add_member(ws, account, role)
            outcomes.setdefault(outcome, []).append(role)
            if store.delta and outcome == MIGRATION_ADDED and role == m1.people.ROLE_ADMIN:
                settled.raised.append(str(account.sub))   # a new admin since M2: named as a raise is
            if (done % RENEW_EVERY == 0 or done == len(members)) and not store.renew_lock(holder):
                # The hold was lost (gone stale and taken over while the pass stalled): stop, refused, at once.
                raise PageLockHeld(MIGRATION_LOCK)
        # M3's delta (ruling B): default settled to the groups, under the same hold; never after an add found
        # membership rows that disagree (the step refuses it, nothing more written)
        if store.delta and MIGRATION_INCONSISTENT not in outcomes:
            _settle_members(store, ws, members, holder, settled)

    def stop(status: str, **more: Any) -> dict[str, Any]:
        counts = _counts(outcomes)
        if store.delta:
            counts = {name: value for name, value in counts.items() if name != MIGRATION_ROLE_DIFFERS}
        return report(status, members={**counts, **settled.counts()}, workspace_id=ws, **settled.named(), **more,
                      **lock.shown())

    if store.delta and not any(role == m1.people.ROLE_ADMIN and getattr(account, 'enabled', False)
                               for account, role in members):
        # the members it settles from name no enabled admin (the groups changed since M1's answer): settled, default
        # would open with no admin who can sign in
        return stop(m1.REFUSED, reason=MEMBERS_NO_ADMIN)
    stopped = _held_or_stopped(store, holder, add_all, lock, stop)
    if stopped is not None:
        return stopped
    refusal = _members_refusal(outcomes, settled, delta=bool(store.delta))
    return stop(m1.REFUSED, reason=refusal) if refusal else stop(m1.READY, outcome=MEMBERS_ADDED)


def _members_refusal(outcomes: Mapping[str, Any], settled: Settled, *, delta: bool) -> str | None:
    """The member pass's refusal after it ran, or None: rows the settling found disagree, a member changed under the
    hold, then the adds' own (in the delta, a role that differs was set to the groups' by the settling: only M2 leaves
    it to the operator)."""
    if settled.inconsistent:
        return MIGRATION_INCONSISTENT
    if settled.changed:
        return MEMBERS_CHANGED
    for refusal in ((MIGRATION_INCONSISTENT,) if delta else (ROLE_DIFFERS, MIGRATION_INCONSISTENT)):
        if refusal in outcomes:
            return refusal
    return None


#: M3's delta settling default's members (ruling B): a member the pass read was no longer as read when written (gone,
#: or at another role, under the hold: nothing but the migration writes a ``migrating`` default), stopped by name.
MEMBERS_CHANGED: Final = 'members_changed'
#: The groups name no enabled admin to be (changed since M1's answer, which holds the same rule): settled, default
#: would open with no admin who can sign in, so the delta's members step refuses before it writes anything.
MEMBERS_NO_ADMIN: Final = 'members_no_admin'


@dataclass
class Settled:
    """What M3's delta did to default's members to follow the groups (ruling B), each named by sub: every new admin,
    raised or added since M2 (listed first and on its own: the owner sees every new admin before default opens),
    removed (no group lists them), other roles set (from and to); whether a member changed under the hold
    (``MEMBERS_CHANGED``), and whether membership rows disagree (``MIGRATION_INCONSISTENT``)."""

    raised: list[str] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)
    roles: list[dict[str, str]] = field(default_factory=list)
    changed: bool = False
    inconsistent: bool = False

    def counts(self) -> dict[str, int]:
        return {**({'raised_to_admin': len(self.raised)} if self.raised else {}),
                **({'removed': len(self.removed)} if self.removed else {}),
                **({'role_set': len(self.roles)} if self.roles else {})}

    def named(self) -> dict[str, Any]:
        """The report's names, the raises to admin first."""
        return {**({'members_raised_to_admin': list(self.raised)} if self.raised else {}),
                **({'members_removed': list(self.removed)} if self.removed else {}),
                **({'members_roles_set': list(self.roles)} if self.roles else {})}


def _default_members(store: Store, ws: str) -> dict[str, str]:
    """Default's members by sub, each its ``MEMBER#`` row's role (``''`` for none), a page at a time, strongly
    consistent."""
    return {str(row['sk']).removeprefix(MEMBER_PREFIX): str(row.get('role', ''))
            for page in store.records(ws, MEMBER_PREFIX) for row in page}


def _unreadable_member(store: Store, ws: str) -> bool:
    """Whether a ``MEMBER#`` row of default holds no role a workspace knows, or has no "my workspaces" row (never
    guessed: an inconsistency), read before any write of the pass."""
    return any(role not in WORKSPACE_ROLES or not store.has_my_workspaces_row(ws, sub)
               for sub, role in _default_members(store, ws).items())


def _settle_members(store: Store, ws: str, members: Sequence[tuple[Any, str]], holder: str, settled: Settled) -> None:
    """Default's members (its ``MEMBER#`` rows, a page at a time, strongly consistent) settled to the groups' members
    to be (``members``: an account in both groups once, as an admin): one no group lists removed, one whose groups
    give another role set to it, each by the user's own writes (shared/workspace_members.py, with an audit row), the
    hold renewed every ``RENEW_EVERY`` writes and after the last. Nothing outside default's ``MEMBER#`` and ``USER#``
    rows is written; a member no longer as read stops the pass (``settled.changed``)."""
    expected = {str(account.sub): role for account, role in members}
    held = _default_members(store, ws)   # read again after the adds (judged readable before them)
    writes = 0
    for sub, role in sorted(held.items()):
        want = expected.get(sub)
        if want == role:
            continue
        if want is None:
            outcome = store.remove_member(ws, sub, role)
            if outcome == MIGRATION_REMOVED:
                settled.removed.append(sub)
        else:
            outcome = store.set_member_role(ws, sub, role, want)
            if outcome == MIGRATION_ROLE_SET:
                (settled.raised.append(sub) if want == m1.people.ROLE_ADMIN
                 else settled.roles.append({'sub': sub, 'from': role, 'to': want}))
        if outcome == MIGRATION_INCONSISTENT:
            settled.inconsistent = True
            return
        if outcome == MIGRATION_CHANGED:
            settled.changed = True
            return
        writes += 1
        if writes % RENEW_EVERY == 0 and not store.renew_lock(holder):
            raise PageLockHeld(MIGRATION_LOCK)
    if writes and not store.renew_lock(holder):
        raise PageLockHeld(MIGRATION_LOCK)


def _counts(outcomes: Mapping[str, Iterable[str]]) -> dict[str, dict[str, int]]:
    return {outcome: _by_role(roles) for outcome, roles in sorted(outcomes.items())}


# ── M2, plugins and watermarks part 2: the plugins step ─────────────────────

PLUGINS: Final = 'plugins'
WOULD_MIGRATE_PLUGINS: Final = 'would_migrate_plugins'
PLUGINS_MIGRATED: Final = 'plugins_migrated'
#: Default already holds a plugin's settings that are not the deployment's: left as they are, the step stops.
PLUGIN_DIFFERS: Final = 'plugin_differs'
#: A plugin's settings a workspace cannot hold (its credentials over 4096 bytes, its list over the list limit).
PLUGIN_SETTINGS_REFUSED: Final = 'plugin_settings_refused'
#: The deployment's ceiling names something that is no plugin id: nothing is written.
CEILING_MALFORMED: Final = 'ceiling_malformed'
#: The step's record of each plugin's keyed digest (default's control partition, beside the copy steps' checkpoints).
PLUGINS_RECORD_SK: Final = f'{copier.CHECKPOINT_PREFIX}plugins'


def plugin_namespaces(secret: Mapping[str, Any], plugins: Iterable[str]) -> dict[str, dict[str, Any]]:
    """The shared secret's ``<plugin>_<key>`` values of each of ``plugins``, bare (``{key: value}``), each key given
    to the longest plugin id it starts with (so ``app_reviews_ios_x`` is never ``app_reviews``'s). An empty value is
    no setting (CDK seeds every plugin's declared keys as ``""``: lib/plugin-loader.ts ``aggregateSecrets``), so it
    is left out, and so is a plugin with no setting and every key of no plugin (the deployment's own)."""
    ids = sorted(set(plugins), key=len, reverse=True)
    found: dict[str, dict[str, Any]] = {}
    for name, value in secret.items():
        plugin = next((p for p in ids if name.startswith(f'{p}_') and len(name) > len(p) + 1), None)
        if plugin is not None and value not in ('', None):
            found.setdefault(plugin, {})[name[len(plugin) + 1:]] = value
    return found


def _resumable(there: Mapping[str, Any], values: Mapping[str, Any]) -> bool:
    """Whether default's settings of a plugin are part of the deployment's (every key there holds the deployment's
    value): this step's own write cut short (``WorkspaceStore.write`` saves the list, then the credentials), so the
    rest is written. Any key holding anything else is not this step's."""
    return all(key in values and values[key] == value for key, value in there.items())


def _refused_settings(plugin: str, values: Mapping[str, Any]) -> bool:
    """Whether a workspace refuses ``values`` (shared/workspace_credentials.py ``checked_credentials``,
    shared/plugin_configs.py ``checked_configs``), checked before anything is written."""
    try:
        checked_credentials(plugin, {key: value for key, value in values.items() if key != 'configs'})
        if 'configs' in values:
            checked_configs(plugin, values['configs'])
    except (ValidationError, ValueError, TypeError):
        return True
    return False


#: M3's delta (``Store.delta``): one key of a plugin's settings, or one design token, the migration copied that the
#: deployment no longer holds, the rest kept: kept, the step stops by name before any write (as the "mirror" decision of
#: 2026-12-10 keeps it for a plugin key). A plugin's whole settings, all the design tools' tokens and the Radar Exa key
#: the deployment cleared are deleted instead, while default's copy is the migration's own.
PLUGIN_SETTINGS_GONE: Final = 'plugin_settings_gone'
DESIGN_TOOLS_GONE: Final = 'design_tools_gone'


def record_key(ws: str, sort_key: str, delta: str) -> dict[str, str]:
    """A one-record step's record (the plugins', the design tools', the Radar Exa key's): M2's, or in M3's delta pass
    that pass's own (``walk_step``), so M2's stays as it was and each freeze's delta writes its own."""
    return {'pk': f'WS#{ws}', 'sk': copier.walk_step(sort_key, delta)}


def records_pages(workspaces: Any, ws: str, prefix: str) -> Iterator[list[dict[str, Any]]]:
    """(7.603.00) ``records_beginning``'s rows a Query page at a time (M3's verify folds each page into its tally and
    renews its hold between them, so no step's records are held whole)."""
    start: Mapping[str, Any] | None = None
    while True:
        response = workspaces.query(KeyConditionExpression=Key('pk').eq(f'WS#{ws}') & Key('sk').begins_with(prefix),
                                    ConsistentRead=True, **({'ExclusiveStartKey': dict(start)} if start else {}))
        yield list(response.get('Items', []))
        start = response.get('LastEvaluatedKey')
        if not start:
            return


def records_beginning(workspaces: Any, ws: str, prefix: str) -> list[dict[str, Any]]:
    """Every row of default's control partition whose sort key begins with ``prefix``, strongly consistent, every
    page."""
    return query_all(workspaces, {'KeyConditionExpression': Key('pk').eq(f'WS#{ws}') & Key('sk').begins_with(prefix),
                                  'ConsistentRead': True})


def step_records(workspaces: Any, ws: str, sort_key: str) -> list[dict[str, Any]]:
    """A one-record step's records in default's control partition (strongly consistent, every page): M2's
    (``sort_key``) and every M3 delta pass's (``walk_step``'s ``{sort_key}#delta#{pass}``), done or not."""
    rows = query_all(workspaces, {
        'KeyConditionExpression': '#pk = :pk AND begins_with(#sk, :sk)',
        'ExpressionAttributeNames': {'#pk': 'pk', '#sk': 'sk'},
        'ExpressionAttributeValues': {':pk': f'WS#{ws}', ':sk': sort_key},
        'ConsistentRead': True})
    return [row for row in rows if row['sk'] == sort_key or str(row['sk']).startswith(f'{sort_key}{copier.DELTA_MARK}')]


def _step_rows(store: Store, ws: str, sort_key: str) -> list[dict[str, Any]]:
    """In M3's delta, a one-record step's records (``step_records``); outside it none: M2's step judges default's copy
    by its values alone."""
    return store.step_records(ws, sort_key) if store.delta else []


def migration_digests(rows: Sequence[Mapping[str, Any]], *, single: str | None) -> dict[str, frozenset[str]]:
    """Every keyed digest the migration recorded writing to default, by family (a plugin; the design tools,
    ``DESIGN_TOOLS``; the Radar Exa key, ``RADAR_EXA``), from a step's records (``_step_rows``): M2's and every delta
    pass's, done or not, so a later freeze knows an earlier freeze's puts (each pass records what it will put,
    ``targets``, before it puts it, and keeps what an earlier attempt of the same pass named, ``put_before``). A
    one-digest record's ``digest`` is ``single``'s, the family of the step the rows are of, which every call names: None
    for a step with no one-digest record (the plugins'), where one is a ``ValueError``, never filed under a family."""
    found: dict[str, set[str]] = {}
    for row in rows:
        for name in ('digests', 'targets'):
            for family, digest in (row.get(name) or {}).items():
                found.setdefault(str(family), set()).add(str(digest))
        for family, digests in (row.get(PUT_BEFORE) or {}).items():
            found.setdefault(str(family), set()).update(str(digest) for digest in digests)
        _add_one_digest(found, row, single)  # a one-record step's record (the design tools', the Radar Exa key's)
    return {family: frozenset(digests) for family, digests in found.items()}


def _add_one_digest(found: dict[str, set[str]], row: Mapping[str, Any], single: str | None) -> None:
    """A one-digest record's ``digest`` added under ``single``, the family the caller names; a ``ValueError``
    where it names none (a step with no one-digest record, the plugins')."""
    if row.get('digest'):
        if single is None:
            raise ValueError('a one-digest record in a step that names no family for it')
        found.setdefault(single, set()).add(str(row['digest']))


#: A delta pass's record (the plugins'; ``_copy_credential``'s, the design tools' and the Radar Exa key's): every whole
#: keyed digest an earlier attempt of the same pass named (its ``targets``, its ``digests`` or ``digest``, and its own
#: ``put_before``), by family, kept by each new write of the record. A rerun of a pass (the same freeze, after a stop)
#: records what it will put anew; without this, a put of the first attempt that the rerun then failed to replace would
#: be forgotten, and default holding it would read as another writer's copy (``is_ours``). A plugin's per-key digests
#: need nothing more: each attempt records what default held before its puts (``prior``).
PUT_BEFORE: Final = 'put_before'


def put_before(row: Mapping[str, Any], *, single: str | None) -> dict[str, list[str]]:
    """Every whole digest this pass's record ``row`` (as read before its new write) names, by family
    (``PUT_BEFORE``): its ``targets``, its ``digests`` (the plugins' done record) and its earlier ``put_before``; a
    credential's one-digest ``digest`` is ``single``'s, the credential's family, which every call names (None for the
    plugins', where a one-digest record is a ``ValueError``, as in ``migration_digests``)."""
    found: dict[str, set[str]] = {str(family): {str(digest) for digest in digests}
                                  for family, digests in (row.get(PUT_BEFORE) or {}).items()}
    for name in ('targets', 'digests'):
        for family, digest in (row.get(name) or {}).items():
            found.setdefault(str(family), set()).add(str(digest))
    _add_one_digest(found, row, single)
    return {family: sorted(digests) for family, digests in sorted(found.items())}


def is_ours(key: bytes, there: Mapping[str, Any], recorded: frozenset[str]) -> bool:
    """Whether default's ``there`` is one of the migration's own writes: its keyed digest under the migration's key is
    one the migration recorded (docs/multi-workspace.md, "whose item it is"; nothing else writes a ``migrating``
    default). No key yet (``b''``, none made): nothing is."""
    if not key:
        return False
    digest = copier.keyed_digest(key, copier.canonical(there))
    return any(hmac.compare_digest(digest, mine) for mine in recorded)


def key_digests(key: bytes, values: Mapping[str, Any]) -> dict[str, str]:
    """Each key's keyed digest (a pass's ``prior``: what default held before its put again, no value)."""
    return {name: copier.keyed_digest(key, copier.canonical({name: value})) for name, value in values.items()}


def migration_key_digests(rows: Sequence[Mapping[str, Any]]) -> dict[str, frozenset[str]]:
    """Each plugin's per-key keyed digests a delta pass recorded (``prior``: what default held before its put again;
    ``key_targets``: what it put), from every pass's record: a put again cut short in any pass is known to every later
    one."""
    found: dict[str, set[str]] = {}
    for row in rows:
        for name in ('prior', 'key_targets'):
            for plugin, digests in (row.get(name) or {}).items():
                found.setdefault(str(plugin), set()).update(str(digest) for digest in dict(digests).values())
    return {plugin: frozenset(digests) for plugin, digests in found.items()}


def _cut_short(key: bytes, there: Mapping[str, Any], values: Mapping[str, Any], known: frozenset[str]) -> bool:
    """Whether default's ``there`` is a put again of the migration's cut short (``WorkspaceStore.write`` saves the
    list, then the credentials): something there, every key holding the deployment's value or one a pass recorded
    (``known``, ``migration_key_digests``), and no key the deployment's lack."""
    if not (key and there and known) or not set(there) <= set(values):
        return False
    held = key_digests(key, there)
    return all(values[name] == value or any(hmac.compare_digest(held[name], mine) for mine in known)
               for name, value in there.items())


SETTINGS_COPIED: Final = 'copied'
SETTINGS_PUT_AGAIN: Final = 'recopied'


def _cleared_key_digests(rows: Sequence[Mapping[str, Any]]) -> dict[str, set[str]]:
    """Every key digest any pass recorded clearing, by plugin (``CLEARED_KEYS``), the passes' together: a clear cut
    short between its two deletes is finished, never refused, and only while each key left holds a value one of them
    recorded (never by the plugin's name alone)."""
    found: dict[str, set[str]] = {}
    for row in rows:
        for name, digests in (row.get(CLEARED_KEYS) or {}).items():
            found.setdefault(str(name), set()).update(str(digest) for digest in dict(digests).values())
    return found


def _plan_clear(plan: _PluginPlan, key: bytes, plugin: str, there: Mapping[str, Any], ours: bool, *,
                kept: bool) -> None:
    """A plugin the deployment no longer holds settings of in its ceiling: nothing to do once default holds none;
    deleted while default's is the migration's own (``ours``, or what is left of a recorded clear), with its digests and
    what default holds noted for the record and the delete; another writer's value is ``FamilyDiffers``. One whose
    keys the shared secret still holds (``kept``: out of the ceiling or of the checkout, the source turned off, not its
    credentials cleared) is never deleted: ``_SettingsGone``, the step's named stop, as before the mirror."""
    if not there:
        return
    if not (key and ours):
        raise copier.FamilyDiffers(plugin)
    if kept:
        raise _SettingsGone(plugin)
    plan.clear[plugin] = copier.keyed_digest(key, copier.canonical(there))
    plan.clear_keys[plugin] = {**plan.clear_keys.get(plugin, {}), **key_digests(key, there)}
    plan.clear_held[plugin] = dict(there)


def _left_of_a_clear(key: bytes, there: Mapping[str, Any], recorded: set[str]) -> bool:
    """Whether default's ``there`` is what is left of a clear a pass recorded (its list deleted, its credentials' delete
    not yet): every key it holds has a digest a pass named (``CLEARED_KEYS``, every pass's together: each value one
    the migration recorded clearing). Another writer's value, or any key more, is never: it stops as
    ``plugin_differs``."""
    if not (key and there and recorded):
        return False
    return all(any(hmac.compare_digest(digest, mine) for mine in recorded)
               for digest in key_digests(key, there).values())


#: M3's delta (the "mirror" decision, 2026-12-10): a plugin whose whole settings the deployment cleared, deleted from
#: default while default's copy is the migration's own, or what is left of a clear a pass recorded (each key it holds
#: one the pass's record named, ``CLEARED_KEYS``); a pass's record names each, by the keyed digest of what default held
#: and of each of its keys, before the delete (``CLEARED``).
SETTINGS_CLEARED: Final = 'cleared'
CLEARED: Final = 'cleared'
CLEARED_KEYS: Final = 'cleared_keys'


@dataclass
class _PluginPlan:
    """Every plugin's verdict, made before any write: what to put (``copied``: nothing or part there; ``recopied``:
    the migration's own copy, the deployment's changed since), how many are ``already``, and what this pass's record
    holds and gains: ``prior`` (each plugin's keys' digests before its put again) and ``targets`` (what it puts)."""

    put: dict[str, str] = field(default_factory=dict)
    already: int = 0
    prior: dict[str, dict[str, str]] = field(default_factory=dict)
    targets: dict[str, str] = field(default_factory=dict)
    key_targets: dict[str, dict[str, str]] = field(default_factory=dict)
    #: Every whole digest this pass's record already named (``PUT_BEFORE``): kept by both its writes.
    put_before: dict[str, list[str]] = field(default_factory=dict)
    #: The plugins to delete from default (``SETTINGS_CLEARED``), each by the keyed digest of what default holds, and
    #: what this pass's record already named clearing (kept by both its writes).
    clear: dict[str, str] = field(default_factory=dict)
    cleared_before: dict[str, str] = field(default_factory=dict)
    #: Each cleared plugin's keys' digests (``CLEARED_KEYS``), and what default held, as judged (the delete checks it).
    clear_keys: dict[str, dict[str, str]] = field(default_factory=dict)
    clear_held: dict[str, dict[str, Any]] = field(default_factory=dict)


def _judge_plugins(store: Store, ws: str, settings: Mapping[str, Mapping[str, Any]], *,
                   secret_names: frozenset[str]) -> _PluginPlan:
    """Each plugin the deployment holds settings of, or the migration recorded, judged before anything is written (the
    apply, and in M3's delta its dry run): the same as default's, ``already``; default's the migration's own
    (``is_ours``, or what is left of a clear a pass recorded, ``_left_of_a_clear``, the deployment's re-added since)
    or this pass's put cut short (``_cut_short``), put again, unless default holds a key the deployment's lack
    (``_SettingsGone``: one put writes the deployment's keys, so the key would stay; the delta deletes no single key);
    nothing or part there (``_resumable``), copied; anything else ``FamilyDiffers``. A plugin recorded but no longer
    the deployment's (its whole settings cleared): deleted from default (``clear``, the "mirror" decision, 2026-12-10)
    while default still holds the migration's own (as above), ``FamilyDiffers`` while it holds another, nothing to do
    once default holds none; one whose keys the shared secret still holds (``secret_names``, its non-empty names: out
    of the ceiling or of the checkout) stops by name (``_SettingsGone``), never deleted. A recorded name that is no
    plugin id stops it too (``FamilyDiffers``), never read as a path, and so does a one-digest record among its records
    (``digest``, the credentials' shape, which no plugins step writes): the step's named refusal, never
    ``migration_digests``' bare ``ValueError``."""
    key = store.migration_key(ws, False)
    rows = _step_rows(store, ws, PLUGINS_RECORD_SK)
    if any(row.get('digest') for row in rows):
        raise copier.FamilyDiffers(PLUGINS)  # named by the step, as a stray name: the row's digest never echoed
    recorded, known = migration_digests(rows, single=None), migration_key_digests(rows)
    own_sk = record_key(ws, PLUGINS_RECORD_SK, store.delta)['sk']
    this_pass = next((row for row in rows if store.delta and row['sk'] == own_sk), {})
    plan = _PluginPlan(prior={str(name): dict(digests) for name, digests in (this_pass.get('prior') or {}).items()},
                       # a rerun of a finished pass keeps what it put (its done row's digests) in its new pending row
                       targets={str(name): str(digest) for name, digest in
                                {**(this_pass.get('digests') or {}), **(this_pass.get('targets') or {})}.items()},
                       key_targets={str(name): dict(digests)
                                    for name, digests in (this_pass.get('key_targets') or {}).items()},
                       put_before=put_before(this_pass, single=None),
                       cleared_before={str(name): str(digest) for name, digest in
                                       (this_pass.get(CLEARED) or {}).items()},
                       clear_keys={str(name): dict(digests)
                                   for name, digests in (this_pass.get(CLEARED_KEYS) or {}).items()})
    clearing = _cleared_key_digests(rows)
    strays = sorted(name for name in recorded if not is_valid_plugin_identifier(name))
    if strays:
        raise copier.FamilyDiffers(PLUGINS)  # named by the step: a stray name is never echoed into the report
    for plugin in sorted(set(settings) | set(recorded)):
        values = settings.get(plugin)
        there = store.default_plugin_values(ws, plugin)
        ours = (is_ours(key, there, recorded.get(plugin, frozenset()))
                or _left_of_a_clear(key, there, clearing.get(plugin, set())))
        if values is None:
            _plan_clear(plan, key, plugin, there, ours,
                        kept=any(name.startswith(f'{plugin}_') for name in secret_names))
        elif copier.canonical(there) == copier.canonical(values):
            plan.already += 1
        elif ours or _cut_short(key, there, values, known.get(plugin, frozenset())):
            if set(there) - set(values):
                raise _SettingsGone(plugin)
            plan.put[plugin] = SETTINGS_PUT_AGAIN
            plan.prior[plugin] = {**plan.prior.get(plugin, {}), **key_digests(key, there)}
        elif _resumable(there, values):
            plan.put[plugin] = SETTINGS_COPIED
        else:
            raise copier.FamilyDiffers(plugin)
    return plan


def plugins_step(store: Store, dry_run: Callable[[], Mapping[str, Any]], *, apply: bool, holder: str,
                 now: Callable[[], datetime]) -> dict[str, Any]:
    """M2's plugins step (docs/multi-workspace.md, "Plugins, credentials and watermarks"): each plugin of the
    deployment's ceiling (the workspaces API's ``ENABLED_SOURCES``, its deployment-only plugins left out) whose
    namespace the shared secret holds gets its credentials (one SSM SecureString) and its config list
    (``WS#{d}#PLUGIN_CONFIG``) in default, and every plugin of the ceiling is enabled there (``PLUGIN#{p}`` /
    ``WS#{d}``), as a new workspace starts with them all (7.40.00; its admins turn off what they don't want). Not
    the schedule rules' state: M1's quiescence requires every rule off before an M2 step runs. Counted, never a value
    printed; each plugin's settings recorded by keyed digest. In M3's delta, ``_judge_plugins`` decides, the dry run
    too (7.487.00)."""
    report = Reporter(PLUGINS, apply, now)
    found = _own_default_ready(store, report, dry_run)
    if not isinstance(found, str):
        return found
    ceiling = list(store.ceiling())
    if not all(is_valid_plugin_identifier(plugin) for plugin in ceiling):  # before anything is written
        return report(m1.REFUSED, reason=CEILING_MALFORMED, workspace_id=found)
    on = sorted(workspace_ceiling(ceiling))
    # Each key given to its plugin over the whole ceiling, the deployment-only plugins and every plugin of the
    # checkout, then only the workspace plugins kept: ``s3_import_<key>`` is never read as an ``s3`` plugin's
    # ``import_<key>``, nor a plugin's that left the ceiling as a shorter id's.
    secret = store.shared_secret()
    every = plugin_namespaces(secret, [*ceiling, *DEPLOYMENT_ONLY_PLUGINS, *store.known_plugins()])
    settings = {plugin: values for plugin, values in every.items() if plugin in on}
    # every name the secret holds a value under: a recorded plugin with one is never cleared (out of the ceiling or of
    # the checkout, its source turned off, not its credentials cleared); a shorter id's prefix stops too, never deletes
    secret_names = frozenset(str(name) for name, value in secret.items() if value not in ('', None))
    refused = sorted(plugin for plugin, values in settings.items() if _refused_settings(plugin, values))
    if refused:  # before anything is written, the dry run too
        return report(m1.REFUSED, reason=PLUGIN_SETTINGS_REFUSED, family=refused[0], workspace_id=found)
    if not apply and store.delta:  # M3's delta: judged as the apply judges, nothing written
        try:
            plan = _judge_plugins(store, found, settings, secret_names=secret_names)
        except copier.FamilyDiffers as differs:
            return report(m1.REFUSED, reason=PLUGIN_DIFFERS, family=differs.family, workspace_id=found)
        except _SettingsGone as gone:
            return report(m1.REFUSED, reason=PLUGIN_SETTINGS_GONE, family=gone.family, workspace_id=found)
        verdicts = list(plan.put.values())
        return report(m1.READY, outcome=WOULD_MIGRATE_PLUGINS, workspace_id=found, enabled=on, plugins={
            'settings': len(settings), 'already': plan.already, 'would_copy': verdicts.count(SETTINGS_COPIED),
            'would_recopy': verdicts.count(SETTINGS_PUT_AGAIN),
            **({'would_clear': len(plan.clear)} if plan.clear else {})})
    if not apply:
        return report(m1.READY, outcome=WOULD_MIGRATE_PLUGINS, workspace_id=found,
                      plugins={'settings': len(settings)}, enabled=on)
    return _recorded(store, holder, report, lambda: _migrate_plugins(store, found, settings, on, holder, report, now,
                                                                       secret_names=secret_names))


def _migrate_plugins(store: Store, ws: str, settings: Mapping[str, Mapping[str, Any]], on: Sequence[str], holder: str,
                     report: Callable[..., dict[str, Any]], now: Callable[[], datetime], *,
                     secret_names: frozenset[str]) -> dict[str, Any]:
    """Under one hold of the migration lock: default read again (no longer migrating: ``default_not_migrating``,
    nothing written), every plugin judged before any write (``_judge_plugins``: a stop writes nothing), in M3's delta
    this pass's record written first with what it will put (``targets``), what default held (``prior``) and what it
    will delete (``cleared``), then each plugin's settings put, each cleared plugin deleted, each plugin of the ceiling
    enabled, and the record written done with every plugin's digest. A clear whose plugin default no longer holds as
    judged (``clear_plugin_values``) stops the step after the puts, which stay (the record names them); an AWS fault
    part-way is the step's error with the counts of what it had written, recorded as the run's."""
    counts = {SETTINGS_COPIED: 0, 'already': 0, 'enabled': 0, 'enabled_already': 0,
              **({SETTINGS_PUT_AGAIN: 0} if store.delta else {})}  # M2's report as it was; ``cleared`` once one is
    lock = LockState()

    def migrate() -> None:
        _still_migrating(store, ws)
        plan = _judge_plugins(store, ws, settings, secret_names=secret_names)
        counts['already'] = plan.already
        key = store.migration_key(ws, True)
        digests = {plugin: copier.keyed_digest(key, copier.canonical(values)) for plugin, values in settings.items()}
        cleared = {**plan.cleared_before, **plan.clear}
        record = {**record_key(ws, PLUGINS_RECORD_SK, store.delta), 'release': m1.checkout_version(),
                  **({PUT_BEFORE: plan.put_before} if plan.put_before else {}),
                  **({CLEARED: cleared, CLEARED_KEYS: plan.clear_keys} if cleared else {})}  # kept by both writes
        if store.delta and (plan.put or plan.clear):  # before any write: a later pass knows they are the migration's
            store.put_checkpoint({**record, 'done': False, 'at': now().isoformat(), 'prior': plan.prior,
                                  'targets': {**plan.targets, **{plugin: digests[plugin] for plugin in plan.put}},
                                  'key_targets': {**plan.key_targets, **{plugin: key_digests(key, settings[plugin])
                                                                         for plugin in plan.put}}}, ())
        for plugin, verdict in sorted(plan.put.items()):
            store.save_plugin_values(ws, plugin, dict(settings[plugin]))
            counts[verdict] += 1
        for plugin in sorted(plan.clear):
            store.clear_plugin_values(ws, plugin, plan.clear_held[plugin])
            counts[SETTINGS_CLEARED] = counts.get(SETTINGS_CLEARED, 0) + 1
        for plugin in on:
            outcome = store.enable_plugin(ws, plugin)
            counts['enabled' if outcome == MIGRATION_PLUGIN_ENABLED else 'enabled_already'] += 1
        store.put_checkpoint({**record, 'digests': digests, 'done': True, 'at': now().isoformat()}, ())

    def stop(status: str, **more: Any) -> dict[str, Any]:
        return report(status, workspace_id=ws, plugins=dict(counts), enabled=list(on), **more, **lock.shown())

    try:
        stopped = _held_or_stopped(store, holder, migrate, lock, stop,
                                   differs=lambda family: stop(m1.REFUSED, reason=PLUGIN_DIFFERS, family=family))
    except _SettingsGone as gone:
        return stop(m1.REFUSED, reason=PLUGIN_SETTINGS_GONE, family=gone.family)
    return stop(m1.READY, outcome=PLUGINS_MIGRATED) if stopped is None else stopped


class _SettingsGone(Exception):
    """M3's delta: the deployment no longer holds one key of a plugin's settings, or one design token, the migration
    copied, M2 or an earlier delta pass, the rest kept (``family``: the plugin, or the design tools). A whole plugin's
    settings, all the design tools' tokens and the Radar Exa key the deployment cleared are deleted instead (the
    "mirror" decision, 2026-12-10)."""

    def __init__(self, family: str) -> None:
        super().__init__(family)
        self.family = family


# ── M2, the design-tool tokens ───────────────────────────────────────────────

DESIGN_TOOLS: Final = 'design-tools'
#: The tokens the deployment's design-tool tokens hold (lib/utils/deployment-parameters.ts; the settings API reads them):
#: the settings route's list (shared/workspace_credentials.py ``DESIGN_TOOLS_TOKENS``).
DESIGN_TOKEN_KEYS: Final = tuple(DESIGN_TOOLS_TOKENS)
WOULD_COPY_DESIGN_TOOLS: Final = 'would_copy_design_tools'
DESIGN_TOOLS_COPIED: Final = 'design_tools_copied'
#: Default already holds tokens that are not the deployment's: left as they are, the step stops.
DESIGN_TOOLS_DIFFERS: Final = 'design_tools_differs'
#: Tokens a workspace cannot hold (over one parameter's 4096 bytes).
DESIGN_TOOLS_REFUSED: Final = 'design_tools_refused'
DESIGN_TOOLS_RECORD_SK: Final = f'{copier.CHECKPOINT_PREFIX}design-tools'


def design_tokens(secret: Mapping[str, Any]) -> dict[str, str]:
    """The design integrations secret's tokens that are set (a text that is not empty), by their key; every other
    key of the secret is left where it is."""
    return {key: value for key in DESIGN_TOKEN_KEYS if isinstance(value := secret.get(key), str) and value}


def design_tools_step(store: Store, dry_run: Callable[[], Mapping[str, Any]], *, apply: bool, holder: str,
                      now: Callable[[], datetime]) -> dict[str, Any]:
    """M2's design-tools step (docs/multi-workspace.md, "Design-tool tokens"): the deployment's design tokens that are
    set go to default's ``/voc/ws/{d}/credentials/_design_tools``, compared first (equal: nothing written; nothing
    there: written whole, one put; in M3's delta, the migration's own put again, ``_design_tools_to_write``, 7.487.00;
    anything else: ``design_tools_differs``, nothing overwritten), under one hold of
    the migration lock, default read again under it first (no longer migrating: ``default_not_migrating``, nothing
    written). The dry run reads default's tokens too: what differs refuses it as it would the apply, and
    ``would_write`` says whether the apply would put. Counted, never a value printed; recorded by keyed digest; its
    audit is the run's record (``MIGRATION#runs``), as for the other M2 steps; an AWS fault is the step's error,
    recorded."""
    report = Reporter(DESIGN_TOOLS, apply, now)
    found = _own_default_ready(store, report, dry_run)
    if not isinstance(found, str):
        return found
    tokens = design_tokens(store.design_secret())
    try:
        checked_credentials(DESIGN_TOOLS_CREDENTIALS, tokens)  # before anything is written, the dry run too
    except ValidationError:
        return report(m1.REFUSED, reason=DESIGN_TOOLS_REFUSED, workspace_id=found)
    if not apply:
        try:
            verdict, _held = _design_tools_to_write(store, found, store.default_design_tools(found), tokens)
        except copier.FamilyDiffers:
            return report(m1.REFUSED, reason=DESIGN_TOOLS_DIFFERS, workspace_id=found, tokens=len(tokens))
        except _SettingsGone:
            return report(m1.REFUSED, reason=DESIGN_TOOLS_GONE, workspace_id=found, tokens=len(tokens))
        return report(m1.READY, outcome=WOULD_COPY_DESIGN_TOOLS, workspace_id=found, tokens=len(tokens),
                      would_write=verdict == PUT, **({'would_clear': True} if verdict == CLEAR else {}))
    return _recorded(store, holder, report, lambda: _copy_design_tools(store, found, tokens, holder, report, now))


#: What default's copy of a credential needs (``_design_tools_to_write``, ``_radar_exa_to_write``): nothing, the put,
#: or in M3's delta its delete (the "mirror" decision, 2026-12-10: the deployment cleared it, default's the migration's).
NOTHING: Final = ''
PUT: Final = 'put'
CLEAR: Final = 'clear'


def _design_tools_to_write(store: Store, ws: str, there: Mapping[str, Any],
                           tokens: Mapping[str, str]) -> tuple[str, Mapping[str, Any]]:
    """What default's tokens need (the apply and its dry run judge alike), with what default holds: ``NOTHING`` when
    they are the deployment's; ``PUT`` when default holds none, or in M3's delta when default's are one of the
    migration's own writes (``is_ours`` against every record of the step) and the deployment's changed since;
    ``CLEAR`` there when the deployment holds no token at all (the "mirror" decision, 2026-12-10). The migration's copy
    holding a token the deployment cleared beside kept ones is ``_SettingsGone`` (``design_tools_gone``, as a plugin's
    single key), and default holding any others is never this step's: FamilyDiffers."""
    if copier.canonical(there) == copier.canonical(tokens):
        return NOTHING, there
    if not there:
        return PUT, there
    recorded = migration_digests(_step_rows(store, ws, DESIGN_TOOLS_RECORD_SK),
                                 single=DESIGN_TOOLS).get(DESIGN_TOOLS, frozenset())
    if not is_ours(store.migration_key(ws, False), there, recorded):
        raise copier.FamilyDiffers(DESIGN_TOOLS)
    if not tokens:
        return CLEAR, there
    if set(there) - set(tokens):
        raise _SettingsGone(DESIGN_TOOLS)
    return PUT, there


@dataclass(frozen=True)
class CredentialCopy:
    """One credentials parameter M2 copies into default whole (the design-tool tokens, the Radar Exa key): its family
    (the record's name for it, its delta ``targets``' key), whether default needs the put (``to_write``, read under the
    lock; FamilyDiffers when default holds another value, ``_SettingsGone`` when the migration's copy holds what the
    deployment's dropped), the put, the value its record digests, what the report shows of it (never a value), and its
    record and outcomes. ``to_write`` says ``NOTHING``, ``PUT`` or, in M3's delta, ``CLEAR`` (the deployment cleared the
    credential and default's copy is the migration's: ``clear`` deletes it), with what default holds."""

    family: str
    to_write: Callable[[], tuple[str, Mapping[str, Any]]]
    save: Callable[[], None]
    clear: Callable[[], None]
    value: Mapping[str, Any]
    shown: Mapping[str, Any]
    record_sk: str
    differs: str
    copied: str
    #: The named stop of ``_SettingsGone`` (a design token cleared beside kept ones); the Radar Exa key raises none.
    gone: str = ''


def _copy_credential(store: Store, ws: str, holder: str, report: Callable[..., dict[str, Any]],
                     now: Callable[[], datetime], one: CredentialCopy) -> dict[str, Any]:
    """``one``'s copy under one hold of the migration lock: default read again first (no longer migrating:
    ``default_not_migrating``), the put when default needs it, the record by keyed digest (M2's, or in M3's delta that
    pass's own, ``record_key``; in a delta its ``targets`` written before the put, so a later pass knows the value is the
    migration's); a clear (M3's delta, the "mirror" decision) writes the pass's record first, naming the keyed digest of
    what default held (``cleared``), then deletes; another value in default is ``one.differs``, nothing overwritten,
    and a setting the deployment dropped beside kept ones (``_SettingsGone``) is ``one.gone``."""
    lock = LockState()
    written: list[bool] = []
    removed: list[bool] = []

    def copy() -> None:
        _still_migrating(store, ws)
        digest = copier.keyed_digest(store.migration_key(ws, True), copier.canonical(one.value))
        # this pass's record as an earlier attempt left it: what it named is kept by both writes (``PUT_BEFORE``)
        earlier = (store.checkpoint(record_key(ws, one.record_sk, store.delta)) or {}) if store.delta else {}
        before = put_before(earlier, single=one.family)
        record = {**record_key(ws, one.record_sk, store.delta), 'release': m1.checkout_version(),
                  **({PUT_BEFORE: before} if before else {})}
        verdict, held = one.to_write()
        kept = {'digest': earlier['digest']} if earlier.get('digest') else {}  # a rerun keeps the digest it put before
        cleared = dict(earlier.get(CLEARED) or {})
        if verdict == PUT:
            if store.delta:  # before the put: a later pass knows it is the migration's
                store.put_checkpoint({**record, 'done': False, 'targets': {one.family: digest}, **kept,
                                      **({CLEARED: cleared} if cleared else {}), 'at': now().isoformat()}, ())
            one.save()
            written.append(True)
        elif verdict == CLEAR:  # before the delete: the record names what default held
            cleared[one.family] = copier.keyed_digest(store.migration_key(ws, False), copier.canonical(held))
            store.put_checkpoint({**record, 'done': False, CLEARED: cleared, **kept, 'at': now().isoformat()}, ())
            one.clear()
            removed.append(True)
        store.put_checkpoint({**record, 'digest': digest, 'done': True, **({CLEARED: cleared} if cleared else {}),
                              'at': now().isoformat()}, ())

    def stop(status: str, **more: Any) -> dict[str, Any]:
        return report(status, workspace_id=ws, **one.shown, copied=bool(written),
                      **({'cleared': True} if removed else {}), **more, **lock.shown())

    try:
        stopped = _held_or_stopped(store, holder, copy, lock, stop,
                                   differs=lambda _family: stop(m1.REFUSED, reason=one.differs))
    except _SettingsGone:
        return stop(m1.REFUSED, reason=one.gone)
    return stop(m1.READY, outcome=one.copied) if stopped is None else stopped


def _copy_design_tools(store: Store, ws: str, tokens: Mapping[str, str], holder: str,
                       report: Callable[..., dict[str, Any]], now: Callable[[], datetime]) -> dict[str, Any]:
    return _copy_credential(store, ws, holder, report, now, CredentialCopy(
        family=DESIGN_TOOLS, to_write=lambda: _design_tools_to_write(store, ws, store.default_design_tools(ws), tokens),
        save=lambda: store.save_design_tools(ws, tokens), clear=lambda: store.clear_design_tools(ws), value=tokens,
        shown={'tokens': len(tokens)}, record_sk=DESIGN_TOOLS_RECORD_SK, differs=DESIGN_TOOLS_DIFFERS,
        copied=DESIGN_TOOLS_COPIED, gone=DESIGN_TOOLS_GONE))


# ── M2, the Radar Exa key ────────────────────────────────────────────────────

RADAR_EXA: Final = 'radar-exa'
WOULD_COPY_RADAR_EXA: Final = 'would_copy_radar_exa'
RADAR_EXA_COPIED: Final = 'radar_exa_copied'
#: Default already holds a key (or a value) that is not the deployment's: left as it is, the step stops.
RADAR_EXA_DIFFERS: Final = 'radar_exa_differs'
#: The deployment's parameter holds a value the route would refuse (a hand edit): nothing is copied.
RADAR_EXA_REFUSED: Final = 'radar_exa_refused'
RADAR_EXA_RECORD_SK: Final = f'{copier.CHECKPOINT_PREFIX}radar-exa'


def radar_exa_step(store: Store, dry_run: Callable[[], Mapping[str, Any]], *, apply: bool, holder: str,
                   now: Callable[[], datetime]) -> dict[str, Any]:
    """M2's radar-exa step (the owner's 2026-12-08 option B; docs/multi-workspace.md, "Radar Exa key"): the
    deployment's Exa key, when one is stored, goes to default's own ``/voc/ws/{d}/credentials/_radar_exa`` under the
    core stack's key, compared first (equal: nothing written; nothing there: one put; anything else, a malformed value
    included: ``radar_exa_differs``, nothing overwritten), under one hold of the migration lock, default read again
    under it first (no longer migrating: ``default_not_migrating``, nothing written). A deployment's value the route
    would refuse is ``radar_exa_refused``, the dry run too. The dry run reads default's key as well and says whether
    the apply would put. Never a value printed: ``key_set`` says whether the deployment has one, the record keeps a
    keyed digest; its audit is the run's record (``MIGRATION#runs``); an AWS fault is the step's error, recorded. The
    deployment's own key is left where it is (its scan still reads it until the cut-over's freeze). In M3's delta
    (7.489.00, 7.487.00's seam) a key the deployment changed since is put again while default's is still the
    migration's own (``_radar_exa_to_write``), and one it removed is deleted from default while default's is still the
    migration's own (the "mirror" decision, 2026-12-10)."""
    report = Reporter(RADAR_EXA, apply, now)
    found = _own_default_ready(store, report, dry_run)
    if not isinstance(found, str):
        return found
    stored = store.deployment_exa_key()
    try:
        key = None if stored is None else validate_exa_key({'api_key': stored})
    except ValueError:
        return report(m1.REFUSED, reason=RADAR_EXA_REFUSED, workspace_id=found)
    if not apply:
        try:
            verdict, _held = _radar_exa_to_write(store, found, key)
        except copier.FamilyDiffers:
            return report(m1.REFUSED, reason=RADAR_EXA_DIFFERS, workspace_id=found, key_set=key is not None)
        return report(m1.READY, outcome=WOULD_COPY_RADAR_EXA, workspace_id=found, key_set=key is not None,
                      would_write=verdict == PUT, **({'would_clear': True} if verdict == CLEAR else {}))
    return _recorded(store, holder, report, lambda: _copy_radar_exa(store, found, key, holder, report, now))


def _radar_exa_to_write(store: Store, ws: str, key: str | None) -> tuple[str, Mapping[str, Any]]:
    """What default's key needs (the apply and its dry run judge alike), with what default holds: ``NOTHING`` when it
    is the deployment's (or neither has one); ``PUT`` when default has none and the deployment has one, or in M3's
    delta when default's is one of the migration's own writes (``is_ours`` against every record of the step, 7.489.00)
    and the deployment's changed since; ``CLEAR`` there when the deployment removed its key (the "mirror" decision,
    2026-12-10). Default holding anything else, another writer's key or a malformed value, is never this step's:
    FamilyDiffers."""
    try:
        there = store.default_exa_key(ws)
    except MalformedCredentials as error:
        raise copier.FamilyDiffers(RADAR_EXA) from error
    held = {} if there is None else {'api_key': there}
    if there == key:
        return NOTHING, held
    if there is None:
        return PUT, held
    recorded = migration_digests(_step_rows(store, ws, RADAR_EXA_RECORD_SK),
                                 single=RADAR_EXA).get(RADAR_EXA, frozenset())
    if not is_ours(store.migration_key(ws, False), held, recorded):
        raise copier.FamilyDiffers(RADAR_EXA)
    return (CLEAR if key is None else PUT), held


def _copy_radar_exa(store: Store, ws: str, key: str | None, holder: str, report: Callable[..., dict[str, Any]],
                    now: Callable[[], datetime]) -> dict[str, Any]:
    def save() -> None:
        if key is not None:  # always: _radar_exa_to_write says PUT only with a key
            store.save_default_exa_key(ws, key)

    return _copy_credential(store, ws, holder, report, now, CredentialCopy(
        family=RADAR_EXA, to_write=lambda: _radar_exa_to_write(store, ws, key), save=save,
        clear=lambda: store.clear_default_exa_key(ws), value={'api_key': key or ''}, shown={'key_set': key is not None},
        record_sk=RADAR_EXA_RECORD_SK, differs=RADAR_EXA_DIFFERS, copied=RADAR_EXA_COPIED))


# ── M2d: the family copies ───────────────────────────────────────────────────

#: Each copy step: the table it walks and the families it copies there (migration_families.py's names), whose keys
#: move by default's prefix; a family with a rule of its own rewrites its items further (``COPY_TRANSFORMS``: the
#: settings' ``sources``). ``feedback``'s rows hold object keys (rewritten to the objects' copies, ``feedback_item``),
#: and so do the row-object steps' (``ROW_OBJECT_STEPS``); an import's page (``memory-imports/{id}.json``) is the
#: ``memory-imports`` step's to copy, its record's key renamed by ``memory``'s rule. ``forms`` copies the feedback forms (``FEEDBACK_FORM``:
#: each form, its revisions, funnel counters and saved AI reports, the prototypes' pin forms; ``FEEDBACK_FORM_TEST``:
#: the test responses) and the pins (``PINS#{form}``), their ids as they are: every deployment form id is the one its
#: row or prototype names (shared/prototype_pins.py ``form_id_of``). The short-lived rows (``form_sessions``, ttl: a
#: visit's dedupe, a person's hourly AI counters) are placed apart and never copied.
#: The feedback items' step (M2h2): the one whose rule copies objects now and whose report counts them.
FEEDBACK_STEP: Final = 'feedback'
#: The company persona library's step and its family (migration_families.py).
PERSONA_LIBRARY_STEP: Final = 'company-personas'
PERSONA_LIBRARY: Final = 'company_personas'
#: The library's partition in the deployment (shared/company_personas.py's container, ``project_pk`` of it).
LIBRARY_PROJECT_PK: Final = project_pk(COMPANY_PERSONAS_CONTAINER, workspace=None)
#: The Radar's step (migration_radar.py), whose page guard refuses while a scan holds its lock.
RADAR_STEP: Final = 'radar'
#: The Radar reviews' step (migration_radar_reviews.py): its links' objects copied as the feedback items' are, so it
#: runs after ``objects`` too, and its page guard refuses a running scan and a marker whose review is gone.
RADAR_REVIEWS_STEP: Final = 'radar-reviews'
RADAR_REVIEWS: Final = radar_review_rules.FAMILY
#: The agents' step (migration_agents.py), whose page guard holds each agent's owner to default's members.
AGENTS_STEP: Final = 'agents'
BOARD_STEP: Final = 'board'
#: The feedback boards' step (B5, migration_feature_boards.py), whose run ends by rebuilding default's board audience.
FEATURE_BOARDS_STEP: Final = 'feature-boards'
FEATURE_REQUESTS_TABLE: Final = boards_rules.TABLE
PARTICIPANTS_TABLE: Final = 'voc-participants'
COPY_STEPS: Final[Mapping[str, tuple[str, tuple[str, ...]]]] = {
    'runs': ('voc-aggregates', ('source_runs', 'scraper_runs', 'import_runs', 'circuits', 'web_review_methods')),
    'settings': ('voc-aggregates', ('settings',)),
    # (8.00.00) The AI-model picks (``SETTINGS#model`` / ``config``: each surface's pick and the pick for all surfaces)
    # as default's ``WS#{d}#SETTINGS#model``, the key a workspace's calls and its AI models page read
    # (shared/model_config.py ``picks_key``), as they are; default's delete sweeps it with its settings kinds, so no
    # listing row. The deployment's row stays the deployment's: every workspace's floor, kept after the move.
    'model-picks': ('voc-aggregates', ('model_picks',)),
    'forms': ('voc-aggregates', ('feedback_forms', 'prototype_pins')),
    # M2 #5: a person's own objectives (``USERCTX#{sub}`` / ``config`` only: the onboarding and briefing rows stay the
    # person's, deployment-wide), each listed in ``WS#{d}#USERCTX_SUBS`` (migration_copy.py ``LISTINGS``).
    'objectives': ('voc-aggregates', ('user_contexts',)),
    # Each person's category restriction into default's ``WS#{d}#CATEGORY_ACCESS`` (7.457.00, the key the gate reads);
    # default's delete sweeps that one partition, so no listing row.
    'category-access': ('voc-aggregates', ('category_access',)),
    # (8.00.00) The morning brief, per workspace since 3h-S10: each person's briefs, the subscriber index and each
    # person's brief preferences into default's one ``WS#{d}#BRIEF`` partition (migration_briefs.py), which default's
    # delete sweeps whole, so no listing row. The org layers are rebuilt by default's own builder, never copied.
    'briefs': ('voc-aggregates', brief_rules.FAMILIES),
    # M2 #6: the people, their address guards, the lists and their members and the listing rows; each list's,
    # person's and guard's partition listed in ``WS#{d}#PARTICIPANTS``. A project's links move with the projects
    # (``project_links``, the family ``projects``, as the workspace delete names them); the asks are a blocker (M1).
    # The participants' ``SETTINGS`` rows (engagement, board audience) are their own family, ``participant-settings``.
    'participants': ('voc-participants', ('participants',)),
    # The engagement settings (shared/participants_settings.py, 7.448.00 working): the deployment's ``SETTINGS`` /
    # ``engagement`` as default's ``WS#{d}#SETTINGS`` / ``engagement`` (``settings_key``), the form a person added in
    # default is judged by (participants_store.py ``upsert_person``) and default's delete sweeps (one fixed partition:
    # no listing). The boards' audience beside it is rebuilt, never copied (migration_families.py ``board_audience``).
    'participant-settings': ('voc-participants', ('participant_settings',)),
    # The asks (shared/participants_asks.py, 7.454.00 working): each ask's partition (``META``, its recipients) as
    # default's ``WS#{d}#ASK#{id}`` and each recipient's mirror in default's ``WS#{d}#PERSON#{p}`` / ``ASK#{id}``, the
    # listing's ``gsi1pk`` as default's ``WS#{d}#ASKS``; each partition listed in ``WS#{d}#PARTICIPANTS`` first, so
    # default's hard delete reaches it. Their tokens stay where they are (M3 stamps them); the send counts expire.
    # Best run after ``participants`` (a recommendation, not enforced: both steps list the person partition, so either
    # order leaves every copy reachable).
    'participant-asks': ('voc-participants', ('participant_asks',)),
    # M2 #3: the company's and each person's memories, their events, the memory scanner's extraction cursors
    # (``MEMCURSOR`` / ``SESSION#{id}``, so a copied session is not mined again after the switch) and the imports'
    # records; an event whose memory the deployment does not hold refuses (``EventMemories``). An
    # import's original page is an object (``memory-imports/{id}.json``, its record's ``s3_key``, which the readers
    # rebuild from the id): the ``memory-imports`` step copies it (7.436.00), and this step names the copy's key on
    # default's record (``memory_item``).
    'memory': ('voc-memory', ('memory',)),
    # M2 #4: each person's own conversations (``USER#{sub}`` / ``CONV#{id}``; a stopped run's ``RUNCANCEL#`` marker is
    # short-lived, never copied), each owner listed in
    # ``WS#{d}#CONVERSANTS`` and refused unless default's member (``owners_are_members``). The audit rows stay.
    'conversations': ('voc-conversations', ('conversations',)),
    # M2, plugins and watermarks (part 1): each plugin's watermark ``{plugin}#{key}`` (voc-watermarks, keyed on
    # ``source`` alone), listed first in voc-aggregates' ``WS#{d}#WATERMARK_KEYS`` (migration_copy.py
    # ``LISTING_TABLES``). The email intake's dedupe rows are their own family, copied by ``email-intake-dedupe``.
    'watermarks': ('voc-watermarks', ('watermarks',)),
    # The email inbox (docs/multi-workspace.md, "Email intake per workspace"): its caps (``SETTINGS#email_intake`` /
    # ``config``) and its daily counters (``EMAIL_INTAKE#stats`` / ``{day}``, their ttl kept) under default's prefix,
    # the forms E1's settings and E2's worker read (shared/email_intake_settings.py ``workspace_config_key``,
    # ``workspace_stats_key``). The copied caps never turn default's address on: ``address_enabled`` is a workspace's
    # own field, absent in the deployment's row, so default's address stays off and no slug is claimed.
    'email-intake': ('voc-aggregates', ('email_intake',)),
    # Its dedupe rows (``email_intake#{thread,subject,content,message,forward,sender}#…``, their ttl kept) as
    # ``WS#{d}#email_intake#…`` (shared/ws_repo.py ``watermark_key``, as E2's worker keys them), each listed first in
    # voc-aggregates' ``WS#{d}#WATERMARK_KEYS`` (migration_copy.py ``LISTINGS``), the directory default's hard delete
    # reads.
    'email-intake-dedupe': ('voc-watermarks', ('email_intake',)),
    # M2h2: the feedback items (``SOURCE#{s}`` / ``FEEDBACK#{id}``), their six partition attributes under default's
    # prefix and their object keys rewritten to the objects' copies (``feedback_item``); default's earliest-date
    # watermark lowered before each page (default's hard delete walks its days from it). Run after ``objects``.
    FEEDBACK_STEP: ('voc-feedback', ('feedback',)),
    # 3g3-c Option A, M2's engineering step (E1): the engineering agents' rows (voc-engineering ``WS#default#…``: runs,
    # their tasks, messages and reports, spend, learning, knowledge packs, skills, the agents' memory) under default's
    # id, every value naming the old scope with them (``engineering_item``). Only with the engineering agents: a
    # deployment without the table (-c engineeringAgents=false) copies nothing. Their objects (voc-eng-workspace ``ws/default/…``) are
    # ``engineering-objects``' (E2, ``ENGINEERING_PLAN``); the voc-agents forms are ``engineering-agents``' (E3); default's
    # delete sweeps the family and the erasure reaches it (E4, every workspace's engineering data since 8.00.00).
    'engineering': ('voc-engineering', ('engineering',)),
    # 3g3-c Option A, E3: the engineering agents' rows in voc-agents (their connections, the deployment's Apps, the
    # issue switches and their audit rows, the CI attestations, the issue run and triage claims) under default's id
    # in the scope's place (migration_copy.py ``SCOPED_HEADS``: ``CONNECTIONS#{d}…``, ``ISSUE_RUN#{d}``,
    # ``ISSUE_TRIAGE#{d}``). The setup states are left to their ttl; the hard cap is copied by ``engineering-settings``
    # (below). Default's delete sweeps the family and the erasure reaches it (E4).
    'engineering-agents': ('voc-agents', ('engineering',)),
    # (8.00.00) The engineering settings a workspace has of its own (the hard cap, the roles' models, the judgement seats'
    # Fable switch: ``SETTINGS#engineering`` / ``HARD_CAP``, ``ROLE_MODELS``, ``JUDGEMENT_FABLE``) as default's
    # ``WS#{d}#SETTINGS#engineering``, the rows a run in default and default's routes read (engineering/settings.py
    # ``scope_settings``): without the copy default would run every role's default model, with no hard cap or Fable
    # switch, after the move. Their partition registered first in default's ``WS#{d}#AGENT_REGISTRY`` /
    # ``ENGINEERING#engineering`` (migration_copy.py ``_engineering_settings_listing``), which default's hard delete and
    # export read. (Stream A4) And the setup guide's progress, ``SETTINGS#engineering_setup`` / ``config``, into default's
    # ``WS#{d}#SETTINGS#engineering_setup``, registered first as ``ENGINEERING#engineering_setup``. Their ``LOG#``
    # history is ``engineering-audit``'s (below); the Kiro key's rows stay the deployment's.
    'engineering-settings': ('voc-agents', ('engineering_settings',)),
    # (8.00.00, stream A3) The deployment's engineering audit trails in voc-agents (``AUDIT#engineering``, the
    # repository connections' ``AUDIT#engineering#connections`` and the engineering settings' history
    # ``AUDIT#engineering#settings#<which>``) as default's ``WS#{d}#AUDIT#engineering…``, each put only if new, as they
    # are: default's export reads the connections' audit and the settings' history there (without the copy it would
    # lack the rows written before the move, where the connections' older audit rows move with ``CONNECTIONS#default``).
    # Listed nowhere (default's hard delete keeps them, as every audit partition of a workspace); the originals stay
    # the deployment's for good. (Stream A4) Also the settings' history written before 8.00.00 in the setting's own
    # partitions (``SETTINGS#engineering`` and ``SETTINGS#engineering_setup`` / ``LOG#…``), each row into default's
    # history partition (``WS#{d}#AUDIT#engineering#settings#<which>``, migration_copy.py ``REKEYED``), its sort key as
    # it is. And the agents' pause and resume history written since 8.00.00 (``AUDIT#agent#<id>``, family
    # ``agent_audit``) as default's ``WS#{d}#AUDIT#agent#<id>``, the same way, where default's export reads it beside
    # the history written before, which moves with its agent (``agents``).
    'engineering-audit': ('voc-agents', ('engineering_audit', 'agent_audit')),
    # The projects' wave, P1 (migration_projects.py): each project's rows, its document versions, its comment threads
    # and the two registries, each row's project registered in default (``WS#{d}#PROJECT_IDS`` and the id's claim)
    # and each thread's series listed in its project's partition before the page is copied (``ProjectRegistries``);
    # then a project's links in voc-participants, registered the same way (the hard delete reaches them through that
    # registry). P2 (migration_row_objects.py, ``ROW_OBJECT_STEPS``): the objects ``projects``' rows name (prototype
    # pages, product documents, avatars) copied under ``ws/{d}/`` before the rows, which name the copies; the
    # ``objects`` step copies ``raw/`` and ``silver/`` only, never these. A reference the copy cannot follow refuses.
    'projects': ('voc-projects', ('projects',)),
    'project_links': ('voc-participants', ('projects',)),
    # P3 (migration_links.py): the review links, each one's registry row (``WS#{d}#DOCSHARE_IDS``) put in default
    # before the link (``LinkRegistries``); routing a link to default is M3's.
    'docshares': ('voc-projects', ('docshares',)),
    # P4 (migration_library.py): the documents library, each passage's item row put in default before it
    # (``LibraryRegistries``), each item's files copied under ``ws/{d}/library/`` before its rows, once a run.
    'library': ('voc-projects', ('library',)),
    # The company persona library (shared/company_personas.py): ``PROJECT#company_personas`` / ``META`` (no
    # ``gsi1pk``) and each ``PERSONA#{id}`` (``gsi1pk`` its ``#PERSONAS`` listing) under default's prefix, each
    # persona's avatar copied under ``ws/{d}/avatars/{id}/`` before its row and ``avatar_url`` rewritten, by P2's rules
    # (migration_row_objects.py ``moves_of``, ``rewritten``, ``copy_row_object``; ``PersonaLibraryObjects``). A
    # fixed container, not a project: default's delete, export and retention walk it by its id, so no registry row
    # and no claim is put (a registry row naming it would be dropped as ``project_ids_malformed``).
    PERSONA_LIBRARY_STEP: ('voc-projects', (PERSONA_LIBRARY,)),
    # The Radar (migration_radar.py): the scan's rows, each brand's scan state and releases, and the settings a
    # workspace has of its own, under default's prefix; each brand's partitions listed first in default's owner list
    # (``WS#{d}#RADAR_OWNED``, migration_copy.py ``_radar_listing``), which default's hard delete reads. A running
    # scan refuses the step (``radar_scan_running``).
    'radar': ('voc-radar', ('radar',)),
    # The Radar's reviews (migration_radar_reviews.py): each review, its daily counters and its dedupe marker under
    # default's prefix, each partition listed first in ``WS#{d}#RADAR_OWNED`` (default's delete and retention's Radar
    # walk read it); a marker names default's review, a review its objects' copies (the feedback items' rule). Run
    # after ``objects``.
    RADAR_REVIEWS_STEP: ('voc-radar', (RADAR_REVIEWS,)),
    # The agents and workflows (migration_agents.py): each agent's META and LOG# rows, each workflow's CURRENT and
    # REV# rows under default's prefix, their listing index's partition too; each partition registered first in
    # default's ``WS#{d}#AGENT_REGISTRY`` (migration_copy.py ``_agents_listing``), which default's hard delete and
    # export read. An agent turned on is copied off (``migration_enabled`` kept for M3's opening,
    # migrate_open_writes.py ``turn_agents_on``); its runs are agent_runs'.
    # (8.00.00) With them the seed markers, as default's registry rows ``SEED#autonomous-product`` and, for each
    # engineering agent's ``AGENTSEED#<slug>``, ``SEED#<slug>`` (migration_agents.py ``seed_item``), so default seeds
    # none of the agents again, an archived one included.
    AGENTS_STEP: ('voc-agents', ('agents', agent_rules.SEED_FAMILY)),
    # The agents' runs (3g3-r1, migration_agent_runs.py): each finished run's row in its agent's partition and its
    # journal under default's prefix; each journal registered first in default's ``WS#{d}#AGENT_REGISTRY``
    # (migration_copy.py ``_runs_listing``), which default's hard delete reads. A run still under way refuses the step.
    'agent-runs': ('voc-agents', ('agent_runs',)),
    # The prioritization board (migration_board.py): its rows, ballots (a room's too), scoring setup and legacy
    # scores, one partition moved to ``WS#{d}#PRIORITIZATION`` as it is, which default's hard delete sweeps whole
    # and the erasure walks: nothing listed.
    BOARD_STEP: ('voc-aggregates', ('board',)),
    # The feedback boards (B5, migration_feature_boards.py): each board, its slug's guard, the seed marker and each
    # request's partition (META, +1s, kept enrichments) under default's prefix as they are, the listing's ``gsi1pk``
    # too (``WS#{d}#BOARDS``, ``WS#{d}#FRS``), which default's hard delete and the erasure by email read: nothing else
    # listed. The rate counters expire where they are. After the walk, default's board audience is rebuilt from the
    # copies of the deployment's listed boards, each read by key (``AFTER_COPY``; the dry run checks the row can be
    # built, ``DRY_AFTER_COPY``). No step's rows come first: a request names its board by id, in the family.
    FEATURE_BOARDS_STEP: (FEATURE_REQUESTS_TABLE, (boards_rules.FAMILY,)),
}
#: The steps whose links are registered before each page (migration_links.py ``register_links``).
LINK_STEPS: Final = frozenset({'docshares'})
#: The steps whose rows' objects are copied by P2's rules with no registry pass (``PersonaLibraryObjects``).
PERSONA_LIBRARY_STEPS: Final = frozenset({PERSONA_LIBRARY_STEP})
#: The steps whose passages' item rows are registered before each page (migration_library.py ``register_page``).
LIBRARY_STEPS: Final = frozenset({'library'})
#: The steps whose family is registered before each page (migration_projects.py ``register_page``), from the
#: deployment's registries in voc-projects.
REGISTERED_STEPS: Final = frozenset({'projects', 'project_links'})
PROJECTS_TABLE: Final = 'voc-projects'
#: A family's refusal, the engine's and the projects' rules' by name: migration_projects.py's ``Refused`` is the
#: engine's ``ItemRefused``, named here too so a step stops on it by name even when the two modules were loaded apart
#: (a host that reloads one without the other), never a crash past the report.
REFUSALS: Final = (copier.ItemRefused, project_rules.Refused, row_objects.Refused, link_rules.Refused,
                   library_rules.Refused, radar_rules.Refused, radar_review_rules.Refused,
                   agent_rules.Refused, agent_rules.SeedRefused, board_rules.Refused, boards_rules.Refused,
                   *brief_rules.REFUSALS)
#: The steps whose families' rows name objects the step copies under ``ws/{d}/`` before the rows (P2,
#: migration_row_objects.py), by step: voc-projects' ``projects`` (avatars, product documents, prototype pages), the
#: library's (its items' files) and the persona library's (avatars); a project's links name none. Never the
#: ``objects`` step's prefix walk (``raw/``, ``silver/``).
ROW_OBJECT_STEPS: Final[Mapping[str, frozenset[str]]] = {'projects': frozenset({'projects'}),
                                                         'library': frozenset({'library'}),
                                                         PERSONA_LIBRARY_STEP: frozenset({PERSONA_LIBRARY})}


# A source profile's window fields (shared/retention_defaults.py ``WINDOW_FIELDS``, imported): a workspace's profile
# never holds them, its window lives in the platform's retention defaults (M0c), so the copy leaves them out.
SOURCES_SETTINGS_PK: Final = SOURCES_SETTINGS_KEY['pk']  # the kind's owner's key (shared/source_profiles.py)
RADAR_SOURCE_PROFILE: Final = 'radar_source_profile'
DEFAULT_PII_UNKNOWN: Final = 'default_pii_unknown'
MALFORMED_SOURCE_PROFILE: Final = 'malformed_source_profile'
#: Why the migration wrote a ``default_pii`` the deployment never saved: its legacy default, ``allow``, made explicit.
LEGACY_DEFAULT: Final = 'deployment_legacy_default'


def settings_item(item: dict[str, Any]) -> dict[str, Any]:
    """The settings family's own rule (docs/multi-workspace.md, the row families' "Settings"): every kind as it is but
    ``sources``, which is copied without each profile's window fields and with its ``default_pii`` written
    explicitly, the deployment's stored value or ``allow`` where it is absent (7.122.00: in a workspace an absent
    default means ``redact``, so a copy without it would flip every source without a profile from keeping personal
    data to redacting it). A default the copy fills in names who set it (``default_pii_set``, the migration, as the
    seed names the deployment: D4); a stored one keeps its own. ItemRefused for a profile that is not a map, one
    naming a Radar brand, or a stored default no policy names."""
    if item[copier.MIGRATED_FROM]['pk'] != SOURCES_SETTINGS_PK:
        return item
    stored = item.get('default_pii')
    if stored is not None and stored not in PII_POLICIES:
        raise copier.ItemRefused('settings', DEFAULT_PII_UNKNOWN)
    found = item.get('sources') or []
    if not all(isinstance(profile, Mapping) for profile in found):
        raise copier.ItemRefused('settings', MALFORMED_SOURCE_PROFILE)  # never copied: name it, never pass it over
    profiles = [{name: value for name, value in profile.items() if name not in WINDOW_FIELDS} for profile in found]
    # The workspace's own rule, as its save applies it (shared/source_profiles.py): with the windows left out, only
    # a Radar brand or Radar domains that are set can still fail it.
    if workspace_profiles_problem(profiles) is not None:
        raise copier.ItemRefused('settings', RADAR_SOURCE_PROFILE)
    listed = {'sources': profiles} if 'sources' in item else {}  # a row with no list keeps none: never one added
    if stored is not None:
        return {**item, **listed}
    return {**item, **listed, 'default_pii': PII_ALLOW,
            # No time: the stamp is the same on every run, so a rerun compares equal (when: the item's migrated_at).
            'default_pii_set': {'by': {'kind': MIGRATION_ACTOR}, 'why': LEGACY_DEFAULT}}


#: Each family's own rewrite after its keys' (migration_copy.py ``Transform``); a family not named copies as it is.
#: The listing index's partitions a participants row may name (``gsi1pk``: shared/participants_keys.py
#: ``people_index_pk``, ``lists_index_pk``); any other is refused, never rewritten silently.
PARTICIPANT_LISTING_INDEXES: Final = frozenset({'LISTS', 'PEOPLE'})
UNKNOWN_LISTING_INDEX: Final = 'unknown_listing_index'


#: A row of a listing family whose partition its store's index cannot name (a ``LISTS`` or ``PEOPLE`` row, a
#: ``PERSON#`` with no id, a ``USERCTX#`` with no sub): a copy of it is one default's hard delete would never find.
UNLISTED_PARTITION: Final = 'unlisted_partition'


def _listed_or_refused(table: str, family: str, item: dict[str, Any]) -> None:
    source = {'pk': item[copier.MIGRATED_FROM]['pk']}
    ws = str(item['pk']).split('#', 2)[1]
    if copier.listing_of(table, family, source, ws) is None:
        raise copier.ItemRefused(family, UNLISTED_PARTITION)


def participants_item(item: dict[str, Any]) -> dict[str, Any]:
    """The participants family's rule: each row as the keys' rewrite left it, but a ``gsi1pk`` naming anything but
    the people's or the lists' listing index (``PARTICIPANT_LISTING_INDEXES``, under default's prefix) refuses
    (``unknown_listing_index``), and so does a row whose partition the index cannot name (``unlisted_partition``)."""
    index = item.get('gsi1pk')
    if index is not None and str(index).split('#', 2)[-1] not in PARTICIPANT_LISTING_INDEXES:
        raise copier.ItemRefused('participants', UNKNOWN_LISTING_INDEX)
    _listed_or_refused('voc-participants', 'participants', item)
    return item


#: The asks' listing partition a copied ask's ``META`` may name (``gsi1pk``: shared/participants_keys.py
#: ``asks_index_pk``); any other is refused, never rewritten silently.
ASKS_LISTING_INDEX: Final = 'ASKS'


def participant_asks_item(item: dict[str, Any]) -> dict[str, Any]:
    """The asks' rule: each row as the keys' rewrite left it, but a ``gsi1pk`` naming anything but the asks' listing
    (``ASKS``, under default's prefix) refuses (``unknown_listing_index``), as does a ``META`` naming none, and so does
    a row whose partition default's index cannot name (``unlisted_partition``: an ``ASK#`` with no id)."""
    index = item.get('gsi1pk')
    # (an ask's META always names its listing: one that names none would be an ask the erasure by email never reads)
    if item.get('sk') == 'META' and index is None:
        raise copier.ItemRefused('participant_asks', UNKNOWN_LISTING_INDEX)
    if index is not None and str(index).split('#', 2)[-1] != ASKS_LISTING_INDEX:
        raise copier.ItemRefused('participant_asks', UNKNOWN_LISTING_INDEX)
    _listed_or_refused('voc-participants', 'participant_asks', item)
    return item


def objectives_item(item: dict[str, Any]) -> dict[str, Any]:
    """A person's objectives as they are, but a ``USERCTX#`` with no sub (no listing key) refuses
    (``unlisted_partition``)."""
    if not str(item[copier.MIGRATED_FROM]['pk']).removeprefix('USERCTX#'):
        raise copier.ItemRefused('user_contexts', UNLISTED_PARTITION)
    return item


#: A watermark whose ``source`` names no plugin or no key: no ingestor writes one, and default has no key for it.
WATERMARK_WITHOUT_PLUGIN: Final = 'watermark_without_plugin'


def watermarks_item(item: dict[str, Any]) -> dict[str, Any]:
    """A watermark as it is, but one whose source is not ``{plugin}#{key}`` refuses (``watermark_without_plugin``):
    it could be neither keyed as default's ingestor reads it nor listed in default's directory."""
    if copier.watermark_parts(str(item[copier.MIGRATED_FROM]['source'])) is None:
        raise copier.ItemRefused('watermarks', WATERMARK_WITHOUT_PLUGIN)
    return item


def email_intake_item(item: dict[str, Any]) -> dict[str, Any]:
    """The email inbox's rows as they are: its caps and counters (voc-aggregates) whatever they hold; a dedupe row
    (voc-watermarks) refuses when its ``source`` names no row after the prefix (``watermark_without_plugin``) or its
    ``ttl`` is not a number (``email_intake_ttl_not_a_number``): its directory row's expiry is the row's ttl plus the
    worker's margin (migration_copy.py ``_email_intake_listing``), which such a ttl cannot give. The dry run refuses
    it too, nothing written."""
    source = item[copier.MIGRATED_FROM].get('source')
    if source is None:
        return item
    if copier.watermark_parts(str(source)) is None:
        raise copier.ItemRefused('email_intake', WATERMARK_WITHOUT_PLUGIN)
    ttl = item.get('ttl')
    if ttl is not None and (isinstance(ttl, bool) or not isinstance(ttl, (int, Decimal))):
        raise copier.ItemRefused('email_intake', copier.INTAKE_TTL_NOT_A_NUMBER)
    return item


#: The only index partition a memory names (``gsi1pk``: shared/memory_store.py ``status_partition``); any other is
#: refused, never rewritten silently.
MEMORY_STATUS_INDEX: Final = 'MEMSTATUS#'
UNKNOWN_STATUS_INDEX: Final = 'unknown_status_index'


#: The memories' partitions (shared/memory_store.py, its own names): the company's, and one per person; a memory's sort
#: key, and its events' partitions.
MEMORY_PK_PREFIX: Final = 'MEM#'
PERSONAL_MEMORY_PREFIX: Final = memory_store.PERSONAL_PK_PREFIX
COMPANY_MEMORY_PK: Final = memory_store.COMPANY_PK
MEMORY_SK_PREFIX: Final = memory_store.MEMORY_SK_PREFIX
EVENT_PK_PREFIX: Final = memory_store.EVENT_PK_PREFIX


def _status_indexes(scope: str) -> frozenset[str]:
    return frozenset(f'{MEMORY_STATUS_INDEX}{scope}#{status}' for status in STATUSES)


#: Where default's hard delete finds a person's memory: its personal status partition (shared/memory_partitions.py;
#: it never lists the ``MEM#user#{sub}`` partitions themselves).
PERSONAL_STATUS_INDEXES: Final = _status_indexes(SCOPE_PERSONAL)
COMPANY_STATUS_INDEXES: Final = _status_indexes(SCOPE_COMPANY)


def memory_item(item: dict[str, Any]) -> dict[str, Any]:
    """A memory row as the keys' rewrite left it, but a ``gsi1pk`` naming anything but a status partition (under
    default's prefix) refuses (``unknown_status_index``): default's memories rank and list only through it, and a
    company memory only through a company status partition of a known status, as shared/memory_store.py
    ``status_partition`` writes it. A personal memory with no personal status partition of a known status refuses too
    (``unlisted_partition``), and so does a memory in any other ``MEM#`` partition: default's hard delete would never
    find that copy of a person's data. An event, a cursor or an import (not ``MEM#``) lists in no status partition."""
    index = item.get('gsi1pk')
    tail = str(index).split('#', 2)[-1] if index is not None else None
    source = str(item[copier.MIGRATED_FROM]['pk'])
    is_memory = source.startswith(MEMORY_PK_PREFIX)
    if tail is not None and (not is_memory or not tail.startswith(MEMORY_STATUS_INDEX)):
        raise copier.ItemRefused('memory', UNKNOWN_STATUS_INDEX)
    if is_memory and source != COMPANY_MEMORY_PK and not source.startswith(PERSONAL_MEMORY_PREFIX):
        raise copier.ItemRefused('memory', UNLISTED_PARTITION)
    if source == COMPANY_MEMORY_PK and tail is not None and tail not in COMPANY_STATUS_INDEXES:
        raise copier.ItemRefused('memory', UNKNOWN_STATUS_INDEX)
    # A person's memory sits in the status index only with both its keys (gsi1sk, its rank, too), and its partition
    # names its owner: without either, default's hard delete would never find the copy.
    if source.startswith(PERSONAL_MEMORY_PREFIX) and (
            tail not in PERSONAL_STATUS_INDEXES or item.get('gsi1sk') is None
            or not source.removeprefix(PERSONAL_MEMORY_PREFIX)):
        raise copier.ItemRefused('memory', UNLISTED_PARTITION)
    # Default's hard delete finds a memory's events by its ``memory_id`` (jobs/workspace_delete/sweeps.py), the orphan
    # check (``EventMemories``) by its sort key: they must agree, as shared/memory_store.py ``build_item`` writes them.
    sort_key = str(item[copier.MIGRATED_FROM]['sk'])
    if _is_memory_partition(source) and sort_key.startswith(MEMORY_SK_PREFIX) and (
            item.get('memory_id') != sort_key.removeprefix(MEMORY_SK_PREFIX)):
        raise copier.ItemRefused('memory', MEMORY_ID_MISMATCH)
    if source == IMPORT_PK and 's3_key' in item:
        item['s3_key'] = _import_page_key(item)
    # (8.00.00, W7b item 6) the citation index is rebuilt in default, never copied: the copy is not marked indexed, so
    # voc-retention's walk indexes it there (shared/review_citations.py).
    for mark in (CITATIONS_INDEXED, MEMORY_CITED):
        item.pop(mark, None)
    return item


#: A memory whose ``memory_id`` is not its sort key's id (shared/memory_store.py writes both from one id).
MEMORY_ID_MISMATCH: Final = 'memory_id_mismatch'
#: An import's record (shared/memory_store.py ``IMPORT_PK``), and its refusal when it names anything but its page.
IMPORT_PK: Final = memory_store.IMPORT_PK
UNKNOWN_IMPORT_KEY: Final = 'unknown_import_key'


def _import_page_key(item: Mapping[str, Any]) -> str:
    """7.436.00: an import record's ``s3_key`` in default, the key the ``memory-imports`` step copies its page to
    (migration_objects.py ``memory_import_key``), so no row of default names a key default does not hold; ItemRefused
    (``unknown_import_key``) for one naming anything but a page under ``memory-imports/``."""
    ws = str(item['pk']).removeprefix('WS#').removesuffix(f'#{IMPORT_PK}')
    key = item.get('s3_key')
    own = f'{memory_store.IMPORT_PREFIX}{item.get("sk")}.json'  # its own page in the deployment, by its id
    if key != own:
        raise copier.ItemRefused('memory', UNKNOWN_IMPORT_KEY)
    try:
        return objects.memory_import_key(ws, own)
    except ValueError as error:
        raise copier.ItemRefused('memory', UNKNOWN_IMPORT_KEY) from error


def conversations_item(item: dict[str, Any]) -> dict[str, Any]:
    """A conversation's row as the keys' rewrite left it, but a ``USER#`` with no sub (no listing key) refuses
    (``unlisted_partition``)."""
    _listed_or_refused('voc-conversations', 'conversations', item)
    return item


#: The engineering agents' scope (lambda/engineering/connectors/identity.py ``WORKSPACE``) as a key or a reference
#: begins with it before the cut-over: another row's partition (``WS#default#…``) or an object key (``ws/default/…``).
ENGINEERING_SCOPE_PREFIXES: Final = ('WS#default#', 'ws/default/')
ENGINEERING_SCOPE: Final = 'default'
#: A person's memory's reference rows' sort key: ``REF#{partition}`` (engineering/agent_memory/store.py).
MEMORY_REF_PREFIX: Final = 'REF#'
#: The attributes holding a bus message's JSON (bus/schema.py ``to_json``: compact, keys sorted): a ``MSG#`` row's
#: ``message`` (its ``ws`` and its ``refs.s3``) and an ``INBOX#`` row's ``refs`` (its ``s3``: runtime/delivery.py).
BUS_JSON_ATTRIBUTES: Final = ('message', 'refs')


def _rescoped_reference(text: str, ws: str) -> str:
    """``text`` naming ``ws`` when it begins with the engineering scope (``ENGINEERING_SCOPE_PREFIXES``); any other
    text as it is. Anchored: a run's goal, a summary or a memory's text that quotes ``ws/default/`` in the middle (a
    customer repository's own path) is the customer's content, never rewritten."""
    for old in ENGINEERING_SCOPE_PREFIXES:
        if text.startswith(old):
            return old.replace(ENGINEERING_SCOPE, ws) + text[len(old):]
    return text


def _rescoped(value: Any, ws: str) -> Any:
    """``value`` with each text that is a reference under the engineering scope naming ``ws`` instead, through maps,
    lists and sets (boto3 answers a string set as a ``set``); any other value as it is."""
    if isinstance(value, str):
        return _rescoped_reference(value, ws)
    if isinstance(value, Mapping):
        return {key: _rescoped(member, ws) for key, member in value.items()}
    if isinstance(value, set):
        return {_rescoped(member, ws) for member in value}
    if isinstance(value, list):
        return [_rescoped(member, ws) for member in value]
    return value


def _rescoped_bus_json(text: str, ws: str) -> str:
    """A bus message's JSON (``BUS_JSON_ATTRIBUTES``) with its ``ws`` and its object keys (``refs.s3``, or ``s3`` for
    an inbox row's refs) naming ``ws``; its summary and every other field as they are, and the text unchanged when
    nothing in it changes or it is no JSON object."""
    try:
        parsed = json.loads(text)
    except ValueError:
        return text
    if not isinstance(parsed, dict):
        return text
    changed = parsed.get('ws') == ENGINEERING_SCOPE
    if changed:
        parsed['ws'] = ws
    for holder in (parsed, parsed.get('refs')):
        if isinstance(holder, dict) and isinstance(holder.get('s3'), list):
            keys = [_rescoped(key, ws) for key in holder['s3']]
            changed = changed or keys != holder['s3']
            holder['s3'] = keys
    return json.dumps(parsed, separators=(',', ':'), sort_keys=True) if changed else text


def _rescoped_attribute(name: str, value: Any, ws: str) -> Any:
    if name == 'sk' and isinstance(value, str) and value.startswith(MEMORY_REF_PREFIX):
        return MEMORY_REF_PREFIX + _rescoped_reference(value[len(MEMORY_REF_PREFIX):], ws)
    if name in BUS_JSON_ATTRIBUTES and isinstance(value, str):
        return _rescoped_bus_json(value, ws)
    return _rescoped(value, ws)


def engineering_item(item: dict[str, Any]) -> dict[str, Any]:
    """An engineering row as default holds it (3g3-c Option A): its key under default's id (the engine's
    ``SOURCE_SCOPES``), and every reference under the old scope naming default's id instead: a value beginning with
    ``WS#default#`` or ``ws/default/`` (a person's memory's ``REF#{partition}`` rows and their sort key, which the
    erasure walks; a task's ``result_keys`` and ``spec.seed_key``; a checkpoint's ``restore_key``) and a bus
    message's ``ws`` and object keys. The readers keep only references under their own scope, so a copy left naming
    ``default`` would be dropped or walked in the wrong scope after the cut-over. Text that does not begin with the
    scope (a goal, a title, a summary quoting a repository's ``src/ws/default/…``) is never rewritten; a plain value
    that does begin with it is taken for a reference. ``migrated_from`` keeps the source's keys as they are. The
    copies name default's id (``ws_`` and 26), the form the engineering bus and key layout accept once the scope
    switch (7.395.00, bus/schema.py ``WS``) is in.

    A message's ``EVT#{event}`` marker keeps the source body's digest (conversation/store.py: a redelivery is told
    from a reused id by it). An event of before the cut-over names ``default`` and is appended under ``WS#default#``
    (``run_pk(message.ws, …)``), beside its own marker. The copy's marker is compared only when an event naming
    default's id carries an id the old scope used: a change-derived id (bus/publish.py ``change_event_id``: the
    board's, the coach's) whose publish is retried across the cut-over. That retry is told ``reused`` and dropped as
    other content, its rows already copied; M3's quiescence (no run in flight at the cut-over) is what closes it."""
    ws = str(item['pk']).split('#', 2)[1]
    return {name: value if name in copier.MIGRATION_ATTRIBUTES else _rescoped_attribute(name, value, ws)
            for name, value in item.items()}


COPY_TRANSFORMS: Final[Mapping[str, copier.Transform]] = {'settings': settings_item, 'participants': participants_item,
                                                          'participant_asks': participant_asks_item,
                                                          'user_contexts': objectives_item,
                                                          'watermarks': watermarks_item, 'memory': memory_item,
                                                          'email_intake': email_intake_item,
                                                          'conversations': conversations_item,
                                                          'engineering': engineering_item,
                                                          'projects': project_rules.projects_item,
                                                          'library': library_rules.library_item,
                                                          PERSONA_LIBRARY: row_objects.rewritten,
                                                          'radar': radar_rules.radar_item,
                                                          'agents': agent_rules.agents_item,
                                                          agent_rules.SEED_FAMILY: agent_rules.seed_item,
                                                          'board': board_rules.board_item,
                                                          boards_rules.FAMILY: boards_rules.boards_item,
                                                          'agent_runs': run_rules.runs_item,
                                                          **brief_rules.TRANSFORMS}

#: A conversation owned by someone default does not hold as a member (an account the pool no longer lists, or one
#: the members step has not added): their copy would be theirs in a workspace they cannot open. The step refuses
#: before the page's writes, and the report names no one.
OWNER_NOT_MEMBER: Final = 'owner_not_member'


def owners_are_members(store: Store, ws: str, by_family: Mapping[str, Sequence[Mapping[str, Any]]]) -> None:
    """ItemRefused (``owner_not_member``) when a page's conversation is owned by someone who is not default's member:
    the owner is the sub its listing row is keyed by (``conversations_item`` refused a partition with none already),
    one read per distinct owner on the page, before anything of it is written."""
    listings = (copier.listing_of('voc-conversations', 'conversations', row, ws)
                for row in by_family.get('conversations', ()))
    for sub in {str(listing['sk']) for listing in listings if listing is not None}:
        if not store.is_member(ws, sub):
            raise copier.ItemRefused('conversations', OWNER_NOT_MEMBER)


#: An event (``MEMEVT#{id}``) whose memory the deployment does not hold (a failed write's): default's hard delete finds
#: a memory's events from the memory (shared/memory_partitions.py), so its copy, whose ``actor`` is a person's
#: pseudonym, would be one it never deletes. The step refuses once a second read of the ids still misses it (a memory
#: written during the walk is found by it): an orphan that persists over a rerun is real, and removing it is the
#: owner's call.
ORPHAN_EVENT: Final = 'orphan_event'
#: The memory ids' read past its own cap (``MEMORY_IDS_MAX_PAGES``, not ``--max-pages``: a chunked ``--apply`` reads
#: them whole): never a part of them.
MEMORY_IDS_CAP: Final = 'memory_ids_cap'
MEMORY_IDS_MAX_PAGES = m1.MAX_PAGES  # not Final: a test lowers it

#: A step's whole-page rule: ItemRefused for a page it refuses, run after the families' transforms and before the
#: page's writes, in the dry run and with ``--apply`` alike.
PageGuard = Callable[[Mapping[str, Sequence[Mapping[str, Any]]]], None]


def _no_guard(_by_family: Mapping[str, Sequence[Mapping[str, Any]]]) -> None:
    return None


def page_guard(store: Store, step: str, ws: str, *, now: Callable[[], datetime] = m1.utc_now) -> PageGuard:
    """The step's page guard, built once per run: the conversations' members check (``owners_are_members``), the
    memory's events held to the deployment's memories (``EventMemories``, which reads their ids only when a page holds
    an event), the projects' rows held to the deployment's registries (``ProjectRegistries``), the review links' and
    the library's to theirs (``LinkRegistries``, ``LibraryRegistries``), the persona library's rows and avatars to
    P2's rules (``PersonaLibraryObjects``), the Radar's pages to no running scan (migration_radar.py
    ``scan_running``), the agents' owners to default's members (migration_agents.py ``owners_are_members``), the
    board's rows to the projects default holds (migration_board.py ``projects_held``), the feedback boards' rows to
    what default's listings reach (migration_feature_boards.py ``rows_reachable``); no check for any other step."""
    if step in REGISTERED_STEPS:
        return ProjectRegistries(store, ws, ROW_OBJECT_STEPS.get(step, frozenset()))
    if step in LIBRARY_STEPS:
        return LibraryRegistries(store, ws, now)
    built = STEP_GUARDS.get(step)
    return built(store, ws, now) if built is not None else _no_guard


#: The guards of one step each, built from the run's store, default's id and its clock (``page_guard``).
STEP_GUARDS: Final[Mapping[str, Callable[[Store, str, Callable[[], datetime]], PageGuard]]] = {
    'conversations': lambda store, ws, _now: partial(owners_are_members, store, ws),
    'memory': lambda store, _ws, _now: EventMemories(store),
    **{step: (lambda store, _ws, _now: LinkRegistries(store)) for step in LINK_STEPS},
    **{step: (lambda store, ws, _now: PersonaLibraryObjects(store, ws)) for step in PERSONA_LIBRARY_STEPS},
    AGENTS_STEP: lambda store, ws, _now: partial(agent_rules.owners_are_members, store.is_member, ws),
    BOARD_STEP: lambda store, ws, _now: partial(board_rules.projects_held, store.project_claim, ws),
    FEATURE_BOARDS_STEP: lambda store, _ws, _now: partial(
        boards_rules.rows_reachable, lambda key: store.read_source(FEATURE_REQUESTS_TABLE, key)),
    RADAR_STEP: lambda store, _ws, now: _radar_guard(store, RADAR_STEP, now),
    RADAR_REVIEWS_STEP: lambda store, _ws, now: _radar_guard(store, RADAR_REVIEWS_STEP, now),
}


def _radar_guard(store: Store, step: str, now: Callable[[], datetime]) -> PageGuard:
    """The Radar steps' page guards: no running scan (migration_radar.py ``scan_running``), and for the reviews every
    marker's review held by the deployment too (migration_radar_reviews.py ``page_guard``)."""
    def read_lock() -> Mapping[str, Any] | None:
        return store.read_source('voc-radar', radar_rules.LOCK_KEY)

    if step == RADAR_STEP:
        return partial(radar_rules.scan_running, now, read_lock)
    return partial(radar_review_rules.page_guard, now, read_lock, lambda key: store.read_source('voc-radar', key))


#: The library's one listing-index partition: its personas' (shared/project_keys.py ``persona_keys``). Its META has
#: none on purpose (shared/company_personas.py: no project list shows the library), so a META naming any, the
#: projects' ``TYPE#PROJECT`` included, refuses; and a persona naming any other (its ``#DOCUMENTS``) refuses too.
LIBRARY_PERSONAS_INDEX: Final = 'PROJECT#company_personas#PERSONAS'
LIBRARY_INDEX_REFUSED: Final = 'library_index_refused'


def check_library_index(row: Mapping[str, Any]) -> None:
    """The library's own listing-index rule, stricter than a project's (``LIBRARY_PERSONAS_INDEX``): ItemRefused
    (``library_index_refused``) for a ``META`` with any ``gsi1pk``, or a ``PERSONA#`` row with another than its
    personas' partition."""
    index, sk = row.get('gsi1pk'), str(row.get('sk', ''))
    if sk == 'META' and index is not None:
        raise copier.ItemRefused(PERSONA_LIBRARY, LIBRARY_INDEX_REFUSED)
    if sk.startswith('PERSONA#') and index not in (None, LIBRARY_PERSONAS_INDEX):
        raise copier.ItemRefused(PERSONA_LIBRARY, LIBRARY_INDEX_REFUSED)


class _RowObjectMoves:
    """What a step's guard that gathers its rows' objects holds: the page's ``moves`` by family, and the raw bucket's
    name, read once, on the first page that needs it."""

    def __init__(self, store: Store, ws: str) -> None:
        self._store, self._ws = store, ws
        self._bucket: str | None = None
        self.moves: dict[str, list[row_objects.Move]] = {}

    def _raw_bucket(self) -> str:
        if self._bucket is None:
            self._bucket = self._store.raw_bucket_name()
        return self._bucket


class PersonaLibraryObjects(_RowObjectMoves):
    """The company persona library's step's guard: P1's and P2's row rules without the registry pass (the library is a
    fixed container, never registered nor claimed). Every row of the page is held to the projects' listing index
    (migration_projects.py ``check_listing_index``: ``META`` has none, a persona its own ``#PERSONAS``) and to the
    objects the step follows (``check_objects``: an avatar at a row's top level, nothing deeper), and its avatar is
    gathered (migration_row_objects.py ``moves_of``, refusing what the copy cannot follow: another bucket, a key that
    is not plain, an avatar outside its own persona's folder), before anything of the page is written. A refusal names
    the library's family; each move is the library's (a stop of its copy names it too). The raw bucket is read once,
    on the first page that holds a row."""

    def __call__(self, by_family: Mapping[str, Sequence[Mapping[str, Any]]]) -> None:
        self.moves = {}  # never a page's moves left from another: set only once this page passed
        moves: dict[str, list[row_objects.Move]] = {}
        for name, rows in by_family.items():
            for row in rows:
                check_library_index(row)  # the library's own rule first: no project list may show it
                try:
                    project_rules.check_listing_index(row)
                    project_rules.check_objects(row, follows_objects=True)
                    found = row_objects.moves_of(row, self._ws, self._raw_bucket())
                except REFUSALS as refused:
                    raise copier.ItemRefused(name, refused.reason) from refused
                moves.setdefault(name, []).extend(replace(move, family=name) for move in found)
        self.moves = moves


class LibraryRegistries:
    """The documents library's step's guard (P4): each page's rows held to the deployment's items the page names
    (each one's ``ITEM#`` row, a consistent get, under the page's lock in ``--apply``: migration_library.py
    ``page_library``, never the whole ``LIBRARY`` partition) at the run's clock (an item's window), every row through
    migration_library.py ``check_row`` before anything of the page is written. What it read is the page's
    (``items``), from which ``_register_library`` puts each passage's item row in default before the passage; and the
    page's objects (``moves``: each item's original and text, migration_library.py ``moves_of``) but for the items an
    earlier page of the run moved as they stand now (``moved``, by migration_library.py ``state_of``, marked once a
    page is recorded: an item's rows span many pages, its objects are copied and counted once a run, again only if it
    changed meanwhile). Every stop ends the run (``_copy_families``), so a page is never retried within one and the
    set never names a page that did not finish. Nothing is read for a page with no row of the library."""

    def __init__(self, store: Store, ws: str, now: Callable[[], datetime]) -> None:
        self._store, self._ws, self._now = store, ws, now
        self.items: Mapping[str, Mapping[str, Any]] | None = None
        self.moves: dict[str, list[row_objects.Move]] = {}
        self.moved: set[tuple[str, str, str, str]] = set()  # each item as it stood (migration_library.py state_of)
        self._page_items: list[tuple[str, str, str, str]] = []

    def __call__(self, by_family: Mapping[str, Sequence[Mapping[str, Any]]]) -> None:
        self.items, self.moves, self._page_items = None, {}, []  # set only once this page passed
        if not any(by_family.values()):
            self.items = {}
            return
        named = {name: library_rules.page_items(family) for name, family in by_family.items()}
        items = library_rules.page_library((item for ids in named.values() for item in ids),
                                           lambda key: self._store.read_source(PROJECTS_TABLE, key))
        now = self._now()
        moves: dict[str, list[row_objects.Move]] = {}
        page_states: list[tuple[str, str, str, str]] = []
        for name, family in by_family.items():
            for row in family:
                library_rules.check_row(row, items, now)
            states = [library_rules.state_of(item, items[item]) for item in named[name]]
            moves[name] = [move for state in states if state not in self.moved
                           for move in library_rules.moves_of(state[0], self._ws)]
            page_states += states
        self.items, self.moves, self._page_items = items, moves, page_states

    def recorded(self) -> None:
        """The page is recorded: its items' objects are this run's, never moved again by a later page."""
        self.moved.update(self._page_items)


def _library_read(step: str, guard: PageGuard) -> Mapping[str, Mapping[str, Any]] | None:
    """The items a library step's guard read for this page (``LIBRARY_STEPS``), None for any other step; ItemRefused
    (``registries_unread``) when the step's guard read none: it fails closed, as a registered step does."""
    if step not in LIBRARY_STEPS:
        return None
    items = guard.items if isinstance(guard, LibraryRegistries) else None
    if items is None:
        raise copier.ItemRefused(library_rules.FAMILY, REGISTRIES_UNREAD)
    return items


def _registry_writes(store: Store) -> dict[str, Callable[[Mapping[str, Any]], Any]]:
    """The two writes a registration needs in default's voc-projects: a put only if absent, and a consistent read."""
    return {'put_new': lambda item: store.put_copy(PROJECTS_TABLE, item),
            'existing': lambda item: store.read_copy(PROJECTS_TABLE, item)}


def _count_registered(counts: copier.Counts, done: copier.Registered) -> None:
    counts.listed += done.put
    counts.listed_already += done.already


def _register_library(store: Store, ws: str, at: str, rows: Sequence[Mapping[str, Any]],
                      items: Mapping[str, Mapping[str, Any]], counts: copier.Counts) -> None:
    """A library step's page: each passage's item row put in default before the passages (migration_library.py
    ``register_page``), counted as listings are."""
    def copy_of(row: Mapping[str, Any]) -> dict[str, Any]:
        return library_rules.library_item(copier.copied_item(row, PROJECTS_TABLE, library_rules.FAMILY, ws, at))

    _count_registered(counts, library_rules.register_page(rows, items, copy_of, **_registry_writes(store)))


class LinkRegistries:
    """The review links' step's guard (P3): each page's rows held to the deployment's link registry (voc-projects'
    ``DOCSHARE_IDS``, the backfill's own rows left out), its project registry's ids, and which of the projects the
    page's links name the deployment deleted (each one's ``META`` read once, strongly consistent: a tombstone or none,
    shared/project_writes.py ``is_project_tombstone``), every row through migration_links.py ``check_row`` before
    anything of the page is written. Read with each page (under its lock in ``--apply``), so a long walk judges fresh
    ones: pages x (the two registries + a META per project the page's links name) reads, accepted for this one-off
    operator step; nothing for a page with no row of the family. What it read is the page's (``state``), from which
    ``_register_links`` puts each link's registry row in default before the link."""

    def __init__(self, store: Store) -> None:
        self._store = store
        self.state: link_rules.LinkState | None = None

    def __call__(self, by_family: Mapping[str, Sequence[Mapping[str, Any]]]) -> None:
        self.state = None  # never a page's state left from another: set only once this page passed
        if not any(by_family.values()):
            self.state = link_rules.LinkState({}, frozenset(), frozenset())
            return
        store = self._store
        projects = frozenset(str(row['sk']) for row in store.query_partition(PROJECTS_TABLE,
                                                                              project_rules.PROJECT_REGISTRY_PK))
        links = link_rules.registry(store.query_partition(PROJECTS_TABLE, link_rules.LINK_REGISTRY_PK))
        # Only the projects this page's links name: a row is judged by its own link's project alone (check_row).
        named = link_rules.linked_projects((row for rows in by_family.values() for row in rows), links)
        deleted = frozenset(project for project in named
                            if project in projects and _deleted_in_the_deployment(store, project))
        state = link_rules.LinkState(links, projects, deleted)
        for rows in by_family.values():
            for row in rows:
                link_rules.check_row(row, state)
        self.state = state


def _deleted_in_the_deployment(store: Store, project: str) -> bool:
    """Whether the deployment deleted ``project``: its ``META`` a tombstone (shared/project_writes.py
    ``is_project_tombstone``), or gone."""
    meta = store.read_source(PROJECTS_TABLE, project_meta_key(project, workspace=None))  # deployment: the source's
    return meta is None or is_project_tombstone(dict(meta))


def _links_read(step: str, guard: PageGuard) -> link_rules.LinkState | None:
    """The link registry a link step's guard read for this page (``LINK_STEPS``), None for any other step;
    ItemRefused (``registries_unread``) when the step's guard read none: it fails closed, as a registered step does."""
    if step not in LINK_STEPS:
        return None
    state = guard.state if isinstance(guard, LinkRegistries) else None
    if state is None:
        raise copier.ItemRefused(link_rules.FAMILY, REGISTRIES_UNREAD)
    return state


def _register_links(store: Store, ws: str, at: str, rows: Sequence[Mapping[str, Any]], state: link_rules.LinkState,
                    counts: copier.Counts) -> None:
    """A link step's page: each link's registry row put in default before the rows (migration_links.py
    ``register_links``), counted as listings are (``listed``, ``listed_already``: for docshares, as for the projects
    step's registries, the rows put before the page, which the Scan then counts ``already``)."""
    def copy_of(row: Mapping[str, Any]) -> dict[str, Any]:
        return copier.copied_item(row, PROJECTS_TABLE, link_rules.FAMILY, ws, at)

    _count_registered(counts, link_rules.register_links(rows, state.links, copy_of, **_registry_writes(store)))


class ProjectRegistries(_RowObjectMoves):
    """The projects' steps' guard (P1): each page's rows held to the deployment's two project registries
    (voc-projects' ``PROJECT_IDS`` and ``COMMENT_SERIES_IDS``), read whole with each page (strongly consistent, under
    the page's lock in ``--apply``, so a long walk judges fresh ones), every row through migration_projects.py
    ``check_row`` and every project the page needs through its claim (``check_claims``), before anything of the page
    is written: ItemRefused. The registries it read are the page's (``found``), which ``_register`` puts in default
    before the page's rows. For a step whose rows name objects it copies (``ROW_OBJECT_STEPS``, P2), each row's
    objects too (migration_row_objects.py ``moves_of``, refusing what the copy cannot follow), the page's ``moves`` by
    family, in the page's order; a family whose objects the step does not copy refuses every object reference
    (``check_row``'s ``follows_objects``: ``project_links`` copies none). The raw bucket is read once, on the first
    page that holds such a row."""

    def __init__(self, store: Store, ws: str, object_families: frozenset[str] = frozenset()) -> None:
        super().__init__(store, ws)
        self._object_families = object_families
        self.found: project_rules.Registries | None = None

    def __call__(self, by_family: Mapping[str, Sequence[Mapping[str, Any]]]) -> None:
        self.found, self.moves = None, {}  # never a page's state left from another: set only once this page passed
        if not any(by_family.values()):  # nothing to judge or register (a page of another family): no read
            self.found = project_rules.Registries({}, {})
            return
        store = self._store
        found = project_rules.registries(store.query_partition(PROJECTS_TABLE, project_rules.PROJECT_REGISTRY_PK),
                                         store.query_partition(PROJECTS_TABLE, project_rules.SERIES_REGISTRY_PK))
        moves: dict[str, list[row_objects.Move]] = {}
        for name, rows in by_family.items():
            follows = name in self._object_families
            for row in rows:
                project_rules.check_row(row, found, follows_objects=follows)
                if follows:
                    moves.setdefault(name, []).extend(row_objects.moves_of(row, self._ws, self._raw_bucket()))
            project_rules.check_claims(project_rules.page_projects(rows, found), self._ws, store.project_claim)
        self.found, self.moves = found, moves


#: A registered step's page whose registries its guard did not read (another guard than ``ProjectRegistries``): never
#: copied, as its rows would be copies default's hard delete cannot find.
REGISTRIES_UNREAD: Final = 'registries_unread'


def _registries_read(step: str, guard: PageGuard) -> project_rules.Registries | None:
    """The registries a registered step's guard read for this page (``REGISTERED_STEPS``), None for any other step;
    ItemRefused (``registries_unread``) when the step's guard read none: a registered step fails closed."""
    if step not in REGISTERED_STEPS:
        return None
    found = guard.found if isinstance(guard, ProjectRegistries) else None
    if found is None:
        raise copier.ItemRefused(project_rules.FAMILY, REGISTRIES_UNREAD)
    return found


def _register(store: Store, ws: str, at: str, rows: Sequence[Mapping[str, Any]], found: project_rules.Registries,
              counts: copier.Counts) -> None:
    """A registered step's page: each row's registry rows put in default before the rows (migration_projects.py
    ``register_page``), counted as listings (``listed``: put by this run, ``listed_already``: there)."""
    def copy_of(row: Mapping[str, Any]) -> dict[str, Any]:
        return project_rules.projects_item(copier.copied_item(row, PROJECTS_TABLE, project_rules.FAMILY, ws, at))

    writes = project_rules.RegistryWrites(
        put_together=lambda item, project, claimed_at: store.put_registered(item, project, ws, claimed_at),
        claim_of=store.project_claim,
        put_claim=lambda project, claimed_at: store.put_claim(project, ws, claimed_at),
        put_new=lambda item: store.put_copy(PROJECTS_TABLE, item),
        existing=lambda item: store.read_copy(PROJECTS_TABLE, item),
        same=copier.same_or_ours)
    done = project_rules.register_page(rows, found, ws, copy_of, writes)
    counts.listed += done.put
    counts.listed_already += done.already


class EventMemories:
    """The memory step's guard: each page's events held to the deployment's memory ids. The ids are read when a page
    first holds an event (a finished step's rerun walks no page and reads nothing), and once more on a miss before the
    step refuses (``orphan_event``): the deployment keeps writing while M2 walks."""

    def __init__(self, store: Store) -> None:
        self._store = store
        self._ids: frozenset[str] | None = None

    def __call__(self, by_family: Mapping[str, Sequence[Mapping[str, Any]]]) -> None:
        events = _event_memory_ids(by_family.get('memory', ()))
        if not events:
            return
        if self._ids is None or not events <= self._ids:
            self._ids = self._read()
        if not events <= self._ids:
            raise copier.ItemRefused('memory', ORPHAN_EVENT)

    def _read(self) -> frozenset[str]:
        ids = memory_ids(self._store, MEMORY_IDS_MAX_PAGES)
        if ids is None:
            raise copier.ItemRefused('memory', MEMORY_IDS_CAP)
        return ids


def _event_memory_ids(rows: Iterable[Mapping[str, Any]]) -> frozenset[str]:
    """The memory ids the page's events (``MEMEVT#{id}``) name."""
    pks = (str(row.get('pk', '')) for row in rows)
    return frozenset(pk.removeprefix(EVENT_PK_PREFIX) for pk in pks if pk.startswith(EVENT_PK_PREFIX))


def memory_ids(store: Store, max_pages: int) -> frozenset[str] | None:
    """The ids of the deployment's memories (``MEM#company`` and ``MEM#user#{sub}`` / ``MEM#{id}``,
    shared/memory_store.py), from one walk of voc-memory; None past ``max_pages`` pages."""
    ids: set[str] = set()
    cursor: Mapping[str, Any] | None = None
    for _page in range(max_pages):
        items, cursor = store.scan_page('voc-memory', cursor)
        ids.update(str(item['sk']).removeprefix(MEMORY_SK_PREFIX) for item in items
                   if _is_memory_partition(str(item.get('pk', '')))
                   and str(item.get('sk', '')).startswith(MEMORY_SK_PREFIX))
        if cursor is None:
            return frozenset(ids)
    return None


def _is_memory_partition(pk: str) -> bool:
    return pk == COMPANY_MEMORY_PK or pk.startswith(PERSONAL_MEMORY_PREFIX)

#: The feedback family's refusals (``feedback_item``), each a fixed code, the item never copied as it is.
NOT_A_FEEDBACK_ITEM: Final = 'not_a_feedback_item'
INDEX_ATTRIBUTE_MISSING: Final = 'index_attribute_missing'
ITEM_DAY_UNKNOWN: Final = 'item_day_unknown'
BEFORE_FIRST_WALK_DAY: Final = 'before_first_walk_day'
OBJECT_OUTSIDE_BUCKET: Final = 'object_outside_bucket'
OBJECT_UNPLACED: Final = 'object_unplaced'
OBJECT_LEFT_BEHIND: Final = 'object_left_behind'
#: A link whose object is in neither place: no copy in default and no deployment object to copy it from.
OBJECT_MISSING: Final = 'object_missing'
#: The object links a feedback item holds: its archive or whole file, and the files it was also in.
LINKED_FILES: Final = 'also_in_files'
#: The processor's channel for an item stored without one (lambda/processor/handler.py ``source_channel``).
UNKNOWN_CHANNEL: Final = 'unknown'


@dataclass(frozen=True)
class FeedbackCopy:
    """What the feedback family's rule reads beyond the item: the raw data bucket's name, default's first walk day
    (the day before its backdated ``created_at``: an erasure's and the hard delete's day walks of default start no
    earlier), and ``ready``, which makes sure a link's object has its copy in default (``_object_ready``)."""

    bucket: str
    first_day: str
    ready: Callable[[str, str], None]


def feedback_item(item: dict[str, Any], *, context: FeedbackCopy) -> dict[str, Any]:
    """The feedback family's rule (docs/multi-workspace.md, the row families' "Feedback items"): each item as the keys'
    rewrite left it (``pk`` and the five index partitions under default's prefix), its object links rewritten to their
    copies (``s3_raw_uri`` and each of ``also_in_files``: shared/retention.py ``migration_copy_key``, the key
    7.386.00's and 7.388.00's erasure reach follows), each copy made first when it is missing (``context.ready``: the
    deployment keeps serving while M2 runs, so an item may link an object written after the object copy's walk passed
    its key). An item stored before gsi4 and gsi5 were re-keyed may lack ``gsi4pk`` or ``gsi5pk``: the copy writes
    them as the processor does (``FEEDBACK#{id}``, ``CHANNEL#{channel or unknown}``). ItemRefused, the item never
    copied, for: a row of a ``SOURCE#`` partition that is not a ``FEEDBACK#`` item; one whose ``date`` is not a day,
    or is before default's first walk day, or whose ``gsi1pk`` is not that day's (no walk of default would reach it);
    and a link to another bucket or a folder, one outside ``raw/`` and ``silver/``, one under the S3 import originals
    left at the old keys (M2g2's ``LEFT_BEHIND``), or one whose object is in neither place (``object_missing``)."""
    if not str(item.get('sk', '')).startswith(FEEDBACK_SK_PREFIX):
        raise copier.ItemRefused('feedback', NOT_A_FEEDBACK_ITEM)
    scope = WorkspaceScope(str(item['pk']).split('#', 2)[1])
    if is_moved_original(item):
        return {**item, **_rekey_links(item, scope), **_object_links(item, scope, context)}
    day = item.get('date')
    if not isinstance(day, str) or parse_iso_date(day[:10]) is None:
        raise copier.ItemRefused('feedback', ITEM_DAY_UNKNOWN)
    if day[:10] < context.first_day:
        raise copier.ItemRefused('feedback', BEFORE_FIRST_WALK_DAY)
    if item.get('gsi1pk') != date_partition(scope, day[:10]):
        # Default's hard delete and its erasure walk gsi1 by day: an item not on its own day's partition is never met.
        raise copier.ItemRefused('feedback', INDEX_ATTRIBUTE_MISSING)
    return {**item, **_filled_indexes(item, scope), **_rekey_links(item, scope), **_object_links(item, scope, context)}


def _object_links(item: Mapping[str, Any], scope: WorkspaceScope, context: FeedbackCopy) -> dict[str, Any]:
    """The item's object links rewritten to their copies (``s3_raw_uri`` and each of ``also_in_files``)."""
    rewritten: dict[str, Any] = {}
    if item.get('s3_raw_uri') is not None:
        rewritten['s3_raw_uri'] = _copied_uri(item['s3_raw_uri'], scope, context)
    links = item.get(LINKED_FILES)
    if links is not None:
        copied = [_copied_uri(uri, scope, context) for uri in links]
        rewritten[LINKED_FILES] = set(copied) if isinstance(links, (set, frozenset)) else copied
    return rewritten


def _rekey_links(item: Mapping[str, Any], scope: WorkspaceScope) -> dict[str, Any]:
    """(8.00.00, G22/G23) The feedback re-key's links between a copy and its moved original (``rekey_of``,
    ``rekeyed_to``: shared/feedback_rekey.py), their ``pk`` under default's prefix as the keys' rewrite puts the item's
    own. A moved original holds no index key and no day partition: it is copied as it is, beside its copy, so default
    holds both as the deployment did (its hard delete reaches it through its copy)."""
    rewritten: dict[str, Any] = {}
    for name in (REKEY_OF, REKEYED_TO):
        link = item.get(name)
        if isinstance(link, Mapping) and isinstance(link.get('pk'), str):
            rewritten[name] = {**link, 'pk': scope.prefix + str(link['pk'])}
    return rewritten


def _filled_indexes(item: Mapping[str, Any], scope: WorkspaceScope) -> dict[str, Any]:
    """``gsi4pk``, ``gsi5pk`` and (8.00.00) ``gsi6pk`` / ``gsi6sk`` where the item stored none (an empty one is
    default's prefix alone after the keys' rewrite), as the processor writes them in a workspace
    (shared/feedback_partitions.py, shared/review_date_index.py); ItemRefused for an item without a ``feedback_id`` to
    key gsi4 by."""
    filled: dict[str, Any] = {}
    gsi4, gsi5 = item.get(FEEDBACK_ID_INDEX_PARTITION), item.get(CHANNEL_INDEX_PARTITION)
    if not isinstance(gsi4, str) or not gsi4.removeprefix(scope.prefix):
        feedback_id = item.get('feedback_id')
        if not isinstance(feedback_id, str) or not feedback_id:
            raise copier.ItemRefused('feedback', INDEX_ATTRIBUTE_MISSING)
        filled[FEEDBACK_ID_INDEX_PARTITION] = feedback_id_partition(scope, feedback_id)
    if not isinstance(gsi5, str) or not gsi5.removeprefix(scope.prefix):
        filled[CHANNEL_INDEX_PARTITION] = channel_partition(scope, str(item.get('source_channel') or UNKNOWN_CHANNEL))
    gsi6 = item.get(REVIEW_DATE_INDEX_PARTITION)
    if not isinstance(gsi6, str) or not gsi6.removeprefix(scope.prefix):
        # (8.00.00) an item the review-date backfill had not reached yet: keyed as the processor keys one.
        filled.update(item_index_keys(item, scope))
    return filled


def _copied_uri(uri: object, scope: WorkspaceScope, context: FeedbackCopy) -> str:
    """The ``s3://`` URI of ``uri``'s object's copy in default, made first when missing, or ItemRefused
    (``feedback_item``)."""
    key = uri_key(uri, context.bucket)
    if key is None:
        raise copier.ItemRefused('feedback', OBJECT_OUTSIDE_BUCKET)
    copied = migration_copy_key(key, scope)
    if copied is None:
        raise copier.ItemRefused('feedback', OBJECT_UNPLACED)
    if objects.left_behind(key):
        raise copier.ItemRefused('feedback', OBJECT_LEFT_BEHIND)
    context.ready(key, copied)
    return f's3://{context.bucket}/{copied}'


def _object_ready(store: Store, ws: str, key: str, copied: str, *, apply: bool, renew: Callable[[], None],
                  seen: set[str], inline: list[str]) -> None:
    """Make sure the deployment's object at ``key`` has its copy at ``copied`` in default: there already (a HEAD) and
    matching its source (``store.copy_matches``: size, kept headers, tags), or, with ``apply``, copied now by the
    object copy's own engine under the page's hold (``store.copy_object``, the hold renewed before each write; noted
    in ``inline``); a dry run only checks the deployment's object is there. ItemRefused ``object_missing`` when it is
    in neither place; the object copy's own stops (ObjectRefused for a key it cannot place, ObjectDiffers,
    ObjectChanged) as they are. Each key is looked at once in ``seen``'s span (a page; a dry run's whole walk)."""
    if copied in seen:
        return
    family = 'raw' if key.startswith('raw/') else 'silver'
    try:
        objects.copy_key(ws, key)  # the object copy's own placement: a key it cannot place refuses here too
    except ValueError as error:
        raise objects.ObjectRefused(family) from error
    if store.object_copied(copied):
        # A copy already there (the objects walk's, or one an earlier run of this step wrote and then stopped on) is
        # linked only once it is checked as the copy's read-back checks a new one.
        store.copy_matches(family, key, copied)
    else:
        listed = store.object_listed(key)
        if listed is None:
            raise copier.ItemRefused('feedback', OBJECT_MISSING)
        if apply and store.copy_object(ws, family, listed, renew).outcome == objects.COPIED:
            inline.append(copied)  # one found equal at the key (a 412) is no copy of this run's
    seen.add(copied)


def _not_held() -> None:
    """A dry run's renewal: it holds no lock and writes nothing."""


def _object_not_checked(_key: str, _copied: str) -> None:
    """A link's object left unlooked at (M3's last check: its rows' digests need the link alone; the objects are the
    read-back's, migration_readback.py)."""


def _transforms(store: Store, ws: str, *, apply: bool = False, renew: Callable[[], None] = _not_held,
                inline: list[str] | None = None, objects_checked: bool = True) -> dict[str, copier.Transform]:
    """Each family's rule for a walk (or a page, with ``apply``) into ``ws``: ``COPY_TRANSFORMS``, and the feedback
    family's and the Radar reviews' with what they read (``FeedbackCopy``), read when the first item comes, each link's
    object looked at once (never, without ``objects_checked``: the link rewritten, its object judged elsewhere); the
    objects they copy now are noted in ``inline``."""
    read: list[FeedbackCopy] = []
    seen: set[str] = set()
    noted = inline if inline is not None else []

    def context() -> FeedbackCopy:
        if not read:
            ready = (partial(_object_ready, store, ws, apply=apply, renew=renew, seen=seen, inline=noted)
                     if objects_checked else _object_not_checked)
            read.append(_feedback_copy(store, ws, ready))
        return read[0]

    def feedback(item: dict[str, Any]) -> dict[str, Any]:
        return feedback_item(item, context=context())

    def copied_review_uri(uri: object) -> str:
        # A review's links follow the feedback items' rule (``_copied_uri``: default's copy, made first when missing),
        # its refusal named the reviews' family (caught here, by this module's own engine class).
        try:
            return _copied_uri(uri, WorkspaceScope(ws), context())
        except copier.ItemRefused as refused:
            raise radar_review_rules.Refused(refused.reason) from refused

    def reviews(item: dict[str, Any]) -> dict[str, Any]:
        return radar_review_rules.review_row(item, copied_uri=copied_review_uri)

    people = partial(audit_people.audit_item, person_sub=audit_people.cached_lookup(store.person_sub))
    return {**COPY_TRANSFORMS, 'feedback': feedback, RADAR_REVIEWS: reviews, audit_people.FAMILY: people}


def _feedback_copy(store: Store, ws: str, ready: Callable[[str, str], None]) -> FeedbackCopy:
    """The feedback rule's context: the raw data bucket, default's first walk day from its ``created_at`` (ItemRefused
    ``first_day_unknown`` when default's META holds none: never a walk that might miss an item), and ``ready``."""
    created = parse_iso_date(str(store.created_at(ws) or '')[:10])
    if created is None:
        raise copier.ItemRefused('feedback', FIRST_DAY_UNKNOWN)
    return FeedbackCopy(store.raw_bucket_name(), (created - timedelta(days=1)).isoformat(), ready)


WOULD_COPY: Final = 'would_copy'
COPIED: Final = 'copied'
MORE_PAGES: Final = 'more_pages'
FAMILY_DIFFERS: Final = 'family_differs'
#: M3's delta pass reached a gone copy whose delete or expiry is not built (a ``delete`` or ``expire`` family outside
#: ``GONE_APPLIED``): refused by name, never a walk reported done that did not walk. Since 7.543.00 every such family
#: is built, so it guards one placed later.
DELTA_NOT_BUILT: Final = 'delta_not_built'
#: An item of the step's families whose partition attribute already names a workspace (never copied).
ITEM_NAMES_WORKSPACE: Final = 'item_names_workspace'
#: A dry run's walk that did not end within ``--max-pages`` (raise it): never a part count.
PAGE_CAP: Final = 'page_cap'
#: The step's table is one the deployment may leave out and has not (voc-engineering): nothing to copy, nothing kept.
TABLE_NOT_DEPLOYED: Final = 'table_not_deployed'
#: The engineering row steps (3g3-c Option A's rest, slice 2b; TENETS.md D5): refused, dry run too, until voc-retention
#: carries -c migrationDefault naming default's id (lib/utils/migration-default.ts), since until then an erasure by
#: email walks only the originals and would miss the copies. Deploy with the flag, then run the step again.
ERASURE_NOT_READY: Final = 'erasure_not_ready'
ERASURE_GATED_STEPS: Final = frozenset({'engineering', 'engineering-agents'})
#: (8.00.00, W7b) The ``briefs`` step, refused (a dry run too) until voc-retention's backfill indexed every brief
#: written before 8.00.00 (jobs/retention/brief_backfill.py: the first phase of every erasure and window, started by
#: the daily window): a copied brief without index rows would be out of an erasure's reach in default.
BRIEF_CITATIONS_NOT_INDEXED: Final = 'brief_citations_not_indexed'
BRIEFS_STEP: Final = 'briefs'
#: voc-retention's variables that name the id its erasure walks besides ``default`` (LOCKSTEP with
#: lib/utils/migration-default.ts ``MIGRATION_DEFAULT_ENV`` and lambda/shared/engineering_scope.py's variable) and its
#: function's base name (lib/utils/function-names.ts ``RETENTION_FUNCTION_BASE_NAME``).
MIGRATION_DEFAULT_ENV: Final = 'MIGRATION_DEFAULT_WORKSPACE'
ENGINEERING_WORKSPACE_ENV: Final = 'ENGINEERING_WORKSPACE'
RETENTION_FUNCTION: Final = 'voc-retention'
#: (7.589.00) E2's objects step, held until the engineering bucket's erasure was built (the owner's "Build it first";
#: 7.582.00 and 7.589.00), is gated as the engineering rows' steps are: refused ``ERASURE_NOT_READY``, a dry run too,
#: until voc-retention walks default's id (``erasure_reach``), so an erasure by email reaches the copies it makes.


def copy_step(step: str) -> Callable[..., dict[str, Any]]:
    """The run of one copy step (``COPY_STEPS``), as ``STEP_RUNS`` calls a step."""
    def run(store: Store, dry_run: Callable[[], Mapping[str, Any]], *, apply: bool, holder: str,
            now: Callable[[], datetime], max_pages: int = m1.MAX_PAGES) -> dict[str, Any]:
        report = Reporter(step, apply, now)
        found = _own_default_ready(store, report, dry_run)
        if not isinstance(found, str):
            return found
        table, names = COPY_STEPS[step]
        guard = page_guard(store, step, found, now=now)
        if not store.has_table(table):
            # Nothing walked and no checkpoint written: a deploy that adds the table later is copied by a rerun.
            return report(m1.READY, outcome=TABLE_NOT_DEPLOYED, workspace_id=found)
        if (step in ERASURE_GATED_STEPS and store.has_table(COPY_STEPS['engineering'][0])
                and found not in store.erasure_reach()):
            return report(m1.REFUSED, reason=ERASURE_NOT_READY, workspace_id=found)
        if step == BRIEFS_STEP and not store.brief_citations_indexed():
            return report(m1.REFUSED, reason=BRIEF_CITATIONS_NOT_INDEXED, workspace_id=found)
        if step in (FEEDBACK_STEP, RADAR_REVIEWS_STEP) and not _objects_walk_done(store, found):
            # The items' objects are the object copy's to copy: this step copies only those written since its walk, so
            # a page never holds the lock while it copies a whole bucket (the dry run refuses too, as --apply would).
            return report(m1.REFUSED, reason=OBJECTS_NOT_DONE, workspace_id=found)
        if not apply:  # the dry run refuses what --apply would, before it writes, as it names it
            seen: dict[str, int] = {'would_copy': 0, 'missing': 0}  # the row objects (P2), each looked at once

            def count() -> dict[str, int] | None:
                counted = _count_only(store, table, names, found, max_pages, guard, seen, step=step)
                checked = DRY_AFTER_COPY.get(step)
                if counted is not None and checked is not None:
                    checked(store, found)  # what --apply's own final action would refuse, after the walk too
                return counted

            return _dry_run(report, found, count,
                            _PAGE_STOPS, _stopped_fields,
                            shown={'objects': seen} if step in ROW_OBJECT_STEPS else {})
        # The lock is taken per page inside the walk, never for the whole step (_held_for_a_page).
        return _recorded(store, holder, report, lambda: _after_copy(
            store, step, found, holder, _copy_families(store, step, found, holder, report, now, max_pages, guard)))
    return run


def _after_copy(store: Store, step: str, ws: str, holder: str, result: dict[str, Any]) -> dict[str, Any]:
    """The step's report, after its own final action (``AFTER_COPY``) when it has one and its walk ended (``copied``);
    any other outcome (more pages, a stop) as it is: the action waits for the walk's end."""
    after = AFTER_COPY.get(step)
    if after is None or (result.get('status'), result.get('outcome')) != (m1.READY, COPIED):
        return result
    return after(store, ws, holder, result)


def _rebuild_board_audience(store: Store, ws: str, holder: str, result: dict[str, Any]) -> dict[str, Any]:
    """B5: default's board audience rebuilt from the copies in default of the deployment's listed boards, each read by
    key, strongly consistent (migration_feature_boards.py ``rebuild_audience``: never default's listing index), under
    one hold of the migration lock, default read again under it first; the report says
    what it did (``board_audience``: ``rebuilt``, ``unchanged``, ``no_boards``) and which listed boards default holds
    no copy of yet, left out of the row (``boards_without_copy``, their ids: only narrower; M3's delta copies them and
    rebuilds it). A rerun, its walk done, does it again and writes nothing when the row there says the same. A stop is
    the step's (refused or an error), its copies kept."""
    lock = LockState()
    outcome: list[tuple[str, list[str]]] = []

    scope = WorkspaceScope(ws)

    def rebuild() -> None:
        _still_migrating(store, ws)
        ids = boards_rules.listed_board_ids(store.deployment_boards())
        outcome.append(boards_rules.rebuild_audience(
            ids, lambda board_id: store.read_source(FEATURE_REQUESTS_TABLE, board_key(board_id, workspace=scope)),
            store.board_audience(ws), lambda row: store.write_board_audience(ws, row)))

    def stop(status: str, **more: Any) -> dict[str, Any]:
        copied = {name: value for name, value in result.items() if name != 'outcome'}
        return {**copied, 'status': status, **more, **lock.shown()}

    try:
        stopped = _held_or_stopped(store, holder, rebuild, lock, stop)
    except REFUSALS as refused:
        return stop(m1.REFUSED, **_refusal_fields(refused))
    if stopped is not None:
        return stopped
    done, missing = outcome[0]
    return {**result, 'board_audience': done, BOARDS_WITHOUT_COPY: missing, **lock.shown()}


def _board_audience_buildable(store: Store, _ws: str) -> None:
    """B5's dry run, after its walk: Refused (``board_audience_unbuilt``) when the row ``--apply`` would build over
    the deployment's listed boards, each read by key (strongly consistent), is past its bounds."""
    ids = boards_rules.listed_board_ids(store.deployment_boards())
    boards_rules.buildable(ids, lambda board_id: store.read_source(FEATURE_REQUESTS_TABLE, board_key(board_id)))


#: A copy step's dry run's own check once its walk ended (``copy_step``): what its ``AFTER_COPY`` would refuse.
DRY_AFTER_COPY: Final[Mapping[str, Callable[[Store, str], None]]] = {FEATURE_BOARDS_STEP: _board_audience_buildable}


def _refusal_fields(refused: copier.ItemRefused) -> dict[str, Any]:
    """A family's refusal as a report names it: its reason and family, and the deployment row to look at when the
    refusal names one (``row``, its keys: a rules module's ``FamilyRefused``; the report only, never the run record)."""
    row = getattr(refused, 'row', None)
    return {'reason': refused.reason, 'family': refused.family, **({'row': row} if row else {})}


#: A copy step's own final action once its walk ended, with ``--apply`` only (``_after_copy``): the feedback boards'
#: rebuild of default's derived board audience row, the one step that writes a derived row after its copy.
def restart_review_walk(aggregates: Any) -> None:
    """(8.00.00, W7b item 6) Start voc-retention's citation walk over (jobs/retention/review_backfill.py): each pass of
    the conversations' kind index whole, every scope's memories, so default's copies, which keep their ``updated_at``
    and lose their memory marks, are indexed there. The step counter moves, so a runner that read the walk before
    keeps nothing of it."""
    aggregates.update_item(Key=dict(WALK_STATE_KEY),
                           UpdateExpression='SET #k = :k, #d = :f, #n = if_not_exists(#n, :z) + :one REMOVE #m',
                           ExpressionAttributeNames={'#k': 'kinds', '#d': 'memories_done', '#n': WALK_STEP_NO,
                                                     '#m': 'memory'},
                           ExpressionAttributeValues={':k': {}, ':f': False, ':z': 0, ':one': 1})


def _restart_review_citations(store: Store, _ws: str, _holder: str, result: dict[str, Any]) -> dict[str, Any]:
    """(W7b item 6) The citation index of default's copies is built again by voc-retention: its walk starts over
    (the report says ``review_citations: restarted``)."""
    store.restart_review_citations()
    return {**result, 'review_citations': 'restarted'}


AFTER_COPY: Final[Mapping[str, Callable[[Store, str, str, dict[str, Any]], dict[str, Any]]]] = {
    FEATURE_BOARDS_STEP: _rebuild_board_audience, 'conversations': _restart_review_citations,
    'memory': _restart_review_citations}


#: The feedback step's refusal before the object copy (``objects``) has walked to its end in default.
OBJECTS_NOT_DONE: Final = 'objects_not_done'


def _objects_walk_done(store: Store, ws: str) -> bool:
    """Whether the object copy's checkpoint in default says its walk ended (``_copy_objects``): in M3's delta pass the
    pass's own objects walk (``walk_step``, 7.459.00), so feedback's gate waits for the objects added since M2 to be
    copied, never passing on M2's finished walk."""
    row = store.checkpoint(copier.checkpoint_key(ws, OBJECTS_STORE, copier.walk_step(OBJECTS, store.delta)))
    return copier.resumed(row, tuple(objects.COPY_PREFIXES)).done


def _family_rows(items: Iterable[Mapping[str, Any]], table: str, names: Sequence[str]) -> dict[str, list[Any]]:
    """A page's items of the step's families, by family (migration_families.py ``classify``; a workspace's row and
    every other family's are left for their own step)."""
    found: dict[str, list[Any]] = {name: [] for name in names}
    owners = m1.families.OWNER_ATTRIBUTES.get(table, ())
    partition, *sort = copier.table_keys(table)
    for item in items:
        # The owner attributes too: a row its form says belongs to a workspace by one is never the deployment's.
        form = m1.families.classify(table, str(item.get(partition, '')), str(item.get(sort[0], '')) if sort else '',
                                    {name: item.get(name) for name in owners})
        if form is not None and form.family in found:
            found[form.family].append(item)
    return found


def _count_only(store: Store, table: str, names: Sequence[str], ws: str, max_pages: int,
                guard: PageGuard, objects_seen: dict[str, int] | None = None, *,
                step: str) -> dict[str, int] | None:
    """The rows each family would copy (a dry run: nothing written) over the whole table, or None when its walk did
    not end within ``max_pages`` pages. Each row goes through its family's rewrite as ``--apply`` would (the keys'
    and the family's transform), so a row the copy would refuse refuses here too (ItemNamesWorkspace, ItemRefused),
    before anything is written."""
    counts = dict.fromkeys(names, 0)
    cursor: Mapping[str, Any] | None = None
    transforms = _transforms(store, ws)
    looked: set[str] = set()  # the row objects already looked at (P2)
    for _page in range(max_pages):
        items, cursor = store.scan_page(table, cursor)
        by_family = _family_rows(items, table, names)
        _rewrite_page(by_family, transforms, table, ws, '')
        for name, rows in by_family.items():
            counts[name] += len(rows)
        guard(by_family)  # after the rules, as --apply's page checks them
        _registries_read(step, guard)  # a registered, link or library step fails closed here too, as in --apply
        _links_read(step, guard)
        _library_read(step, guard)
        _see_objects(store, guard, objects_seen, looked)
        if cursor is None:
            return counts
    return None


def _see_objects(store: Store, guard: PageGuard, seen: dict[str, int] | None, looked: set[str]) -> None:
    """A dry run's page's row objects (P2, the guard's ``moves``), each looked at once in the walk by a HEAD: one there
    counted ``would_copy``, one not there ``missing`` (as ``--apply`` counts it)."""
    if seen is None:
        return
    for move in (move for family in _guard_moves(guard).values() for move in family):
        if move.source in looked:
            continue
        looked.add(move.source)
        outcome = 'missing' if store.object_listed(move.source) is None else 'would_copy'
        seen[outcome] = seen.get(outcome, 0) + 1


def copy_transforms(store: Store, ws: str) -> dict[str, copier.Transform]:
    """Each family's rule as a dry run applies it, a link's object left unlooked at (``_transforms`` without
    ``objects_checked``: nothing copied or read, the same item made): what M3's last check digests a source by."""
    return _transforms(store, ws, objects_checked=False)


def copies_on_page(items: Iterable[Mapping[str, Any]], table: str, names: Sequence[str], ws: str,
                   transforms: Mapping[str, copier.Transform],
                   at: str) -> list[tuple[str, Mapping[str, Any], dict[str, Any]]]:
    """A page's items of the families ``names`` (``_family_rows``), each with the copy its step makes of it at ``at``
    (the keys' rewrite, then the family's transform: migration_copy.py ``copy_page``'s own), as (family, source, copy).
    Nothing is written; a refusal of the rules raises as the copy's does (``REFUSALS``, ItemNamesWorkspace)."""
    found: list[tuple[str, Mapping[str, Any], dict[str, Any]]] = []
    for name, rows in _family_rows(items, table, names).items():
        transform = transforms.get(name)
        for row in rows:
            copied = copier.copied_item(row, table, name, ws, at)
            found.append((name, row, transform(copied) if transform is not None else copied))
    return found


def _rewrite_page(by_family: Mapping[str, Sequence[Mapping[str, Any]]], transforms: Mapping[str, copier.Transform],
                  table: str, ws: str, at: str) -> None:
    """Every row of a page through its family's rewrite (the keys', then the family's transform when it has one),
    before anything of the page is written, in the dry run and ``--apply`` alike: ItemNamesWorkspace, ItemRefused."""
    for name, rows in by_family.items():
        transform = transforms.get(name)
        for row in rows:
            copied = copier.copied_item(row, table, name, ws, at)
            if transform is not None:
                transform(copied)


def _copy_families(store: Store, step: str, ws: str, holder: str, report: Callable[..., dict[str, Any]],
                   now: Callable[[], datetime], max_pages: int, guard: PageGuard) -> dict[str, Any]:
    """One walk of the step's table from its checkpoint, each page under the migration lock (taken for the page and
    released after it, so an erasure that waits takes it between two pages): the page read, its families copied
    (migration_copy.py ``copy_page``), then its digest records and the checkpoint written. Done when the walk ended.
    A stop (the lock another holder's between two pages, default opened or deleted since the last page
    (``default_not_migrating``), another item at default's key, an item naming a workspace,
    ``max_pages`` reached) reports the last checkpoint's counts and keeps it, so a rerun resumes there and redoes
    that page whole. In M3's delta pass (``Store.delta``) the walk is keyed on its own checkpoint (``walk_step``)."""
    table, names = COPY_STEPS[step]
    key = store.migration_key(ws, True)
    state = copier.resumed(store.checkpoint(copier.checkpoint_key(ws, table, copier.walk_step(step, store.delta))),
                           names, objects=ROW_OBJECT_STEPS.get(step, frozenset()), delta=bool(store.delta))
    families, cursor, pages = state.families, state.cursor, state.pages
    if state.done:
        return report(m1.READY, outcome=COPIED, workspace_id=ws, families=_shown(families), pages=pages)
    lock = LockState()
    inline: list[str] = []  # the feedback step's objects copied now (``_object_ready``): this run's, stops included

    def shown_inline() -> dict[str, int]:
        return {'objects_copied': len(inline)} if step == FEEDBACK_STEP else {}

    for _page in range(max_pages):
        # What a stop reports: the counts the last checkpoint holds (the stopped page is redone whole on the next run),
        # and a failed release, in the one place every stop goes through.
        stopped_at = partial(_refused_stop, report, lock, workspace_id=ws, families=_shown(families), pages=pages)
        try:
            after = _held_for_a_page(store, holder, partial(
                _copy_one_page, store, step, ws, key, families, cursor, pages + 1, now, guard, holder, inline), lock)
        except PageLockHeld as yielded:  # an erasure waits or holds the lock: a rerun resumes from the checkpoint
            return stopped_at(reason=yielded.reason, **shown_inline())
        except DefaultNotMigrating:  # opened or deleted since the last page
            return stopped_at(reason=DEFAULT_NOT_MIGRATING, **shown_inline())
        except _PAGE_STOPS as stopped:  # each named (``_stopped_fields``); a rerun redoes the page
            return stopped_at(**_stopped_fields(stopped), **shown_inline())
        pages += 1
        if after is None:
            return report(m1.READY, outcome=COPIED, workspace_id=ws, families=_shown(families), pages=pages,
                          **shown_inline(), **lock.shown())
        cursor = after
    return report(m1.READY, outcome=MORE_PAGES, workspace_id=ws, families=_shown(families), pages=pages,
                  **shown_inline(), **lock.shown())


def _stopped_fields(stopped: Exception) -> dict[str, Any]:
    """A copy step's stop as its report names it: the reason, and the family (or prefix) where there is one. Another
    run moved the checkpoint; another item at default's key; an item naming a workspace; a family's own rule (the
    item never copied as it is); a feedback item's object copied now (``_object_ready``) by the object copy's rule."""
    if isinstance(stopped, CheckpointMoved):
        return {'reason': CHECKPOINT_MOVED}
    if isinstance(stopped, m1.PageCapReached):  # a registry past --max-pages (P1): never judged on part of it
        return {'reason': PAGE_CAP}
    if isinstance(stopped, objects.ObjectArchived):  # a row's or a feedback item's object refused as archived
        return _object_stop(stopped)
    if isinstance(stopped, REFUSALS):
        return _refusal_fields(stopped)
    if isinstance(stopped, _OBJECT_STOPS):
        # (8.00.00 review) a feedback item's object stop named as the object walks name it: its own reason kept
        return _object_stop(stopped)
    reason = FAMILY_DIFFERS if isinstance(stopped, copier.FamilyDiffers) else ITEM_NAMES_WORKSPACE
    return {'reason': reason, 'family': getattr(stopped, 'family', None)}


#: The object copy's stops (migration_objects.py), named by ``_object_stop``.
_OBJECT_STOPS: Final = (objects.ObjectDiffers, objects.ObjectChanged, objects.ObjectRefused)


def _refused_stop(report: Callable[..., dict[str, Any]], lock: LockState, **fields: Any) -> dict[str, Any]:
    """A copy step's stop: refused, with ``fields`` and a failed release said (``lock_released``), read when it
    stops."""
    return report(m1.REFUSED, **fields, **lock.shown())


class CheckpointMoved(Exception):
    """Under the lock, the step's checkpoint is not the one this run last wrote or resumed from: another run of the
    same step copied pages meanwhile (the lock is released between pages). This run stops, writing nothing."""


#: What stops a copy step's page, each named in its report (``_stopped_fields``).
_PAGE_STOPS: Final = (CheckpointMoved, copier.FamilyDiffers, copier.ItemNamesWorkspace, *REFUSALS,
                      objects.ObjectDiffers, objects.ObjectChanged, objects.ObjectRefused, m1.PageCapReached)


def _copy_one_page(store: Store, step: str, ws: str, key: bytes, families: Mapping[str, Any],
                   cursor: Mapping[str, Any] | None, page: int,
                   now: Callable[[], datetime], guard: PageGuard, holder: str = '',
                   inline: list[str] | None = None) -> dict[str, Any] | None:
    """Under the lock: default's ``META`` read again (``_still_migrating``), the checkpoint read again (CheckpointMoved
    when it is not the one this run stands on: another run of the step wrote pages between this run's two holds),
    then one page of the step's table read and its
    families copied, then its digest records and the checkpoint written (in that order); the next cursor (None at
    the end). The objects the feedback family's rule copies now are noted in ``inline``; a row its rule refuses stops
    the page before any item of it is written, though an object copied for an earlier row of the page stays (as the
    object walk would have copied it: put only if new, deleted or listed by the erasure as the file itself is). The
    hold is renewed before each object copied now, before the page's first item write and before its checkpoint,
    every page, and before any other write once ``PAGE_RENEW_PACE`` has passed since the last renewal (7.521.00):
    a page that ran or stalled past the lock's stale hour finds a takeover there and writes nothing more. What it
    cannot cover is one request that stalls past the hour after its renewal, as for every holder."""
    table, names = COPY_STEPS[step]
    _still_migrating(store, ws)  # opened or deleted since the last page: nothing more written
    walked = copier.walk_step(step, store.delta)  # M2's step, or M3's delta pass of it
    standing = copier.resumed(store.checkpoint(copier.checkpoint_key(ws, table, walked)), names,
                              objects=ROW_OBJECT_STEPS.get(step, frozenset()))
    if (standing.pages, standing.cursor, standing.done) != (page - 1, dict(cursor) if cursor else None, False):
        raise CheckpointMoved
    items, after = store.scan_page(table, cursor)
    at = now().isoformat()
    by_family = _family_rows(items, table, names)

    renewed: list[datetime] = []  # when the hold was last renewed, for the paced writes

    def renew() -> None:
        # Before the page's first item write and its checkpoint, before a paced write (``_paced_writes``), and
        # before each write of a feedback item's object copied now (``_object_ready``), as the object copy's own page:
        # a hold found lost stops the page there.
        if not store.renew_lock(holder):
            raise PageLockHeld(MIGRATION_LOCK)
        renewed[:] = [now()]

    # Each object copied now is noted in the run's list as it is written, so a page that stops still counts it.
    noted = inline if inline is not None else []
    transforms = _transforms(store, ws, apply=True, renew=renew, inline=noted)
    _rewrite_page(by_family, transforms, table, ws, at)  # a row its rule refuses stops the page before any write
    guard(by_family)
    # The page's reads (and any object copied now) may have run long: the hold is still this run's before any item
    # is written, whatever the page holds.
    renew()
    writes = _paced_writes(store, now, renewed, renew)
    days = [str(row['date'])[:10] for row in by_family.get('feedback', [])]
    if days:
        # Before the page's items, as a listing row: default's hard delete walks its days from this watermark, and
        # the aggregator, which lowers it for every other write, never wakes for the migration's (MIGRATED_AT).
        writes.lower_earliest_date(ws, min(days))
    registered = _registries_read(step, guard)
    links = _links_read(step, guard)  # the link registry the guard read (P3)
    library = _library_read(step, guard)  # the library's items the guard read (P4)
    moves = _guard_moves(guard)  # the page's row objects (P2, P4)
    for name, rows in by_family.items():
        # The objects first (P2, P4: each reached by default's prefix sweep, rows or not), so every row put after, a
        # registered item row too, names a copy that is there.
        _move_objects(store, ws, moves.get(name, ()), key, families[name], renew)
        _register_before(writes, ws, at, rows, families[name], registered, links, library)
        # Listed first, as the stores do: no copied row default's hard delete cannot find (M2 #4, #5, #6).
        listed_in = copier.listing_table(table, name)
        copier.list_page(rows, table, name, ws, at, families[name],
                         put_new=lambda item, listed_in=listed_in: writes.put_copy(listed_in, item))
        copier.copy_page(rows, table, name, ws, at, key, families[name],
                         put_new=lambda item: writes.put_copy(table, item),
                         existing=lambda item: store.read_copy(table, item),
                         replace=partial(writes.replace_copy, table) if store.delta else None,
                         **({'transform': transforms[name]} if name in transforms else {}))
    renew()  # and still this run's before the checkpoint
    store.put_checkpoint(
        copier.checkpoint_row(ws, table, walked, families, after, pages=page, release=m1.checkout_version(), at=at),
        copier.digest_records(ws, table, walked, page, families))
    for counts in families.values():
        counts.digests.clear()  # each page's digests are written once, in its own records
        counts.object_digests.clear()
        counts.missing_digests.clear()
    if isinstance(guard, LibraryRegistries):
        guard.recorded()  # only once the page is recorded: a page stopped short is redone whole, its objects too
    return after


def _paced_writes(store: Store, now: Callable[[], datetime], renewed: Sequence[datetime],
                  renew: Callable[[], None]) -> Store:
    """``store`` with each of a row page's writes (``PACED_WRITES``) renewing the hold first once ``PAGE_RENEW_PACE``
    has passed since ``renewed`` (the page's last renewal, which ``renew`` sets): at the page's usual pace no call is
    added, and after a stall the next write finds a takeover (PageLockHeld) before it is made."""

    def paced(write: Callable[..., Any]) -> Callable[..., Any]:
        def run(*args: Any, **kwargs: Any) -> Any:
            if not renewed or now() - renewed[-1] >= PAGE_RENEW_PACE:
                renew()
            return write(*args, **kwargs)
        return run

    return replace(store, **{name: paced(getattr(store, name)) for name in PACED_WRITES})


def _register_before(store: Store, ws: str, at: str, rows: Sequence[Mapping[str, Any]], counts: copier.Counts,
                     registered: project_rules.Registries | None, links: link_rules.LinkState | None,
                     library: Mapping[str, Mapping[str, Any]] | None) -> None:
    """A page's registry rows, before anything they name (each step has at most one): its rows' projects (P1), each
    link's registry row (P3), each passage's item row (P4)."""
    if registered is not None:
        _register(store, ws, at, rows, registered, counts)
    if links is not None:
        _register_links(store, ws, at, rows, links, counts)
    if library is not None:
        _register_library(store, ws, at, rows, library, counts)


def _guard_moves(guard: PageGuard) -> Mapping[str, Sequence[row_objects.Move]]:
    """The page's row objects its guard gathered (P2's projects, P4's library, the persona library's avatars), none
    for any other guard."""
    return guard.moves if isinstance(guard, (ProjectRegistries, LibraryRegistries, PersonaLibraryObjects)) else {}


def _move_objects(store: Store, ws: str, moves: Sequence[row_objects.Move], key: bytes, counts: copier.Counts,
                  renew: Callable[[], None]) -> None:
    """A page's row objects (P2), each copied under default's prefix before any row naming it is written (default's
    hard delete reaches each copy by its ``ws/{d}/`` prefix sweep, rows or not), counted and its keyed digest kept for
    the page's record; one named twice on the page (two rows of one prototype, say) is copied once. The hold is renewed
    before each write (the engine's ``renew``) and after each object, written or found ``already`` (a rerun's compare
    reads the source and the copy whole), so the last renewal comes before the rows: a hold lost stops the page there
    (``migration_lock``), its rows unwritten and every copy so far reachable by the prefix sweep.

    In M3's delta pass a row object whose source changed since its copy is put again over it (``recopy_row_object``,
    ``If-Match`` on the copy compared; ``objects_recopied``) before its rows, so a row put again never names the old
    copy; a copy changed since it was compared stops the page (``object_differs``)."""
    copy = store.recopy_row_object if store.delta else store.copy_row_object
    for move in dict.fromkeys(moves):
        _count_object(counts, *copy(ws, move, key, renew))
        renew()


def _count_object(counts: copier.Counts, outcome: str, digest: str) -> None:
    """One object's outcome in its family's counts, and its digest in the page's: a missing source's (by its copy's
    key, for M3's verify) apart, among them one gone since the migration copied it (``removed``: the earlier copy left
    at its key for M3's delta, counted on its own, its digest of its own kind: migration_row_objects.py
    ``missing_digest``)."""
    if outcome in (row_objects.MISSING, row_objects.REMOVED):
        if outcome == row_objects.MISSING:
            counts.objects_missing += 1
        else:
            counts.objects_removed += 1
        counts.missing_digests.append(digest)
        return
    if outcome == row_objects.ALREADY:
        counts.objects_already += 1
    elif outcome == row_objects.CHANGED:
        counts.objects_changed += 1  # the migration's own earlier copy, left for M3's delta
    elif outcome == row_objects.RECOPIED:
        counts.objects_recopied += 1  # M3's delta put it again over that copy
    else:
        counts.objects_copied += 1
    counts.object_digests.append(digest)


def _shown(by_family: Mapping[str, Any]) -> dict[str, dict[str, int]]:
    return {name: counts.as_row() for name, counts in by_family.items()}


# ── M2g2 and E2: the object walks (the raw data bucket's, the engineering workspace bucket's) ─

OBJECTS: Final = 'objects'
#: The checkpoint's and the digest records' name for the walked store (migration_copy.py ``checkpoint_key``): the raw
#: data bucket, never a table's name.
OBJECTS_STORE: Final = 'raw-bucket'
OBJECT_DIFFERS: Final = 'object_differs'
OBJECT_CHANGED: Final = 'object_changed'
OBJECT_REFUSED: Final = 'object_refused'
#: 3g3-c Option A, M2's engineering objects (E2): the step, its walked store's name in its checkpoint and digest
#: records, the bucket as M1 names it (migration_quiet.py ``BLOCKER_BUCKETS``), and its one family (the prefix).
ENGINEERING_OBJECTS: Final = 'engineering-objects'
ENGINEERING_OBJECTS_STORE: Final = 'eng-workspace-bucket'
ENGINEERING_BUCKET: Final = 'engineering workspace'
ENGINEERING_FAMILY: Final = 'engineering'
#: The step's bucket is one the deployment may leave out and has not (-c engineeringAgents=false): nothing to
#: copy, nothing kept.
BUCKET_NOT_DEPLOYED: Final = 'bucket_not_deployed'


@dataclass(frozen=True)
class ObjectPlan:
    """What one object walk copies; the walk is the same for every plan (``_object_step``, ``_copy_objects``): page by
    page under the migration lock, checkpointed, digested, resumable (migration_objects.py says how each object is
    copied).

    ``step`` and ``store_name`` name its checkpoint and digest records; ``prefixes`` its families in the walk's order
    (each a prefix of the bucket); ``bucket`` the bucket's name from the store (None: not deployed, the step answers
    ``bucket_not_deployed`` and keeps nothing); ``target`` each copy's key in default (ValueError: ObjectRefused);
    ``page`` and ``copy`` the store's listing page and one object's copy, on that bucket; ``rewrite`` the bytes a
    copy holds instead of its source's, for each key ``rewritten`` names (a refusal of the rules,
    migration_engineering_objects.py ``ObjectRefused``, stops the step by its reason before the page writes
    anything); ``left_behind`` the keys left with the deployment's keys and counted (None: none, and no count)."""

    step: str
    store_name: str
    prefixes: Mapping[str, str]
    bucket: Callable[[Store], str | None]
    target: Callable[[str, str], str]
    page: Callable[[Store, str, str, str | None], tuple[list[objects.Listed], str | None]]
    copy: Callable[[Store, str, str, str, objects.Listed, Callable[[], None], str, Callable[[bytes], bytes] | None],
                   objects.Copied]
    rewrite: Callable[[str, bytes, str], bytes] | None = None
    rewritten: Callable[[str], bool] = lambda _key: False
    left_behind: Callable[[str], bool] | None = None
    #: 7.436.00: a listed object the step cannot read (migration_objects.py ``archived``: GLACIER), which stops it by
    #: ``object_archived`` before its page writes anything; none for a bucket no rule archives.
    archived: Callable[[objects.Listed], bool] = lambda _listed: False


#: M2g2: the raw data bucket's ``raw/`` and ``silver/`` into ``ws/{d}/raw/`` and ``ws/{d}/silver/``, as they were,
#: the S3 import originals left behind. The bucket is always deployed: the store reads its name itself (M1's lookup).
RAW_PLAN: Final = ObjectPlan(
    step=OBJECTS, store_name=OBJECTS_STORE, prefixes=objects.COPY_PREFIXES, bucket=lambda _store: '',
    target=objects.copy_key, page=lambda store, _bucket, prefix, after: store.object_page(prefix, after),
    copy=lambda store, _bucket, ws, family, listed, renew, _target, _rewrite: store.copy_object(ws, family, listed,
                                                                                               renew),
    left_behind=objects.left_behind)


def _engineering_target(ws: str, key: str) -> str:
    """An engineering object's key in default (migration_engineering_objects.py ``moved_key``); ValueError for a key
    not under the old scope."""
    moved = eng_objects.moved_key(key, ws)
    if moved is None:
        raise ValueError('only ws/default/ objects are moved')
    return moved


#: E2: the engineering workspace bucket's ``ws/default/…`` into ``ws/{d}/…`` in the same bucket, each JSON object's
#: references re-keyed in its writer's form (migration_engineering_objects.py ``moved_body``, with this script's
#: anchored rule, ``_rescoped``); nothing left behind.
ENGINEERING_PLAN: Final = ObjectPlan(
    step=ENGINEERING_OBJECTS, store_name=ENGINEERING_OBJECTS_STORE,
    prefixes={ENGINEERING_FAMILY: eng_objects.SOURCE_PREFIX}, bucket=lambda store: store.engineering_bucket(),
    target=_engineering_target, page=lambda store, bucket, prefix, after: store.bucket_page(bucket, prefix, after),
    copy=lambda store, bucket, ws, family, listed, renew, target, rewrite: store.bucket_copy(
        bucket, ws, family, listed, renew, target, rewrite),
    rewrite=lambda key, body, ws: eng_objects.moved_body(key, body, ws, _rescoped), rewritten=eng_objects.rewritten)


#: 7.436.00, the two S3 prefixes M1 placed ``moves`` with no step until then (docs/multi-workspace.md, "What moves: the
#: S3 prefixes"), each a walk of its own: a done ``objects`` walk is never walked again, so a prefix added to it would
#: never be copied. The steps' names, their walked stores' names in their checkpoints and digest records (each step's
#: checkpoint is its own: the raw bucket's import pages beside the ``objects`` step's), and the import bucket's own.
MEMORY_IMPORTS: Final = 'memory-imports'
IMPORT_PROCESSED: Final = 'import-processed'
IMPORT_STORE: Final = 'import-bucket'


def _bucket_page(store: Store, bucket: str, prefix: str, after: str | None) -> tuple[list[objects.Listed], str | None]:
    return store.bucket_page(bucket, prefix, after)


def _bucket_copy(store: Store, bucket: str, ws: str, family: str, listed: objects.Listed, renew: Callable[[], None],
                 target: str, rewrite: Callable[[bytes], bytes] | None) -> objects.Copied:
    return store.bucket_copy(bucket, ws, family, listed, renew, target, rewrite)


#: The raw data bucket's ``memory-imports/{id}.json`` into ``ws/{d}/memory-imports/{id}.json``, as they are (the key
#: default's import reader builds from the id: shared/memory_store.py ``import_object_key``); nothing left behind.
MEMORY_IMPORTS_PLAN: Final = ObjectPlan(
    step=MEMORY_IMPORTS, store_name=OBJECTS_STORE, prefixes=objects.MEMORY_IMPORTS_PREFIXES,
    bucket=lambda store: store.raw_bucket_name(), target=objects.memory_import_key, page=_bucket_page,
    copy=_bucket_copy)
#: The S3 import bucket's ``processed/<source>/<file>`` into ``ws/{d}/processed/<source>/<file>`` in the same bucket, as
#: they are (where default's import list and reprocess read them). An archived one (GLACIER past 30 days) stops the
#: step, named, before its page writes. Each copy fires the bucket's trigger, which never imports a ``processed/``
#: file (plugins/s3_import/ingestor/handler.py ``process_file``: only a reprocess does, 7.522.00), so an event
#: handled after the cut-over opened default's writes imports nothing again; M3's delta copies them too.
PROCESSED_PLAN: Final = ObjectPlan(
    step=IMPORT_PROCESSED, store_name=IMPORT_STORE, prefixes=objects.PROCESSED_PREFIXES,
    bucket=lambda store: store.import_bucket_name(), target=objects.processed_key, page=_bucket_page,
    copy=_bucket_copy, archived=objects.archived)
#: Every object step runs in M3's delta pass. ``import-processed`` since 7.522.00: its
#: copies' trigger events, which may be handled (or retried) after the cut-over opened default's writes, import
#: nothing, the ingestor skipping every ``processed/`` file a trigger names. ``memory-imports``: its copies fire no
#: trigger (the raw bucket's ``ws/`` rules are the product documents' extensions), and a page is written once and
#: never rewritten or deleted.


def objects_step(store: Store, dry_run: Callable[[], Mapping[str, Any]], *, apply: bool, holder: str,
                 now: Callable[[], datetime], max_pages: int = m1.MAX_PAGES) -> dict[str, Any]:
    """M2g2, ``objects`` (migration_objects.py says how each object is copied): the raw data bucket's current
    ``raw/`` and ``silver/`` objects into default's ``ws/{d}/raw/`` and ``ws/{d}/silver/``, the migration lock taken
    per listing page, resumable from the checkpoint. A dry run lists and counts, objects and bytes per prefix, and
    reads no object."""
    return _object_step(RAW_PLAN, store, dry_run, apply=apply, holder=holder, now=now, max_pages=max_pages)


def engineering_objects_step(store: Store, dry_run: Callable[[], Mapping[str, Any]], *, apply: bool, holder: str,
                             now: Callable[[], datetime], max_pages: int = m1.MAX_PAGES) -> dict[str, Any]:
    """3g3-c Option A, E2, ``engineering-objects``: the engineering workspace bucket's current ``ws/default/…``
    objects into ``ws/{d}/…`` in the same bucket (``ENGINEERING_PLAN``), by the raw data bucket's walk: each put only
    if new, a copy already there compared (``already``, or ``object_differs`` and the object there kept), paged,
    checkpointed and digested, each page under the migration lock. A JSON object's references re-keyed in its
    writer's form; one the rules refuse (``unknown_json_form``) stops the step before its page writes anything. A
    deployment without the bucket: ``bucket_not_deployed``, nothing kept. The dry run lists, counts and reads the
    JSON objects only (the rules' refusal), never a target: ``object_differs`` is found by ``--apply``."""
    return _object_step(ENGINEERING_PLAN, store, dry_run, apply=apply, holder=holder, now=now, max_pages=max_pages)


def memory_imports_step(store: Store, dry_run: Callable[[], Mapping[str, Any]], *, apply: bool, holder: str,
                        now: Callable[[], datetime], max_pages: int = m1.MAX_PAGES) -> dict[str, Any]:
    """7.436.00, ``memory-imports``: the raw data bucket's current import pages into default's
    ``ws/{d}/memory-imports/`` (``MEMORY_IMPORTS_PLAN``), by the objects step's walk: each put only if new, a copy
    already there compared, paged, checkpointed and digested, each page under the migration lock. A dry run lists and
    counts, and reads no object."""
    return _object_step(MEMORY_IMPORTS_PLAN, store, dry_run, apply=apply, holder=holder, now=now, max_pages=max_pages)


def import_processed_step(store: Store, dry_run: Callable[[], Mapping[str, Any]], *, apply: bool, holder: str,
                          now: Callable[[], datetime], max_pages: int = m1.MAX_PAGES) -> dict[str, Any]:
    """7.436.00, ``import-processed``: the S3 import bucket's current ``processed/`` files into default's
    ``ws/{d}/processed/`` in the same bucket (``PROCESSED_PLAN``), by the same walk; an archived file (GLACIER) stops
    the step by ``object_archived`` before its page writes anything (the dry run counts the whole listing; ``--apply``
    stops at the first page holding one, its earlier pages copied: run the dry run first), for the operator to
    restore them first. The source folders' waiting files stay where they are."""
    return _object_step(PROCESSED_PLAN, store, dry_run, apply=apply, holder=holder, now=now, max_pages=max_pages)


def _object_step(plan: ObjectPlan, store: Store, dry_run: Callable[[], Mapping[str, Any]], *, apply: bool,
                 holder: str, now: Callable[[], datetime], max_pages: int) -> dict[str, Any]:
    report = Reporter(plan.step, apply, now)
    found = _own_default_ready(store, report, dry_run)
    if not isinstance(found, str):
        return found
    bucket = plan.bucket(store)
    if bucket is None:  # nothing walked and no checkpoint written: a deploy that adds the bucket is copied by a rerun
        return report(m1.READY, outcome=BUCKET_NOT_DEPLOYED, workspace_id=found)
    if plan.step == ENGINEERING_OBJECTS and found not in store.erasure_reach():
        # (7.589.00) as the engineering rows' steps: the copies under default's id reached once voc-retention walks it
        return report(m1.REFUSED, reason=ERASURE_NOT_READY, workspace_id=found)
    if not apply:  # the dry run refuses what --apply would, before it writes
        return _dry_run(report, found, lambda: _count_objects(store, plan, bucket, found, max_pages),
                        (objects.ObjectRefused, objects.ObjectChanged), _object_stop)
    return _recorded(store, holder, report,
                     lambda: _copy_objects(store, plan, bucket, found, holder, report, now, max_pages))


def _object_stop(stopped: Exception) -> dict[str, Any]:
    """An object walk's stop as its report names it: its reason (a refusal's own, else ``object_refused``) and the
    family (the prefix)."""
    if isinstance(stopped, objects.ObjectArchived):  # counted by prefix, never a key (7.436.00)
        return {'reason': stopped.reason, 'family': stopped.family, f'{stopped.family}_archived': stopped.count}
    if isinstance(stopped, objects.ObjectRefused):
        return {'reason': stopped.reason or OBJECT_REFUSED, 'family': stopped.family}
    known = getattr(stopped, 'reason', None)  # a difference the copy named (``copy_unstamped``, 7.477.00)
    fallback = OBJECT_CHANGED if isinstance(stopped, objects.ObjectChanged) else OBJECT_DIFFERS
    return {'reason': known or fallback, 'family': getattr(stopped, 'family', None)}


def _placed(plan: ObjectPlan, ws: str, family: str, key: str) -> str:
    """The copy's key in default for a listed ``key`` (``plan.target``); ObjectRefused when it has none."""
    try:
        return plan.target(ws, key)
    except ValueError as error:
        raise objects.ObjectRefused(family) from error


def _rewrite_for(plan: ObjectPlan, family: str, key: str, ws: str) -> Callable[[bytes], bytes] | None:
    """The rewrite of the object at ``key``'s bytes (None: copied as it is), a refusal of the rules raised as the
    object copy's ObjectRefused, by its reason."""
    rule = plan.rewrite
    if rule is None or not plan.rewritten(key):
        return None

    def rewrite(body: bytes) -> bytes:
        try:
            return rule(key, body, ws)
        except eng_objects.ObjectRefused as refused:
            raise objects.ObjectRefused(family, refused.reason) from refused
    return rewrite


def _checked_rules(store: Store, plan: ObjectPlan, bucket: str, ws: str, family: str,
                   entry: objects.Listed) -> None:
    """The listed object's bytes read whole and rewritten when the plan rewrites it (nothing kept, nothing
    written), so a refusal of the rules comes before its page writes anything: those it reads are small (a manifest,
    a seed record); every other object is read only when it is copied."""
    rewrite = _rewrite_for(plan, family, entry.key, ws)
    if rewrite is not None:
        rewrite(store.bucket_object(bucket, family, entry))


def _left(plan: ObjectPlan, key: str) -> bool:
    return plan.left_behind is not None and plan.left_behind(key)


def _archived_count(plan: ObjectPlan, listed: list[objects.Listed]) -> int:
    return sum(1 for entry in listed if not _left(plan, entry.key) and plan.archived(entry))


def _refuse_archived(plan: ObjectPlan, family: str, listed: list[objects.Listed]) -> None:
    """ObjectArchived (``object_archived``, the page's count) when the page lists an object the step cannot read
    (``plan.archived``), before the page writes anything."""
    if count := _archived_count(plan, listed):
        raise objects.ObjectArchived(family, count)


def _left_fields(plan: ObjectPlan, left: Mapping[str, int]) -> dict[str, Any]:
    """The report's and the checkpoint's count of what the walk left behind: only for a plan that leaves any."""
    return {LEFT_BEHIND_FIELD: dict(left)} if plan.left_behind is not None else {}


def _count_objects(store: Store, plan: ObjectPlan, bucket: str, ws: str,
                   max_pages: int) -> dict[str, dict[str, int]] | None:
    """Each prefix's current objects to copy and their bytes, and those left with the deployment's keys
    (``left_behind``, for a plan that leaves any), or None when the listing did not end within ``max_pages``;
    ObjectRefused for a key the copy cannot place, or an object the rules refuse (read whole, as ``--apply`` reads
    it before its page writes), as ``--apply`` would refuse it."""
    counts = {family: {'objects': 0, 'bytes': 0, **({'left_behind': 0} if plan.left_behind is not None else {})}
              for family in plan.prefixes}
    cursor: Mapping[str, Any] | None = None
    archived: dict[str, int] = {}  # the archived objects per prefix (7.436.00): the whole listing's, refused at its end
    for _page in range(max_pages):
        family, after = objects.cursor_family(cursor, plan.prefixes)
        listed, last = plan.page(store, bucket, plan.prefixes[family], after)
        archived[family] = archived.get(family, 0) + _archived_count(plan, listed)
        for entry in listed:
            if _left(plan, entry.key):
                counts[family]['left_behind'] += 1
                continue
            if plan.archived(entry):
                continue  # counted: the whole listing's archived objects refuse at its end
            _placed(plan, ws, family, entry.key)
            _checked_rules(store, plan, bucket, ws, family, entry)
            counts[family]['objects'] += 1
            counts[family]['bytes'] += entry.size
        cursor = objects.next_cursor(family, last, plan.prefixes)
        if cursor is None:
            for name, count in archived.items():
                if count:
                    raise objects.ObjectArchived(name, count)
            return counts
    return None


def _copy_objects(store: Store, plan: ObjectPlan, bucket: str, ws: str, holder: str,
                  report: Callable[..., dict[str, Any]], now: Callable[[], datetime], max_pages: int) -> dict[str, Any]:
    """The object walk from its checkpoint, a listing page under each hold of the migration lock, as
    ``_copy_families`` walks a table: done when every prefix ended; a stop reports the last checkpoint's counts and
    keeps it, so a rerun redoes that page whole (each put conditional, each copy there compared). A walk that ended is
    not walked again: an object written after the walk passed its key is M3's delta to copy, as for the rows. In M3's
    delta pass (``Store.delta``) the walk is keyed on its own checkpoint (``walk_step``), so each freeze's delta lists
    every prefix again and copies what was written since: every prefix it walks is append-only (``raw/``,
    ``silver/``, the engineering objects, since 7.501.00 ``memory-imports/`` and since 7.522.00 the import bucket's
    ``processed/``, where a file archived again under its name is the one exception), so a copy unlike its source
    stops it (``object_differs``), never put again."""
    names = tuple(plan.prefixes)
    key = store.migration_key(ws, True)
    row = store.checkpoint(copier.checkpoint_key(ws, plan.store_name, copier.walk_step(plan.step, store.delta)))
    state = copier.resumed(row, names, delta=bool(store.delta))
    families, cursor, pages, left = state.families, state.cursor, state.pages, _left_behind(row, plan)
    if state.done:
        return report(m1.READY, outcome=COPIED, workspace_id=ws, families=_shown(families), pages=pages,
                      **_left_fields(plan, left))
    lock = LockState()
    for _page in range(max_pages):
        stopped_at = partial(_refused_stop, report, lock, workspace_id=ws, families=_shown(families), pages=pages,
                             **_left_fields(plan, left))  # the checkpoint's counts: a stopped page changes only its own
        try:
            after, left = _held_for_a_page(store, holder, partial(
                _copy_objects_page, store, plan, bucket, ws, holder, key, families, cursor, pages + 1, now, left), lock)
        except PageLockHeld as yielded:
            return stopped_at(reason=yielded.reason)
        except DefaultNotMigrating:  # opened or deleted since the last page
            return stopped_at(reason=DEFAULT_NOT_MIGRATING)
        except CheckpointMoved:
            return stopped_at(reason=CHECKPOINT_MOVED)
        except (objects.ObjectDiffers, objects.ObjectChanged, objects.ObjectRefused) as stopped:
            return stopped_at(**_object_stop(stopped))
        pages += 1
        if after is None:
            return report(m1.READY, outcome=COPIED, workspace_id=ws, families=_shown(families), pages=pages,
                          **_left_fields(plan, left), **lock.shown())
        cursor = after
    return report(m1.READY, outcome=MORE_PAGES, workspace_id=ws, families=_shown(families), pages=pages,
                  **_left_fields(plan, left), **lock.shown())


#: The checkpoint's count of the objects each prefix left with the deployment's keys (migration_objects.py
#: ``LEFT_BEHIND``), beside the families' counts, so a resumed walk's report counts them all.
LEFT_BEHIND_FIELD: Final = 'left_behind'


def _left_behind(row: Mapping[str, Any] | None, plan: ObjectPlan = RAW_PLAN) -> dict[str, int]:
    """The objects each prefix left behind so far, as the checkpoint ``row`` holds them (none: zero each)."""
    found = (row or {}).get(LEFT_BEHIND_FIELD) or {}
    return {family: int(found.get(family, 0)) for family in plan.prefixes}


def _copy_objects_page(store: Store, plan: ObjectPlan, bucket: str, ws: str, holder: str, key: bytes,
                       families: Mapping[str, copier.Counts], cursor: Mapping[str, Any] | None, page: int,
                       now: Callable[[], datetime],
                       left: Mapping[str, int]) -> tuple[dict[str, Any] | None, dict[str, int]]:
    """Under the lock: default's ``META`` read again (``_still_migrating``), the checkpoint read again (CheckpointMoved
    when another run moved it), one listing page read,
    the objects the plan rewrites checked against its rules first (a refusal before any write of the page), then
    copied object by object (up to ``PAGE_BYTES``; the S3 import originals left behind and counted), the hold renewed
    before each write (PageLockHeld when it was lost), then its digest records and the checkpoint written; the next
    cursor (None at the walk's end) and the left-behind counts the checkpoint now holds."""
    names = tuple(plan.prefixes)
    _still_migrating(store, ws)  # opened or deleted since the last page: nothing more written
    walked = copier.walk_step(plan.step, store.delta)  # M2's step, or M3's delta pass of it
    standing = copier.resumed(store.checkpoint(copier.checkpoint_key(ws, plan.store_name, walked)), names)
    if (standing.pages, standing.cursor, standing.done) != (page - 1, dict(cursor) if cursor else None, False):
        raise CheckpointMoved
    family, after = objects.cursor_family(cursor, plan.prefixes)
    listed, last = plan.page(store, bucket, plan.prefixes[family], after)
    counts = families[family]

    def renew() -> None:
        # A page of objects may run long (large objects, a slow link): the hold is renewed right before each write
        # (each put, each multipart part, each completion) and before the checkpoint, so it never goes stale mid-page,
        # and a renewal that finds it lost (taken over after a stall past the hour) stops the page there. What it
        # cannot cover is one request that stalls past the hour after its renewal (the lock's stale rule).
        if not store.renew_lock(holder):
            raise PageLockHeld(MIGRATION_LOCK)

    _refuse_archived(plan, family, listed)  # an archived object stops the page before it writes anything
    if plan.rewrite is not None:
        for entry in listed:  # the rules first: an object they refuse stops the page before it writes anything
            if not _left(plan, entry.key):
                _checked_rules(store, plan, bucket, ws, family, entry)
    copied_bytes, kept = 0, dict(left)  # a page that stops leaves the checkpoint's counts as they were
    for index, entry in enumerate(listed):
        if _left(plan, entry.key):
            kept[family] += 1  # the S3 import originals stay with the deployment's keys (migration_objects.py)
            continue
        target = _placed(plan, ws, family, entry.key)
        done = plan.copy(store, bucket, ws, family, entry, renew, target, _rewrite_for(plan, family, entry.key, ws))
        counts.read += 1
        if done.outcome == objects.COPIED:
            counts.copied += 1
        else:
            counts.already += 1
        counts.digests.append(copier.keyed_digest(key, objects.object_record(entry.key, done)))
        copied_bytes += entry.size
        if copied_bytes >= objects.PAGE_BYTES and index + 1 < len(listed):
            last = entry.key  # the page ends here: an erasure that waits takes the lock before the rest
            break
    following = objects.next_cursor(family, last, plan.prefixes)
    renew()  # held still, or the page's checkpoint is not written (an empty page's one check)
    row = copier.checkpoint_row(ws, plan.store_name, walked, families, following, pages=page,
                                release=m1.checkout_version(), at=now().isoformat())
    store.put_checkpoint({**row, **_left_fields(plan, kept)},
                         copier.digest_records(ws, plan.store_name, walked, page, families))
    for each in families.values():
        each.digests.clear()  # each page's digests are written once, in its own records
    return following, kept


# ── M3-3b part 3: the copies whose source is gone since they were copied ──────────

DELTA_GONE: Final = 'delta-gone'
#: The step runs only in M3's delta pass (``Store.delta``): M2 never deletes and never stops on a gone source.
DELTA_ONLY: Final = 'delta_only'
#: Copies whose source is gone, in a family whose copy is kept (``GONE_POLICY``'s ``stop`` families: the feedback
#: items, the Radar's rows, memory, the agents and their runs, among others; and ``ws/{d}/raw/``): a difference the
#: delta names, stopping M3.
DELTA_SOURCE_GONE: Final = 'delta_source_gone'
#: Copies whose source is gone, in a family no policy names yet: refused, named, never guessed.
DELTA_GONE_UNPLACED: Final = 'delta_gone_unplaced'
GONE_DELETE: Final = 'delete'
#: An expiry, not an owner's delete (voc-lead, 01:18): the copy deleted with no tombstone, counted ``expired``.
GONE_EXPIRE: Final = 'expire'
#: The families whose apply is built: expiring ones whose copy alone goes (nothing lists or names it), with no
#: tombstone (M3-3b part 3b-1); a conversation, a listing family an owner deletes
#: (``chat_handler.delete_conversation``), each copy with its tombstone and its listing row once the partition it lists
#: is empty in default (part 3b-2), as an ask's (7.502.00, below). ``import_runs`` (3b-3): a run's summary row is how
#: the hard delete and the export find its detail partition, so a summary expires only with its detail
#: (``run_detail_of``). A ``delete`` or ``expire`` family placed later is refused ``delta_not_built`` until its own
#: part is built; since 7.543.00 every placed one is.
#: ``participant_asks`` (voc-lead's 23:48, agreed with voc-mp-b at 02:31): an ask is its sender's or an administrator's
#: to delete (shared/participants_asks.py ``delete_ask``, recorded in ``AUDIT#delete``: its recipients' rows and
#: mirrors, then its ``META``); each gone ``META``, ``RCPT#`` row or mirror has its copy deleted with its tombstone, the
#: index row (``WS#{d}#PARTICIPANTS``) dropped once the partition it lists is empty in default. Of the deployment's
#: writers only ``delete_ask`` deletes an ask's ``META`` or ``RCPT#`` rows (a cancel and the sender's erasure update
#: them); the erasure by email strips each recipient row and deletes the person's whole partition, the mirror with it,
#: whose ``META`` is the ``participants`` family's (unplaced: M3 refuses). Its
#: ``SENDCOUNT#`` rows (ttl, never copied) and ``TOKEN#`` rows (moved in place by M3, not copied) are not this
#: family's. M3 stamps no ask's token for default before the delta yet; once it does, a delete here releases each
#: recipient's stamped token first, as default's own ``delete_ask`` does (voc-mp-b's 02:31).
#: ``feedback_forms``. What deletes a form's rows in the deployment
#: (api/feedback_form_handler.py): ``DELETE /feedback-forms/{id}``, open to any signed-in user there by the owner's
#: decision (in a workspace, its editors), recorded in ``AUDIT#delete`` first: its revisions, funnel counters, saved
#: reports and test responses, then its ``FORM#`` row; ``DELETE .../responses?test=true`` (the form's creator or an
#: administrator, recorded first): the test responses and the test link's funnel counters; retention (jobs/
#: retention/form_tests.py), each with its tombstone first: test responses past the window, or a person's or a
#: source's erasure. Each gone copy is deleted with its tombstone, as a conversation's; the family lists nothing (its
#: partitions are the workspace's own ``FEEDBACK_FORM`` and ``FEEDBACK_FORM_TEST``). A pin form's ``FORM#pf_…`` row
#: is how default's hard delete, its export and retention's erasure find its ``PINS#{form}`` partition
#: (jobs/workspace_delete/sweeps.py ``_pin_pages``; since 7.530.00 also through a prototype row that names it,
#: so only a form no live prototype copy names needs the stop, to which it is to be narrowed: today it stops on every
#: gone pin form whose pins hold rows), and the form's delete leaves the pins. So a gone pin form
#: is deleted only while its pins hold no row, in default nor in the deployment (which the pins' copy may still bring
#: into default); one whose pins hold rows stops M3 by name (``delta_gone_pins_kept``), judged before any delete and
#: checked again before its copy's (``_pins_kept``).
#: ``library``. An item is its uploader's or an administrator's to delete
#: (shared/library_routes.py, recorded in ``AUDIT#delete`` after it): its passages, then its two objects, then its
#: ``ITEM#`` and ``SLUG#`` rows, the count lowered; a slug rename deletes the old ``SLUG#`` row. Default's hard delete
#: reaches an item's passages (``WS#{d}#LIBRARY_CHUNKS#{item}``) only through its ``ITEM#`` row, so a gone item's
#: copy is deleted last (``_library_item_first``): its passages' copies, then its objects' copies
#: (``ws/{d}/library/{item}/``, M3's first S3 delete: every version, as the deployment's delete removes its own,
#: each recorded contentless, ``OBJECT_DELETE_SK``), then the row. A gone item whose passages still stand in the
#: deployment (the copy step's ``orphan_library_chunks``) stops M3 by name (``delta_gone_chunks_kept``), nothing
#: deleted. The count row is changed, never gone: the copy step's delta puts it again. The deployment's delete
#: removes the objects before the rows and answers 503 on any version refused, so a gone row means gone objects;
#: an object whose source still has a version is refused all the same (``source_still_there``).
#: ``company_personas``. A company persona is a library admin's to delete
#: (shared/company_personas_routes.py, api/projects.py ``delete_persona``): its ``PERSONA#`` row and the library's
#: count in one transaction, then its avatars swept, best effort (the legacy flat keys and every image of its
#: folder, each only when stamped as the library's: ``_owned_avatar_keys``), then the delete recorded. So a gone
#: persona's copy goes after its avatars' (``_persona_avatar_first``): every copy in its folder
#: ``ws/{d}/avatars/{id}/`` stamped as the library's, every version, each recorded as the library's objects are;
#: one stamped as another project's, or with none, kept as the deployment keeps it. The count is a changed
#: row: the copy step's delta puts it again. The library's other rows (``META``) no route deletes, so one gone
#: (or a persona row whose id is not shaped like one) stops M3 (counted ``company_personas#not_a_persona``).
#: The review links' family (migration_links.py ``FAMILY``).
DOCSHARES: Final = link_rules.FAMILY
#: ``docshares``. Only a project's delete removes a link's row (``delete_deployment_link``: the
#: link's row, its series' pointer, then its registry row last; a revoke marks the link and deletes only the pointer),
#: and only it removes a registry row (``DOCSHARE_IDS`` / ``{id}``, which has no ``ttl``); a link's ``META``
#: (``DOCSHARE#{id}``) carries a ``ttl``, 30 days past its expiry (shared/document_share.py), which voc-projects'
#: TTL sweeps once the deploy turns it on (lib/stacks/core-stack.ts, ``enableProjectsTtl``: the owner's go, before
#: M3's first real run; until then nothing sweeps it, named in 7.543.00). So, its source
#: gone (``_docshare_gone``): a link or registry row of a project whose delete has finished (its ``META`` in the
#: deployment ``status: deleted``) is deleted with its tombstone, a registry row only once its link's source is gone
#: too; a link of any other project gone past its copy's ``ttl`` is an expiry, its copy gone with no tombstone; one of
#: a project whose delete is under way (``deleting``) stops M3 by name (``delta_project_deleting``, counted
#: ``docshares#project_deleting``: resume the delete in the deployment, then a rerun); any other stops M3, counted
#: ``docshares#not_a_route`` (``delta_source_gone``): no route deletes it for a live project, or one with no
#: ``META``. A registry row's copy goes after its link's (``_link_first``), as the deployment's delete orders them:
#: it is how default's hard delete finds the link. M2 copies no link of a deleted project (migration_links.py
#: ``deleted_project_link``), and M3-4's routing counts an expired link ``missing``.
#: The projects' family (migration_row_objects.py ``FAMILY``).
PROJECTS: Final = row_objects.FAMILY
#: ``projects``.
#: No row M2 copies of the family carries a ``ttl`` (voc-projects' TTL expires only review links and their routing
#: rows, reviewer rate rows and verification fixtures, which M2 never copies: lib/stacks/core-stack.ts), so nothing
#: of the family's copies expires. No route deletes a
#: project's ``META`` (its delete keeps it, ``status: deleted``; only a prefixed stack's verification fixture's
#: teardown does, a project M2 never copies: migration_projects.py) or its ``PROJECT_IDS`` row; one gone stops M3
#: (``projects#not_a_route``). A project's delete (api/projects.py ``delete_project``: its fence, ``deleting``,
#: then its links, its comment series, each series' ``COMMENT_SERIES_IDS`` row last, its objects, its rows but
#: ``META``, its versions, ``META`` set ``deleted``) removes every other row of voc-projects, so once it has
#: finished each gone copy
#: of the project's goes with its tombstone, a comment series' list row (default's ``COMMENT_SERIES#{s}``, how default's
#: hard delete reaches the series' threads) after its threads' copies and only once the deployment's series
#: partition is empty. While it is under way, M3 stops by name (``delta_project_deleting``, counted
#: ``projects#project_deleting``: resume it there, then a rerun). Of a live project, only a child's own delete:
#: a document's (shared/deleted_sources.py ``DOCUMENT_SORT_KEY_PREFIXES``, and an unmanaged one's ``REVISION#``
#: rows), a persona's (its delete, or a replace), a product document's, a comment thread's (``C#``), and a revoke,
#: the one route that deletes a live project's series ``SHARE`` pointer (a new link only overwrites it; the link
#: itself may since have been replaced or expired, so it is not read); any other gone row of a live project, or of
#: one with no ``META``, stops M3 (``projects#not_a_route``). A project's people and list links in
#: voc-participants (``PROJECT#{p}`` / ``LIST#…``, ``PERSON#…``) go in any state of the project: an unlink, a
#: list's delete and a person's erasure remove them (shared/participants_lists.py, participants_erasure.py), and
#: since 7.558.00 the project's delete (``delete_project_links``; the linked list's and person's ``project_ids``
#: changed with it, which the ``participants`` family's copy puts again). Each row's objects go first
#: (``_project_objects_first``, call 3), as M2 copied them: a prototype's page, a product document's two files,
#: and every copy in a persona's avatar folder stamped as the project's (``project-id``), each recorded; one
#: unstamped or another project's is kept, as the deployment keeps it. The deployment removes them after the row,
#: best effort (before, for a project's delete), so a source object left there is no reason to keep a copy.
GONE_APPLIED: Final = frozenset({'circuits', 'web_review_methods', 'conversations', 'import_runs',
                                 'participant_asks', 'feedback_forms', 'library', PERSONA_LIBRARY,
                                 *brief_rules.FAMILIES,
                                 DOCSHARES, PROJECTS})
#: A live project's voc-projects rows a child's own route deletes, by kind (``_project_row``): its documents (the
#: document route's own prefixes), personas and product documents; an unmanaged document's revisions; a comment
#: thread, and the series' pointer a revoke deletes.
CHILD_DELETES: Final[Mapping[str, tuple[str, ...]]] = {
    'project': (*DOCUMENT_SORT_KEY_PREFIXES, row_objects.PERSONA_SK_PREFIX, row_objects.PRODUCT_DOC_SK_PREFIX),
    'versions': ('REVISION#',), 'comments': ('C#',)}
#: The series' pointer's own key (shared/document_share.py ``SHARE_INDEX_SK``), which a revoke deletes.
SHARE_POINTER: Final = ('comments', 'SHARE')
#: A project's links in voc-participants (shared/participants_keys.py ``project_link_key``): to a list, to a person.
PARTICIPANT_LINKS: Final = ('LIST#', 'PERSON#')
#: The expiring families whose source expires on its ``ttl`` (shared/import_runs.py: a legacy run's 90 days): a gone
#: source whose copy has no ``ttl`` is no expiry, so it stops M3 (counted ``{family}#no_ttl``).
EXPIRES_BY_TTL: Final = frozenset({'import_runs'})
NO_TTL: Final = '#no_ttl'
#: A gone pin form whose pins still hold rows (``WS#{d}#PINS#{form}`` or the deployment's ``PINS#{form}``), counted
#: ``feedback_forms#pins_kept``:
#: deleting its copy would leave those pins where default's hard delete never looks (unless a prototype row names the
#: form, 7.530.00), so M3 stops by name.
PINS_KEPT: Final = '#pins_kept'
DELTA_GONE_PINS_KEPT: Final = 'delta_gone_pins_kept'
#: A gone library item whose passages still stand in the deployment, counted ``library#chunks_kept``: its copy goes
#: only with its passages', so M3 stops by name.
CHUNKS_KEPT: Final = '#chunks_kept'
DELTA_GONE_CHUNKS_KEPT: Final = 'delta_gone_chunks_kept'
#: A gone row of the company persona library that is not a well-formed persona's (its ``META``, or a
#: ``PERSONA#`` row whose id is not of the copy's own shape), counted ``company_personas#not_a_persona``: no
#: route deletes a ``META``, and a malformed id's folder is no persona's, so M3 stops (``delta_source_gone``), as
#: for a kept family. A gone ``META`` comes back by shared/company_personas.py ``ensure_company_personas_meta``
#: (idempotent) in the deployment, then a rerun.
NOT_A_PERSONA: Final = '#not_a_persona'
#: A gone row of a family whose rows only some routes delete, gone where no route deletes it as it stands now (for
#: ``docshares``, a link or registry row of a live project or one with no ``META``; for ``projects``, a ``META``
#: or registry row, or a live project's row no child route deletes), counted
#: ``{family}#not_a_route``: M3 stops (``delta_source_gone``), as for a kept family.
NOT_A_ROUTE: Final = '#not_a_route'
#: A gone row of a project whose delete is under way in the deployment (its ``META`` fenced, not yet the
#: ``deleted`` tombstone: a delete cut short), counted ``{family}#project_deleting``: M3 stops by name, so the operator
#: resumes the delete there, then reruns.
PROJECT_DELETING: Final = '#project_deleting'
DELTA_PROJECT_DELETING: Final = 'delta_project_deleting'
#: The contentless record of each object copy the delta deletes (``_library_item_first``), beside the tombstones in
#: default's control partition (``WS#{d}`` / ``MIGRATION#object_deleted#{family}#{keyed digest of the copy's key}``):
#: ``pending``, then ``deleted``. Apart from the tombstones, which a completed apply confirms: a pending one here is
#: settled only by its item's next run (its row goes last), which reads the copy again (the library's, a project
#: row's page or files) or finds it no longer in its persona's folder (the library's or a project's,
#: ``_settled_pending``).
OBJECT_DELETE_SK: Final = 'MIGRATION#object_deleted#'
#: The apply's count of object copies deleted, by family (``objects_deleted`` in its report).
OBJECTS_DELETED: Final = 'objects_deleted'


class ChunksKept(Exception):
    """In the apply, a gone library item one of whose passages stands in the deployment: the apply stops by name
    (``delta_gone_chunks_kept``) before the item's copy is deleted."""


class PinsKept(Exception):
    """In the apply, a gone pin form whose pins hold rows now (``_pins_kept``): the apply stops by name
    (``delta_gone_pins_kept``) before its copy is deleted."""


class NotARoute(Exception):
    """In the apply, a gone row no route deletes as it stands now, judged again before its delete: the apply stops
    by ``reason`` (``delta_source_gone``, or ``delta_project_deleting`` for a delete under way), ``family`` named, the
    copy kept."""

    def __init__(self, family: str, reason: str) -> None:
        super().__init__(family, reason)
        self.family = family
        self.reason = reason


#: What stops the delta-gone apply's page by name (``_apply_stop``).
_APPLY_STOPS: Final = (PinsKept, ChunksKept, NotARoute, objects.ObjectRefused, objects.ObjectChanged,
                       m1.PageCapReached)
#: The apply's own walk (checkpoints ``MIGRATION#{table}#delta-gone-apply#delta#{pass}``), after the judging walk ended
#: with nothing that stops M3.
DELTA_GONE_APPLY: Final = 'delta-gone-apply'
#: The apply ended (``applied``): what expired (``expired``), by family.
APPLIED: Final = 'applied'
EXPIRED: Final = 'expired'
#: ... and what an owner deleted (``deleted``, each with its tombstone), by family.
DELETED: Final = 'deleted'
#: The tombstones of the copies the delta deleted (voc-lead, 07:46): default's control partition in voc-workspaces,
#: ``WS#{d}`` / ``MIGRATION#tombstone#{family}#{keyed digest of the source's keys}``, which default's hard delete sweeps with
#: its other control rows (jobs/workspace_delete/sweeps.py ``_partition_rows``). ``pending`` before the copy's delete,
#: ``deleted`` after it; a refused delete removes its pending one, so none stands for a delete that did not happen.
TOMBSTONE_SK: Final = 'MIGRATION#tombstone#'
TOMBSTONE_PENDING: Final = 'pending'
TOMBSTONE_DELETED: Final = 'deleted'
#: The walk ended and found nothing gone.
CHECKED: Final = 'checked'
GONE_STOP: Final = 'stop'
#: What a copy whose source is gone since it was copied gets, by family (docs/multi-workspace.md, the cut-over's step
#: 2). ``delete``: the families an owner may delete, the copy deleted with a contentless tombstone (where its apply is
#: built, ``GONE_APPLIED``; elsewhere refused ``delta_not_built``). ``stop``: kept, M3 stops. Any family not named:
#: ``delta_gone_unplaced``.
GONE_POLICY: Final[Mapping[str, str]] = {
    'projects': GONE_DELETE, 'docshares': GONE_DELETE, 'library': GONE_DELETE, 'conversations': GONE_DELETE,
    'participant_asks': GONE_DELETE, 'feedback_forms': GONE_DELETE, PERSONA_LIBRARY: GONE_DELETE,
    # (8.00.00) a brief a person's erasure removed, an unsubscribe, a preferences row gone: the copy goes with it
    **dict.fromkeys(brief_rules.FAMILIES, GONE_DELETE),
    # never deleted nor expired in the deployment (voc-lead, 09:36 12-09 (1)), so a gone source is a hand edit, no
    # owner's act: kept, M3 stops. No writer deletes or sets a ttl on a memory, its events, imports or cursors
    # (retention archives, an update; the only memory erasure is the engineering agents', in voc-engineering); an
    # agent and a workflow are archived (agents_handler.archive_agent), their runs kept. No grant reaches the
    # deployment's own rows of voc-memory or voc-agents with a delete: only a workspace's hard delete, on that
    # workspace's WS#{id}# keys (lib/customer-data-deletes.test.ts pins it). A delete added there one day (a memory
    # erasure, say) means placing these again: until then each such gone source stops M3.
    'memory': GONE_STOP, 'agents': GONE_STOP, 'agent_runs': GONE_STOP, agent_rules.SEED_FAMILY: GONE_STOP,
    'feedback': GONE_STOP,
    # (8.00.00) the AI-model picks: put by the settings route, never deleted, so a gone source is a hand edit
    'model_picks': GONE_STOP,
    # (8.00.00) the engineering settings: put or updated by the Agents API, never deleted, so a gone source too
    'engineering_settings': GONE_STOP,
    # (stream A3) the engineering audit trails: create-only, no role may remove one (the audit-row guard), so a gone
    # source is a hand edit
    'engineering_audit': GONE_STOP,
    'agent_audit': GONE_STOP,
    # the Radar's rows (7.427.00, 7.435.00): kept, as the design keeps them; only voc-retention removes them
    'radar': GONE_STOP, RADAR_REVIEWS: GONE_STOP,
    # lose their source by design (voc-lead, 01:18 (a)): a breaker that closes deletes its CIRCUIT# row
    # (shared/plugin_circuit.py ``clear_circuit``); "Re-check methods" deletes a learned method
    # (shared/web_review_methods.py ``clear_record``); a legacy import run carries a 90-day ttl (shared/import_runs.py;
    # one without a ttl stops, EXPIRES_BY_TTL). No writer of source_runs or scraper_runs deletes or sets a ttl: stop.
    'circuits': GONE_EXPIRE, 'import_runs': GONE_EXPIRE, 'web_review_methods': GONE_EXPIRE,
    'source_runs': GONE_STOP, 'scraper_runs': GONE_STOP,
    # stricter than the design's "an agent" until 3g3-c places them (voc-lead, 01:18 (b))
    'engineering': GONE_STOP,
}
#: The families a copy step copies that no policy names yet, on purpose (voc-lead.md, voc-mp-h's 00:08 shape: the
#: lead's call): a gone source in one is refused ``delta_gone_unplaced``. Every copied family is in exactly one of the
#: two (a test holds it), so a family a copy step gains is refused until it is placed. (7.482.00's participant_asks
#: was here until 7.502.00 placed it ``delete``.) B5's feedback_boards is unplaced: a board or request deleted
#: since its copy refuses M3 until its rule is placed.
GONE_UNPLACED: Final = frozenset({'settings', 'participants', 'user_contexts', 'prototype_pins', 'watermarks',
                                  'board', 'email_intake', 'participant_settings', 'category_access',
                                  boards_rules.FAMILY})


def gone_tables() -> list[str]:
    """Every table a copy step writes, each once, in a fixed order."""
    return sorted({table for table, _names in COPY_STEPS.values()})


def gone_family(table: str, copy: Mapping[str, Any]) -> str | None:
    """The family of one of default's items by its source's keys (``migrated_from``, as the copy step classified the
    source: migration_families.py ``classify``), or None: no ``migrated_from`` with the table's every key attribute
    (an item the migration did not copy, or a listing row, which follows its item)."""
    source = copy.get(copier.MIGRATED_FROM)
    keys = copier.table_keys(table)
    if not isinstance(source, Mapping) or set(source) != set(keys):
        return None
    owners = m1.families.OWNER_ATTRIBUTES.get(table, ())
    form = m1.families.classify(table, str(source[keys[0]]), str(source[keys[1]]) if len(keys) > 1 else '',
                                {name: copy.get(name) for name in owners})
    return None if form is None else form.family


def gone_on_page(store: Store, table: str, items: Iterable[Mapping[str, Any]], gone: dict[str, int], *,
                 ws: str, at: str) -> int:
    """Each of a page's copies whose source is no longer in the deployment, counted by family into ``gone`` (a gone
    pin form whose pins hold rows, in default ``ws`` or in the deployment, as ``feedback_forms#pins_kept``,
    ``_pins_kept``; a gone
    library item whose passages stand as ``library#chunks_kept``; a gone persona library row that is not a
    persona's as ``company_personas#not_a_persona``; a gone review link or registry row no route deletes as it
    stands at ``at``, the run's time, as ``docshares#not_a_route``, or of a project whose delete is under way as
    ``docshares#project_deleting``: ``_docshare_gone``; a project's row likewise as ``projects#…``,
    ``_project_row_gone``); the copies read."""
    read = 0
    for copy in items:
        family = gone_family(table, copy)
        if family is None:
            continue
        read += 1
        if not store.source_exists(table, copy[copier.MIGRATED_FROM]):
            counted = f'{family}{NO_TTL}' if family in EXPIRES_BY_TTL and not _has_ttl(copy) else family
            if family == 'feedback_forms' and _pins_kept(store, ws, table, copy[copier.MIGRATED_FROM]):
                counted = f'{family}{PINS_KEPT}'
            if family == 'library' and _chunks_kept(store, table, copy[copier.MIGRATED_FROM]):
                counted = f'{family}{CHUNKS_KEPT}'
            if family == PERSONA_LIBRARY and _library_persona(copy[copier.MIGRATED_FROM]) is None:
                counted = f'{family}{NOT_A_PERSONA}'
            if family == DOCSHARES and (stop := _docshare_gone(store, copy, at)) in (NOT_A_ROUTE, PROJECT_DELETING):
                counted = f'{family}{stop}'
            if family == PROJECTS and (stop := _project_row_gone(store, table, copy)) in (NOT_A_ROUTE,
                                                                                          PROJECT_DELETING):
                counted = f'{family}{stop}'
            gone[counted] = gone.get(counted, 0) + 1
    return read


def _docshare_gone(store: Store, copy: Mapping[str, Any], at: str) -> str:
    """What a gone ``docshares`` copy gets (``DOCSHARES``' rule above), its source gone, by its project's state
    (``_project_state``): ``DELETED`` for a link, or a registry row whose link's source is gone too (read strongly
    consistent), of a project whose delete has finished; ``EXPIRED`` for a link of any other project whose copy's
    ``ttl`` has passed by ``at``; ``PROJECT_DELETING`` for a row of a project whose delete is under way; else
    ``NOT_A_ROUTE``."""
    source = copy[copier.MIGRATED_FROM]
    pk, sk = str(source.get('pk') or ''), str(source.get('sk') or '')
    if pk == link_rules.LINK_REGISTRY_PK:
        state = _project_state(store, copy)
        link = {'pk': f'{SHARE_PK_PREFIX}{sk}', 'sk': SHARE_SK}
        if state == PROJECT_DELETED_STATUS and not store.source_exists(PROJECTS_TABLE, link):
            return DELETED
    elif pk.startswith(SHARE_PK_PREFIX) and sk == SHARE_SK:
        state = _project_state(store, copy)
        if state == PROJECT_DELETED_STATUS:
            return DELETED
        if ttl_passed(copy, at):
            return EXPIRED
    else:  # M2 copies no other row of the family (migration_links.py ``check_row``)
        state = None
    return PROJECT_DELETING if state == PROJECT_DELETING_STATE else NOT_A_ROUTE


def _project_row_gone(store: Store, table: str, copy: Mapping[str, Any]) -> str:
    """What a gone ``projects`` copy of ``table`` gets (``PROJECTS``' rule above), its source gone: a project's
    participant link ``DELETED`` whatever the project's state; else by its project's state (``_project_state``):
    ``DELETED`` for a row its project's finished delete removed, or a live project's child row its own route
    deletes; ``PROJECT_DELETING`` while the project's delete is under way; else ``NOT_A_ROUTE``."""
    project, kind, rest = _project_row(copy[copier.MIGRATED_FROM])
    if table == PARTICIPANTS_TABLE:
        return DELETED if project is not None and kind == 'project' and rest.startswith(PARTICIPANT_LINKS) else (
            NOT_A_ROUTE)
    if project is None or (kind == 'project' and rest == 'META') or kind == 'registry':
        return NOT_A_ROUTE  # never deleted in the deployment
    state = _project_state(store, {'project_id': project})
    if state == PROJECT_DELETING_STATE:
        return PROJECT_DELETING
    if state == PROJECT_DELETED_STATUS:
        return DELETED if kind != 'series' or store.partition_empty(PROJECTS_TABLE, f'DCOMMENTS#{rest}') else (
            NOT_A_ROUTE)  # a series' list row goes after its threads
    if state != PROJECT_LIVE_STATE:
        return NOT_A_ROUTE
    return DELETED if rest.startswith(CHILD_DELETES.get(kind, ())) or (kind, rest) == SHARE_POINTER else NOT_A_ROUTE


def _project_row(source: Mapping[str, Any]) -> tuple[str | None, str, str]:
    """A ``projects`` source row's project, kind and the rest of its key: ``project`` (``PROJECT#{p}`` / its sort
    key), ``versions`` (``DOCUMENT_VERSIONS#PROJECT#{p}`` / its sort key), ``comments`` (``DCOMMENTS#{p}#{s}`` / its
    sort key), ``series`` (``COMMENT_SERIES_IDS`` / ``{p}#{s}``: the rest is ``{p}#{s}``), ``registry``
    (``PROJECT_IDS`` / ``{p}``); None for any other (or a project id that is no plain id)."""
    pk, sk = str(source.get('pk') or ''), str(source.get('sk') or '')
    for prefix, kind in (('DOCUMENT_VERSIONS#PROJECT#', 'versions'), ('PROJECT#', 'project')):
        if pk.startswith(prefix):
            project = pk.removeprefix(prefix)
            return (project if project and '#' not in project else None), kind, sk
    if pk.startswith('DCOMMENTS#'):
        project, _, series = pk.removeprefix('DCOMMENTS#').partition('#')
        return (project if project and series else None), 'comments', sk
    if pk == 'COMMENT_SERIES_IDS':
        project, _, series = sk.partition('#')
        return (project if project and series else None), 'series', sk
    if pk == 'PROJECT_IDS':
        return (sk or None), 'registry', sk
    return None, '', sk


#: ``_project_state``'s answer for a project whose delete is under way: its ``META`` fenced (a deletion mark or the
#: ``deleting`` status, shared/project_writes.py ``is_project_tombstone``), not yet the ``deleted`` tombstone.
PROJECT_DELETING_STATE: Final = 'deleting'
#: ... and for a live one (its ``META`` there, no fence).
PROJECT_LIVE_STATE: Final = 'live'


def _project_state(store: Store, copy: Mapping[str, Any]) -> str | None:
    """The deployment's state of the project ``copy`` names (``project_id``), its ``META`` read strongly
    consistent: ``PROJECT_DELETED_STATUS`` once its delete has finished (``status: deleted``, the tombstone the delete
    keeps); ``PROJECT_DELETING_STATE`` while it is under way (``is_project_tombstone``, not yet ``deleted``);
    ``PROJECT_LIVE_STATE`` for a live project; None for no ``META`` or no project named."""
    project = copy.get('project_id')
    if not isinstance(project, str) or not project:
        return None
    meta = store.read_source(PROJECTS_TABLE, project_meta_key(project, workspace=None))  # deployment: the source's
    if meta is None:
        return None
    if meta.get('status') == PROJECT_DELETED_STATUS:
        return PROJECT_DELETED_STATUS
    return PROJECT_DELETING_STATE if is_project_tombstone(dict(meta)) else PROJECT_LIVE_STATE


def _library_persona(source: Mapping[str, Any]) -> str | None:
    """The persona id of a company persona's row (``PROJECT#company_personas`` / ``PERSONA#{id}``, an id of the
    copy's own shape), else None."""
    sk = str(source.get('sk') or '')
    persona = sk.removeprefix(row_objects.PERSONA_SK_PREFIX)
    if source.get('pk') != LIBRARY_PROJECT_PK or persona == sk or not LONG_OPAQUE_ID_RE.fullmatch(persona):
        return None
    return persona


def _pins_kept(store: Store, ws: str, table: str, source: Mapping[str, Any]) -> bool:
    """Whether ``source`` is a pin form's row (``FEEDBACK_FORM`` / ``FORM#pf_…``, a pin form's id: the hard delete's
    own rule) whose pins hold a row in default (``WS#{ws}#PINS#{form}``) or in the deployment (``PINS#{form}``, which
    the pins' copy may still bring into default), each read strongly consistent: so the answer is the same whatever
    order the copy steps ran in."""
    sk = str(source.get('sk') or '')
    if table != 'voc-aggregates' or source.get('pk') != 'FEEDBACK_FORM' or not sk.startswith(PIN_FORM_SK_PREFIX):
        return False
    form = sk.removeprefix('FORM#')
    return is_pin_form_id(form) and any(not store.partition_empty(table, pins_pk(form, workspace=scope))
                                        for scope in (WorkspaceScope(ws), None))


def _library_item_row(source: Mapping[str, Any]) -> str | None:
    """What follows ``ITEM#`` in a library item's row (``LIBRARY`` / ``ITEM#{id}``), whatever its shape; else None."""
    sk = str(source.get('sk') or '')
    if source.get('pk') != library_rules.LIBRARY_PK or not sk.startswith(library_rules.ITEM_SK_PREFIX):
        return None
    return sk.removeprefix(library_rules.ITEM_SK_PREFIX)


def _library_item_id(source: Mapping[str, Any]) -> str | None:
    """The item id of a library item's row, an item's id by its shape (``_library_item_row``), else None."""
    item = _library_item_row(source)
    return item if item is not None and library_rules.is_item_id(item) else None


def _chunks_kept(store: Store, table: str, source: Mapping[str, Any]) -> bool:
    """Whether ``source`` is a library item's row whose passages' partition still holds a row in the deployment
    (``LIBRARY_CHUNKS#{item}``, read strongly consistent)."""
    item = _library_item_id(source)
    return item is not None and not store.partition_empty(table, f'{library_rules.LIBRARY_CHUNKS_PREFIX}{item}')


def gone_verdict(gone: Mapping[str, int]) -> dict[str, Any]:
    """The step's refusal for what it found (empty: none, or only families whose apply is built), by its first cause:
    an unplaced family, then a kept family's gone sources (a persona library row that is not a persona's and a
    review link's or a project's row no route deletes among them), then a row of a project whose delete is under
    way, then a gone
    pin form whose pins hold rows (in default or the deployment), then a gone library item whose passages stand in
    the deployment, then a family whose apply is not built (none since 7.543.00: a guard). ``gone``
    counts every family found, by family, no key, so one walk under the freeze shows them all."""
    # Unplaced on purpose (GONE_UNPLACED) or by none: a family a copy step gained since, not in either list.
    unplaced = {family: count for family, count in gone.items()
                if not family.endswith((NO_TTL, PINS_KEPT, CHUNKS_KEPT, NOT_A_PERSONA, NOT_A_ROUTE, PROJECT_DELETING))
                and (family in GONE_UNPLACED or family not in GONE_POLICY)}
    kept = {family: count for family, count in gone.items()
            if GONE_POLICY.get(family) == GONE_STOP or family.endswith((NO_TTL, NOT_A_PERSONA, NOT_A_ROUTE))}
    not_built = {family: count for family, count in gone.items()
                 if GONE_POLICY.get(family) in (GONE_DELETE, GONE_EXPIRE) and family not in GONE_APPLIED}
    found = dict(sorted(gone.items()))
    if unplaced:
        return {'reason': DELTA_GONE_UNPLACED, 'gone': found}
    if kept:
        return {'reason': DELTA_SOURCE_GONE, 'gone': found}
    if any(family.endswith(PROJECT_DELETING) for family in gone):
        return {'reason': DELTA_PROJECT_DELETING, 'gone': found}
    if any(family.endswith(PINS_KEPT) for family in gone):
        return {'reason': DELTA_GONE_PINS_KEPT, 'gone': found}
    if any(family.endswith(CHUNKS_KEPT) for family in gone):
        return {'reason': DELTA_GONE_CHUNKS_KEPT, 'gone': found}
    if not_built:
        return {'reason': DELTA_NOT_BUILT, 'gone': found}
    return {}


def delta_gone_step(store: Store, dry_run: Callable[[], Mapping[str, Any]], *, apply: bool, holder: str,
                    now: Callable[[], datetime], max_pages: int = m1.MAX_PAGES) -> dict[str, Any]:
    """M3-3b part 3, ``delta-gone`` (M3's delta pass only, last of its steps): every copy table's items of default
    walked, page by page under the hold, each copy's source read again, strongly consistent; a source gone since it
    was copied is counted by family and judged by ``GONE_POLICY`` once the walk has ended (``gone_verdict``). Then its
    object half (7.603.00, ``_walk_objects_gone``; migration_objects_gone.py): each prefix walk's copies in default
    listed beside their sources', a copy whose source is gone named by family and source key (a stop,
    ``delta_source_gone``, nothing deleted: the owner's call), a processed copy due for the expiry runner a note.
    Reads only; resumable (each table's and prefix walk's checkpoint, the pass's own). ``more_pages`` past
    ``max_pages``."""
    report = Reporter(DELTA_GONE, apply, now)
    if not store.delta:
        return report(m1.REFUSED, reason=DELTA_ONLY)
    found = _own_default_ready(store, report, dry_run)
    if not isinstance(found, str):
        return found
    if not apply:
        return report(m1.READY, outcome=WOULD_COPY, workspace_id=found, tables=gone_tables())
    return _recorded(store, holder, report, lambda: _walk_gone(store, found, holder, report, now, max_pages))


def _walk_tables(store: Store, ws: str, holder: str, report: Callable[..., dict[str, Any]], lock: LockState,
                 walk: tuple[str, int, int], load: Callable[[Mapping[str, Any]], dict[str, Any]],
                 on_page: Callable[[str, Any, dict[str, Any], Mapping[str, str]], Any],
                 differs: bool = False) -> tuple[int, list[dict[str, Any]]] | dict[str, Any]:
    """Both ``delta-gone`` walks' loop (``walk``: the walk's step name, ``max_pages`` and the pages walked so far):
    each deployed copy table from its own checkpoint (the pass's: ``walk_step``), its state read back (``load``), one
    page under each hold (``on_page``: it reads and judges or applies the page, writes the checkpoint and answers the
    next cursor), until the table's walk ends. The pages walked and each table's state, or the report to answer: past
    the page cap (``more_pages``), or a stop by name (``_held_or_stopped``; with ``differs``, a copy changed since it
    was read stops the family)."""
    step, max_pages, pages = walk
    states: list[dict[str, Any]] = []
    for table in gone_tables():
        if not store.has_table(table):
            continue
        key = copier.checkpoint_key(ws, table, copier.walk_step(step, store.delta))
        row = store.checkpoint(key) or {}
        state = load(row)
        cursor, done = row.get('cursor'), bool(row.get('done'))
        while not done:
            if pages >= max_pages:
                return report(m1.READY, outcome=MORE_PAGES, workspace_id=ws, pages=pages, **lock.shown())
            walked: list[Any] = []

            def page(table: str = table, cursor: Any = cursor, state: dict[str, Any] = state,
                     key: Mapping[str, str] = key, walked: list[Any] = walked) -> None:
                _still_migrating(store, ws)
                walked.append(on_page(table, cursor, state, key))

            stop = _page_stop(report, ws, pages, lock)

            def changed(family: str, stop: Callable[..., dict[str, Any]] = stop) -> dict[str, Any]:
                return stop(m1.REFUSED, reason=FAMILY_DIFFERS, family=family)

            stopped = _held_or_stopped(store, holder, page, lock, stop, differs=changed if differs else None)
            if stopped is not None:  # the lock yielded or lost, default no longer migrating, an AWS fault: by name
                return stopped
            (cursor,) = walked
            pages += 1
            done = cursor is None
        states.append(state)
    return pages, states


def _checkpointed(store: Store, key: Mapping[str, str], now: Callable[[], datetime], following: Any, done: bool,
                  **fields: Any) -> None:
    """A ``delta-gone`` walk's checkpoint: its own ``fields``, whether the table's walk ended, the next cursor."""
    store.put_checkpoint({**key, **fields, 'done': done, 'release': m1.checkout_version(), 'at': now().isoformat(),
                          **({'cursor': dict(following)} if following else {})}, [])


def _walk_gone(store: Store, ws: str, holder: str, report: Callable[..., dict[str, Any]],
               now: Callable[[], datetime], max_pages: int) -> dict[str, Any]:
    """The walk of ``delta_gone_step`` (``_walk_tables``): the copies read and the gone counted by family into each
    table's checkpoint after each page; once every table is walked, judged (``gone_verdict``), then applied
    (``_apply_gone``) when only families whose apply is built have gone sources."""
    lock = LockState()

    def judge(table: str, cursor: Any, state: dict[str, Any], key: Mapping[str, str]) -> Any:
        items, after = store.scan_default(table, ws, cursor)
        state['read'] += gone_on_page(store, table, items, state['gone'], ws=ws, at=now().isoformat())
        _checkpointed(store, key, now, after, after is None, gone=dict(state['gone']), read=state['read'])
        return after

    walked = _walk_tables(store, ws, holder, report, lock, (DELTA_GONE, max_pages, 0), lambda row: {
        'gone': {str(family): int(count) for family, count in (row.get('gone') or {}).items()},
        'read': int(row.get('read', 0))}, judge)
    if isinstance(walked, dict):
        return walked
    pages, states = walked
    found = _walk_objects_gone(store, ws, holder, report, now, lock, (max_pages, pages))
    if isinstance(found, dict):
        return found
    pages, objects_found = found
    gone: dict[str, int] = {}
    for state in states:
        for family, count in state['gone'].items():
            gone[family] = gone.get(family, 0) + count
    read = sum(state['read'] for state in states)
    verdict = gone_verdict(gone)
    shown = _objects_shown(objects_found)
    if verdict or objects_found['gone']:
        # an object stop alone: the tables' gone sources are ones the policy applies, said apart (``gone_to_apply``)
        verdict = verdict or {'reason': DELTA_SOURCE_GONE, 'gone': {},
                              **({'gone_to_apply': dict(sorted(gone.items()))} if gone else {})}
        judged = {'read': read, 'pages': pages, JUDGED: verdict['reason'], 'gone': verdict['gone'], **shown,
                  **({'gone_to_apply': verdict['gone_to_apply']} if 'gone_to_apply' in verdict else {})}
        stopped = _judged_again_next_run(store, ws, holder, report, now, lock, judged)
        return stopped or report(m1.REFUSED, workspace_id=ws, read=read, pages=pages, **verdict, **shown,
                                 **lock.shown())
    if not gone:
        return report(m1.READY, outcome=CHECKED, workspace_id=ws, read=read, pages=pages, **shown, **lock.shown())
    def noted(status: str, **fields: Any) -> dict[str, Any]:   # the object half's note on every report of the apply
        return report(status, **fields, **shown)

    return _apply_gone(store, ws, holder, noted, now, (max_pages, pages, read), lock)


def _judged_again_next_run(store: Store, ws: str, holder: str, report: Callable[..., dict[str, Any]],
                           now: Callable[[], datetime], lock: LockState,
                           judged: Mapping[str, Any]) -> dict[str, Any] | None:
    """A refused judgement is not kept: each deployed table's judging checkpoint is written back to its start (not
    done, nothing counted), under the hold, so the next run of this freeze walks and judges again once the operator
    has dealt with what stopped it (else a done checkpoint would keep every rerun stopped); default's ``META`` read
    first, as every hold does (``_still_migrating``). None, or the stop by name (``_held_or_stopped``: the hold lost,
    default no longer migrating, an AWS fault) with the refused verdict still in its report and the run's record
    (``judged``: its reason as ``judged``, its counts, the copies read and the pages), so its cause is never lost."""
    def reset() -> None:
        _still_migrating(store, ws)
        for table in gone_tables():
            if store.has_table(table):
                key = copier.checkpoint_key(ws, table, copier.walk_step(DELTA_GONE, store.delta))
                _checkpointed(store, key, now, None, False, gone={}, read=0)
        for each in objects_gone.WALKS:   # the object half too, its pages kept: the refused walk's keys stay readable
            if walk_bucket(store, each):
                key = objects_gone_key(ws, each.family, store.delta)
                _checkpointed(store, key, now, None, False, gone=0, expired=0, read=0,
                              pages=int((store.checkpoint(key) or {}).get('pages', 0)))

    def stop(status: str, **fields: Any) -> dict[str, Any]:
        return report(status, workspace_id=ws, **judged, **fields, **lock.shown())

    return _held_or_stopped(store, holder, reset, lock, stop)


#: delta-gone's object half (7.603.00; migration_objects_gone.py): each prefix walk's checkpoint
#: (``MIGRATION#objects#delta-gone-{family}#delta#{pass}``) and its pages' records of the gone sources' keys
#: (``…#gone#{page:06}#{part:03}``, ``GONE_PART`` keys each, so a record stays far under DynamoDB's 400 KB item; part 0,
#: always written, holds the page's ``parts``: a reader reads only those, so a page redone with fewer leaves none read).
OBJECTS_GONE_TABLE: Final = 'objects'
GONE_PART: Final = 100
#: The keys a report names at most (the records hold them all: ``objects_gone_keys`` in the verify reads them).
GONE_NAMED: Final = 100
#: A copy page's source listing past migration_objects_gone.py's cap: stopped by name, never guessed.
OBJECTS_GONE_TOO_LONG: Final = 'objects_gone_walk_too_long'
#: The raw or the import bucket not found in the stacks (``walk_bucket``): refused by name, never skipped.
OBJECTS_BUCKET_MISSING: Final = 'objects_bucket_missing'


def objects_gone_key(ws: str, family: str, delta: str) -> dict[str, str]:
    """A prefix walk's object-half checkpoint key in the delta pass ``delta``."""
    return copier.checkpoint_key(ws, OBJECTS_GONE_TABLE, copier.walk_step(f'{DELTA_GONE}-{family}', delta))


def objects_gone_records(key: Mapping[str, str], page: int, gone: Sequence[str]) -> list[dict[str, Any]]:
    """A page's records of its gone sources' keys (``GONE_PART`` each), part 0 always (an empty one too)."""
    parts = [list(gone[start:start + GONE_PART]) for start in range(0, len(gone), GONE_PART)] or [[]]
    return [{'pk': key['pk'], 'sk': f"{key['sk']}#gone#{page:06}#{part:03}", 'gone': keys,
             **({'parts': len(parts)} if part == 0 else {})} for part, keys in enumerate(parts)]


def walk_step_records(family: str) -> tuple[str, str]:
    """The checkpoint table and step whose digest records hold a prefix walk's copies (``ObjectPlan.store_name`` and
    ``step``): what M3's verify reads them back against. KeyError for a family no object walk copies."""
    plans = {**dict.fromkeys(objects.COPY_PREFIXES, RAW_PLAN),
             **dict.fromkeys(objects.MEMORY_IMPORTS_PREFIXES, MEMORY_IMPORTS_PLAN),
             **dict.fromkeys(objects.PROCESSED_PREFIXES, PROCESSED_PLAN), ENGINEERING_FAMILY: ENGINEERING_PLAN}
    plan = plans[family]
    return plan.store_name, plan.step


def walk_bucket(store: Store, walk: objects_gone.GoneWalk) -> str | None:
    """The bucket a walk's copies are in (the store's own readers), None only for the engineering bucket a deployment
    without the engineering agents lacks. The raw and the import buckets are in every deployment's stacks: one not
    found raises SetupError (the caller refuses it by name, ``OBJECTS_BUCKET_MISSING``), never read as nothing to
    judge. Every deployed bucket's walk is judged, whatever M2 or the delta copied: copies made after a partial M2
    too."""
    if walk.bucket in (objects_gone.RAW_BUCKET, objects_gone.IMPORT_BUCKET):
        name = store.raw_bucket_name() if walk.bucket == objects_gone.RAW_BUCKET else store.import_bucket_name()
        if not name:   # a store built without its reader: never read as nothing to judge
            raise m1.SetupError(f'no {walk.bucket} bucket named')
        return name
    return store.engineering_bucket()


def _walk_objects_gone(store: Store, ws: str, holder: str, report: Callable[..., dict[str, Any]],
                       now: Callable[[], datetime], lock: LockState,
                       walk: tuple[int, int]) -> tuple[int, dict[str, Any]] | dict[str, Any]:
    """delta-gone's object half (migration_objects_gone.py): each prefix walk's copies a page under each hold, from
    its own checkpoint (resumable: the copy cursor, the counts), the page's gone sources' keys in its records; the
    pages walked and what was found (``gone`` and ``expired`` by family, the first ``GONE_NAMED`` keys), or the report
    to answer (past the page cap, a stop by name)."""
    max_pages, pages = walk
    gone: dict[str, int] = {}
    expired: dict[str, int] = {}
    named: list[dict[str, str]] = []
    for each in objects_gone.WALKS:
        try:
            bucket = walk_bucket(store, each)
        except m1.SetupError:
            return report(m1.REFUSED, reason=OBJECTS_BUCKET_MISSING, family=each.family, workspace_id=ws,
                          **lock.shown())
        if not bucket:
            continue
        key = objects_gone_key(ws, each.family, store.delta)
        row = store.checkpoint(key) or {}
        cursor, done = row.get('cursor'), bool(row.get('done'))
        # a walk from its start (none yet, or reset after a refusal: its pages still name the refused walk's records,
        # which this one overwrites page by page) counts from nothing; a resumed or done one keeps its counts
        kept = bool(cursor) or done
        state = {name: int(row.get(name, 0)) if kept else 0 for name in ('gone', 'expired', 'read', 'pages')}
        while not done:
            if pages >= max_pages:
                return report(m1.READY, outcome=MORE_PAGES, workspace_id=ws, pages=pages, **lock.shown())
            walked: list[str | None] = []

            def page(each: objects_gone.GoneWalk = each, bucket: str = bucket, cursor: Any = cursor,
                     state: dict[str, int] = state, key: Mapping[str, str] = key, walked: list[str | None] = walked,
                     ) -> None:
                _still_migrating(store, ws)
                judged = objects_gone.gone_on_page(
                    each, ws, cursor, now=now(),
                    copies=lambda after: store.bucket_page(bucket, each.copies(ws), after),
                    sources=lambda after: store.bucket_page(bucket, each.source, after),
                    head=lambda copy: store.bucket_head(bucket, copy))
                state['gone'] += len(judged.gone)
                state['expired'] += judged.expired
                state['read'] += judged.read
                state['pages'] += 1
                _checkpointed_records(store, key, now, judged.after, objects_gone_records(key, state['pages'],
                                                                                          judged.gone), **state)
                walked.append(judged.after)

            stop = _page_stop(report, ws, pages, lock)

            try:
                stopped = _held_or_stopped(store, holder, page, lock, stop)
            except objects_gone.SourceWalkTooLong as long:
                return stop(m1.REFUSED, reason=OBJECTS_GONE_TOO_LONG, family=long.family)
            if stopped is not None:
                return stopped
            (cursor,) = walked
            pages += 1
            done = cursor is None
        if state['gone']:
            gone[each.family] = state['gone']
            named += [{'family': each.family, 'key': source}
                      for source in objects_gone_keys(store, ws, each.family, GONE_NAMED - len(named))]
        if state['expired']:
            expired[each.family] = state['expired']
    labelled, fault = labelled_gone(store, named, ws) if named else (named, None)
    return pages, {'gone': gone, 'expired': expired, 'named': labelled, 'labels_fault': fault}


def _objects_shown(found: Mapping[str, Any]) -> dict[str, Any]:
    """What a report says of the object half: the gone sources by family and the first keys named (a stop), the
    expired processed copies (a note); nothing when it found none."""
    return {**({'objects_gone': dict(found['gone']), 'objects_gone_named': list(found['named']),
                **labels_unread(found['labels_fault'])}
               if found['gone'] else {}),
            **({'objects_expired': dict(found['expired'])} if found['expired'] else {})}


def _checkpointed_records(store: Store, key: Mapping[str, str], now: Callable[[], datetime], following: Any,
                          records: Sequence[Mapping[str, Any]], **fields: Any) -> None:
    """An object-half checkpoint and its page's records (``put_checkpoint``: plain puts, the records first and the
    checkpoint last; the checkpoint's ``pages`` and each page's part 0 ``parts`` bound what a reader reads)."""
    store.put_checkpoint({**key, **fields, 'done': following is None, 'release': m1.checkout_version(),
                          'at': now().isoformat(), **({'cursor': following} if following else {})}, records)


def objects_gone_keys(store: Store, ws: str, family: str, limit: int | None = None) -> list[str]:
    """The gone sources' keys a prefix walk's object half recorded in this pass, in page order (at most ``limit``):
    each page's parts as its part 0 counts them, the pages as the checkpoint counts them (records of an earlier walk
    of this pass past them are never read). The records are read in their sort order (page, then part) a Query page at
    a time, and no further once ``limit`` keys are found."""
    if limit is not None and limit <= 0:
        return []
    key = objects_gone_key(ws, family, store.delta)
    pages = int((store.checkpoint(key) or {}).get('pages', 0))
    prefix = f"{key['sk']}#gone#"
    found: list[str] = []
    current, parts = 0, 0   # the page being read, and its parts as its part 0 says (none read: none)
    for batch in store.records(ws, prefix):
        for row in batch:
            page, part = (int(number) for number in str(row['sk']).removeprefix(prefix).split('#'))
            if page > pages:
                return found
            if page != current:
                current, parts = page, 0
            if part == 0:
                parts = int(row.get('parts', 0))
            if part >= parts:
                continue   # a part an earlier, longer walk of the page left
            found += [str(name) for name in row.get('gone', [])]
            if limit is not None and len(found) >= limit:
                return found[:limit]
    return found


#: A refused judging walk's verdict, kept in the report of a run whose reset of the walk then stopped
#: (``_judged_again_next_run``).
JUDGED: Final = 'judged'
#: Why a tombstone's copy went: its source was gone from the deployment at the cut-over (an owner's delete since M2).
TOMBSTONE_REASON: Final = 'source_gone_since_m2'


def gone_tombstone(ws: str, family: str, source: Mapping[str, Any], key: bytes,
                   run: tuple[str, str, str]) -> dict[str, Any]:
    """The contentless tombstone of a copy the delta deletes (``TOMBSTONE_SK``): keyed by the family and the keyed
    digest of the source's keys (migration_copy.py ``keyed_digest``, under the migration's own data key, so no one can
    try guesses of a key against it), with ``run`` (the run's holder, the release, when), why (``TOMBSTONE_REASON``)
    and its state (``pending``); no other attribute, no key, no content."""
    holder, release, at = run
    text = json.dumps({name: str(value) for name, value in source.items()}, sort_keys=True, separators=(',', ':'))
    return {'pk': f'WS#{ws}', 'sk': f'{TOMBSTONE_SK}{family}#{copier.keyed_digest(key, text)}', 'family': family,
            'holder': holder, 'release': release, 'at': at, 'reason': TOMBSTONE_REASON, 'state': TOMBSTONE_PENDING}


#: An import run's two rows (shared/import_runs.py): its summary at ``IMPORT_RUN`` / ``{started_at}#{run_id}`` and its
#: detail at ``IMPORT_RUN#{run_id}`` / ``RUN``.
IMPORT_RUN_SUMMARY_PK: Final = 'IMPORT_RUN'
IMPORT_RUN_DETAIL_SK: Final = 'RUN'
#: A gone summary whose run's detail is still live in the deployment: left, counted; its own ttl removes it from
#: default as it does from the deployment. The run's two rows share their ttl, so once the summary's source is swept
#: its detail's ttl has passed too: this is a guard for a detail that does not match (a later ttl, or none). A detail
#: met alone while its source is live is simply not gone (``gone_apply_page`` skips it); its summary takes it later.
DETAIL_WAITING: Final = 'detail_waiting'


def run_detail_of(source: Mapping[str, Any]) -> dict[str, str] | None:
    """The source key of an import run's detail row, from its summary row's source key; None for any other row."""
    if source.get('pk') != IMPORT_RUN_SUMMARY_PK:
        return None
    run_id = str(source.get('sk', '')).rpartition('#')[2]
    return {'pk': f'{IMPORT_RUN_SUMMARY_PK}#{run_id}', 'sk': IMPORT_RUN_DETAIL_SK} if run_id else None


def _with_detail_first(store: Store, ws: str, table: str, copy: Mapping[str, Any],
                       at: str) -> tuple[str, str] | bool:
    """For an import run's summary copy, its detail first (the summary is how default's hard delete and export find
    the detail): its copy in default, when there, expired too once its source is gone or its ``ttl`` has passed by
    ``at`` (the sweep's lag: the run's two rows share their ttl, so a passed one is the same expiry; the migration's copy
    read; one changed since stops the family). The expired detail copy's key, or True, when the summary may go; False
    when its detail is still live in the deployment (``DETAIL_WAITING``). Any other copy: True."""
    detail = run_detail_of(copy[copier.MIGRATED_FROM])
    if detail is None:
        return True
    key = {**detail, 'pk': copier.default_prefix(ws) + detail['pk']}
    there = store.read_copy(table, key)
    if there is None:
        return True
    if copier.MIGRATED_AT not in there or there.get(copier.MIGRATED_FROM) != detail:
        raise copier.FamilyDiffers('import_runs')  # a row at the detail's key that is not the migration's copy of it
    if not ttl_passed(there, at) and store.source_exists(table, detail):
        return False
    if not store.delete_copy(table, there) and store.read_copy(table, there) is not None:
        raise copier.FamilyDiffers('import_runs')
    return key['pk'], key['sk']


def _has_ttl(item: Mapping[str, Any]) -> bool:
    """Whether ``item`` holds a ``ttl`` DynamoDB's sweep acts on: a number of epoch seconds. A string or a bool is
    none (the sweep ignores it), so a copy holding one is never taken for an expiry."""
    ttl = item.get('ttl')
    return isinstance(ttl, (int, Decimal)) and not isinstance(ttl, bool)


def ttl_passed(item: Mapping[str, Any], at: str) -> bool:
    """Whether ``item``'s ``ttl`` (epoch seconds, a number) is at or before ``at`` (an ISO time): DynamoDB's sweep
    will remove it, and readers already take it for gone. No ttl, or one that is no number (``_has_ttl``): never."""
    return _has_ttl(item) and item['ttl'] <= datetime.fromisoformat(at).timestamp()


def _still_gone(store: Store, ws: str, table: str, family: str, copy: Mapping[str, Any],
                tombstones: tuple[tuple[str, str, str, bytes], set[str]]) -> bool:
    """Whether a copy of a family whose apply is built still has its source gone (read again). A copy kept because its
    source is there again (an operator's restore between two runs, which the freeze does not stop) has its pending
    tombstone, left by an earlier run stopped before the delete, removed, so the completed apply never confirms a
    delete that did not happen (D5). ``tombstones``: the run and the apply's one read of default's pending tombstones
    (their sort keys), so a live copy costs no write and no read (only a digest, while any tombstone is pending)."""
    if family not in GONE_APPLIED:
        return False
    if not store.source_exists(table, copy[copier.MIGRATED_FROM]):
        return True
    run, pending = tombstones
    if not pending:
        return False
    holder, release, at, key = run
    tombstone = gone_tombstone(ws, family, copy[copier.MIGRATED_FROM], key, (holder, release, at))
    if tombstone['sk'] in pending:
        store.drop_pending_tombstone(tombstone)
        pending.discard(tombstone['sk'])
    return False


def gone_apply_page(store: Store, ws: str, table: str, items: Iterable[Mapping[str, Any]], counts: dict[str, int],
                    held: Callable[[], None], noted: Callable[[], None], run: tuple[str, str, str, bytes],
                    pending: set[str]) -> None:
    """Each of a page's copies in a family whose apply is built whose source is still gone (read again): the hold
    renewed (``held``: PageLockHeld when lost); for a ``delete`` family its tombstone put ``pending``; the copy deleted
    only while it is the migration's copy read (``delete_copy``; one gone already, its own ttl's sweep, counts as
    deleted; one still there and changed is copier.FamilyDiffers, its pending tombstone removed first); the tombstone
    confirmed; counted ``{family}#{deleted|expired}`` and noted at once (``noted``: the checkpoint); then for a listing
    family its listing row dropped once the partition it lists is empty in default (``_drop_listing``). A review
    link's row is judged again first, and a registry row's link copy goes before it (``_link_first``); a project's
    row likewise, its objects or a series' threads first (``_project_objects_first``). A copy skipped because its
    source is there again has its pending tombstone (``pending``, the apply's sort keys) removed
    (``_still_gone``)."""
    # an import run's detail its summary took on this page, a library item's passages its row took, and a link's copy
    # its registry row took, and a series' threads its list row took
    taken: set[tuple[str, str]] = set()
    waiting = 0
    for copy in items:
        family = gone_family(table, copy)
        if (str(copy.get('pk')), str(copy.get('sk'))) in taken:
            continue
        if family is None or not _still_gone(store, ws, table, family, copy, (run, pending)):
            continue
        held()
        _refuse_pins_kept(store, ws, table, family, copy[copier.MIGRATED_FROM])
        if family == 'library':  # its passages' copies first, each skipped when this page reaches it
            taken |= _library_item_first(store, ws, table, copy, counts, (held, noted, run))
        if family == PERSONA_LIBRARY:  # its avatars' copies first
            _persona_avatar_first(store, ws, table, copy, counts, (held, noted, run))
        expiry = None
        if family == DOCSHARES:  # a registry row's link first; each judged again as it stands now
            expiry, link = _link_first(store, ws, table, copy, counts, (held, noted, run))
            taken |= link
        if family == PROJECTS:  # judged again; its objects, or a series' threads, first
            taken |= _project_objects_first(store, ws, table, copy, counts, (held, noted, run))
        detail = _with_detail_first(store, ws, table, copy, run[2]) if family == 'import_runs' else True
        if detail is False:
            waiting += 1  # counted with the page's end, so a redone page never counts it twice
            continue
        if isinstance(detail, tuple):  # expired with its summary: counted once, never again on this page
            taken.add(detail)
            counts[f'{family}#{EXPIRED}'] = counts.get(f'{family}#{EXPIRED}', 0) + 1
            noted()  # at once: a stop before the summary's delete keeps the detail's count
        expired = GONE_POLICY[family] == GONE_EXPIRE if expiry is None else expiry
        _delete_gone_copy(store, ws, table, family, copy, run, expired=expired)
        outcome = f"{family}#{EXPIRED if expired else DELETED}"
        counts[outcome] = counts.get(outcome, 0) + 1
        noted()
        if family in copier.LISTING_FAMILIES:
            _drop_listing(store, ws, table, family, copy)
    if waiting:  # the page's waiting summaries, into the counts the page's end checkpoints
        counted = f'import_runs#{DETAIL_WAITING}'
        counts[counted] = counts.get(counted, 0) + waiting


def _delete_gone_copy(store: Store, ws: str, table: str, family: str, copy: Mapping[str, Any],
                      run: tuple[str, str, str, bytes], *, expired: bool) -> None:
    """One gone copy's delete: for a ``delete`` family its tombstone put ``pending`` (only if new: a redone
    page's is there already), the copy deleted only while it is the migration's copy read (one gone already
    counts as deleted; one still there and changed is copier.FamilyDiffers, its pending tombstone removed first),
    then the tombstone confirmed; an expiry's copy with no tombstone."""
    holder, release, at, key = run
    tombstone = None if expired else gone_tombstone(ws, family, copy[copier.MIGRATED_FROM], key,
                                                    (holder, release, at))
    if tombstone is not None:
        store.put_tombstone(tombstone)
    if not store.delete_copy(table, copy) and store.read_copy(table, copy) is not None:
        if tombstone is not None:
            store.drop_pending_tombstone(tombstone)
        raise copier.FamilyDiffers(family)  # still there, and no longer the copy read
    if tombstone is not None:
        store.save_tombstone({**tombstone, 'state': TOMBSTONE_DELETED})


def _link_first(store: Store, ws: str, table: str, copy: Mapping[str, Any], counts: dict[str, int],
                hold: tuple[Callable[[], None], Callable[[], None], tuple[str, str, str, bytes]]
                ) -> tuple[bool, set[tuple[str, str]]]:
    """Before a gone ``docshares`` copy goes: judged again as it stands now (``_docshare_gone``; a stop: NotARoute,
    nothing deleted); for a registry row (its project's delete finished), its link's copy in default first, when
    there (the migration's copy of the link's source naming the registry row's project, else FamilyDiffers),
    deleted with its tombstone, counted and noted at once, so default's hard delete, which finds a link through its
    registry row, never loses one. Whether ``copy`` expires, and the link's copy it deleted, for the page to skip."""
    held, noted, run = hold
    outcome = _docshare_gone(store, copy, run[2])
    if outcome in (NOT_A_ROUTE, PROJECT_DELETING):
        raise NotARoute(DOCSHARES, DELTA_SOURCE_GONE if outcome == NOT_A_ROUTE else DELTA_PROJECT_DELETING)
    source = copy[copier.MIGRATED_FROM]
    if source.get('pk') != link_rules.LINK_REGISTRY_PK:
        return outcome == EXPIRED, set()
    link = {'pk': f"{SHARE_PK_PREFIX}{source.get('sk')}", 'sk': SHARE_SK}
    there = store.read_copy(table, {**link, 'pk': copier.default_prefix(ws) + link['pk']})
    if there is None:
        return False, set()
    if (copier.MIGRATED_AT not in there or there.get(copier.MIGRATED_FROM) != link
            or there.get('project_id') != copy.get('project_id')):
        raise copier.FamilyDiffers(DOCSHARES)  # a row at the link's key that is not the migration's copy of it
    held()
    _delete_gone_copy(store, ws, table, DOCSHARES, there, run, expired=False)  # its project's delete took it
    outcome = f'{DOCSHARES}#{DELETED}'
    counts[outcome] = counts.get(outcome, 0) + 1
    noted()
    return False, {(str(there['pk']), str(there['sk']))}


def _project_objects_first(store: Store, ws: str, table: str, copy: Mapping[str, Any], counts: dict[str, int],
                           hold: tuple[Callable[[], None], Callable[[], None], tuple[str, str, str, bytes]]
                           ) -> set[tuple[str, str]]:
    """Before a gone ``projects`` copy goes: judged again as it stands now (``_project_row_gone``; a stop:
    NotARoute, nothing deleted) and still the migration's copy read (``_still_the_copy_read``); then, as M2 copied
    them (call 3), its objects' copies, each deleted with every version and recorded (``_delete_object_copy``),
    counted and noted at once: a prototype's page, a product document's two files (``_row_moves``), a persona's
    avatar copies stamped as the project's (``_project_avatars``); for a comment series' list row, its threads'
    copies first, each with its tombstone. The threads' copies it deleted, for the page to skip."""
    held, noted, run = hold
    outcome = _project_row_gone(store, table, copy)
    if outcome in (NOT_A_ROUTE, PROJECT_DELETING):
        raise NotARoute(PROJECTS, DELTA_SOURCE_GONE if outcome == NOT_A_ROUTE else DELTA_PROJECT_DELETING)
    there = _still_the_copy_read(store, table, copy, PROJECTS)
    source = there[copier.MIGRATED_FROM]
    project, kind, rest = _project_row(source)
    taken: set[tuple[str, str]] = set()
    if kind == 'series':  # its threads' copies, every one: the deployment's partition was read empty
        series = f'DCOMMENTS#{rest}'
        own = (f'{copier.default_prefix(ws)}PROJECT#{project}', f'COMMENT_SERIES#{rest.partition("#")[2]}')
        if (there.get('pk'), there.get('sk')) != own:  # its own key, the series' list row in its project
            raise copier.FamilyDiffers(PROJECTS)
        threads = list(store.query_partition(table, f'{copier.default_prefix(ws)}{series}'))
        if any(not _own_copy(thread, ws, series) for thread in threads):  # all checked before the first delete
            raise copier.FamilyDiffers(PROJECTS)
        for thread in threads:
            held()
            _delete_gone_copy(store, ws, table, PROJECTS, thread, run, expired=False)
            taken.add((str(thread['pk']), str(thread['sk'])))
            counts[f'{PROJECTS}#{DELETED}'] = counts.get(f'{PROJECTS}#{DELETED}', 0) + 1
            noted()
        return taken
    if table != PROJECTS_TABLE:  # a participant link names no object
        return taken
    if not _own_copy(there, ws, str(source.get('pk'))):  # its objects are its own row's, never another's
        raise objects.ObjectRefused(PROJECTS, row_objects.OBJECT_ELSEWHERE)
    counted = f'{PROJECTS}#{OBJECTS_DELETED}'
    tagged: list[tuple[row_objects.Move, str | None]] = [(move, None) for move in _row_moves(
        there, ws, store.raw_bucket_name())]
    if kind == 'project' and project is not None and rest.startswith(row_objects.PERSONA_SK_PREFIX):
        tag, avatars, listed = _project_avatars(store, ws, project, there, run[3])
        for _ in _settled_pending(store, ws, tag, listed, run[3], family=PROJECTS):
            counts[counted] = counts.get(counted, 0) + 1
            noted()
        tagged += [(move, tag) for move in avatars]
    for move, tag in tagged:
        held()
        if _delete_object_copy(store, ws, move, run, persona=tag) == row_objects.COPY_DELETED:
            counts[counted] = counts.get(counted, 0) + 1
            noted()
    return taken


def _own_copy(copy: Mapping[str, Any], ws: str, source_pk: str) -> bool:
    """Whether ``copy`` is the migration's copy (``migrated_at``) of a row of the deployment's partition
    ``source_pk``, at default's prefix plus that row's own key."""
    source = copy.get(copier.MIGRATED_FROM)
    return (copier.MIGRATED_AT in copy and isinstance(source, Mapping) and source.get('pk') == source_pk
            and (copy.get('pk'), copy.get('sk')) == (f'{copier.default_prefix(ws)}{source_pk}', source.get('sk')))


def _row_moves(copy: Mapping[str, Any], ws: str, bucket: str) -> list[row_objects.Move]:
    """The page and document objects M2 copied for the row ``copy`` is (migration_row_objects.py ``moves_of`` on
    its source row as M2 read it: its keys, and its document keys without default's prefix; the avatar is the
    folder's, ``_project_avatars``), each deleted with no check of its source (the deployment's own delete takes it
    after the row, best effort). ObjectRefused (``object_elsewhere``) for a key outside default's prefix or one
    ``moves_of`` refuses."""
    source = copy[copier.MIGRATED_FROM]
    row = {name: value for name, value in copy.items() if name != row_objects.AVATAR_ATTRIBUTE}
    row.update(pk=source.get('pk'), sk=source.get('sk'))
    prefix = f'ws/{ws}/'
    for name in row_objects.DOCUMENT_KEY_ATTRIBUTES:
        key = row.get(name)
        if key in (None, ''):
            continue
        if not isinstance(key, str) or not key.startswith(prefix):
            raise objects.ObjectRefused(PROJECTS, row_objects.OBJECT_ELSEWHERE)
        row[name] = key.removeprefix(prefix)
    try:
        moves = row_objects.moves_of(row, ws, bucket)
    except row_objects.Refused as refused:
        raise objects.ObjectRefused(PROJECTS, row_objects.OBJECT_ELSEWHERE) from refused
    return [replace(move, check_source=False) for move in moves]


def _project_avatars(store: Store, ws: str, project: str, copy: Mapping[str, Any], key: bytes
                     ) -> tuple[str, list[row_objects.Move], set[str]]:
    """Every copy in a project persona's avatar folder (``ws/{d}/avatars/{id}/``, ``persona_avatar_copies``: a
    regenerated persona's earlier images too) stamped as ``project``'s, as the deployment's persona and project
    deletes sweep only those (a persona id is not unique across projects); one unstamped or another project's is
    kept. A key of markers alone (M2 writes none: what an interrupted delete of the delta's own left) goes too,
    as the library's do. The tag its records carry (the keyed digest of ``{project}#{persona}``, under ``key``, the
    migration's data key, so a record names no id: a stopped run's pending record is settled by it,
    ``_settled_pending``), the moves, and every key listed. A persona whose id is not of the copy's shape (a legacy
    row: M2 copies one only with no avatar) has no folder of the migration's: no moves. A listing refused is the
    family's stop."""
    persona = str(copy.get('sk', '')).removeprefix(row_objects.PERSONA_SK_PREFIX)
    tag = copier.keyed_digest(key, f'{project}#{persona}')
    if not LONG_OPAQUE_ID_RE.fullmatch(persona):
        return tag, [], set()
    try:
        copies = store.persona_avatar_copies(ws, persona)
    except objects.ObjectRefused as refused:
        raise objects.ObjectRefused(PROJECTS, refused.reason) from refused
    moves = [row_objects.Move(listed.removeprefix(f'ws/{ws}/'), listed, PROJECTS, check_source=False)
             for listed, owner in copies if owner in (project, row_objects.MARKERS_ONLY)]
    return tag, moves, {listed for listed, _owner in copies}


def _library_item_first(store: Store, ws: str, table: str, copy: Mapping[str, Any], counts: dict[str, int],
                        hold: tuple[Callable[[], None], Callable[[], None], tuple[str, str, str, bytes]]
                        ) -> set[tuple[str, str]]:
    """Before a gone library item's copy goes (only its row lets default's hard delete reach its passages): first,
    with nothing of the item deleted yet, an item row whose id has no item id's shape refuses (``malformed_id``),
    the deployment's passages are read again (any left: ``ChunksKept``; every passage's source is in that
    partition) and the item's copy read again (no longer the migration's copy read: FamilyDiffers); then its
    passages' copies, each with its tombstone, then its objects' copies, each deleted with every version and recorded
    (``_delete_object_copy``), each counted and noted at once. The passages' copies it deleted, for the page to
    skip; any other row of the family: none."""
    source = copy[copier.MIGRATED_FROM]
    item = _library_item_id(source)
    taken: set[tuple[str, str]] = set()
    if item is None:
        if _library_item_row(source) is not None:  # never an item's row deleted without its objects
            raise objects.ObjectRefused('library', library_rules.MALFORMED_ID)
        return taken
    held, noted, run = hold
    # Before anything is deleted (an object's delete cannot be undone): the judge's own rule read again, and the
    # item's copy still the migration's copy read.
    if _chunks_kept(store, table, source):
        raise ChunksKept
    _still_the_copy_read(store, table, copy, 'library')
    source_pk = f'{library_rules.LIBRARY_CHUNKS_PREFIX}{item}'
    passages = list(store.query_partition(table, f'{copier.default_prefix(ws)}{source_pk}'))
    # (8.00.00 review) every passage the migration's copy of a row of the deployment's passage partition, all checked
    # before the first delete (as a comment series' threads are): never a half-swept item, never another's row
    if any(not _own_copy(chunk, ws, source_pk) for chunk in passages):
        raise copier.FamilyDiffers('library')
    for chunk in passages:  # each source in the partition just read empty
        held()
        _delete_gone_copy(store, ws, table, 'library', chunk, run, expired=False)
        taken.add((str(chunk['pk']), str(chunk['sk'])))
        counts[f'library#{DELETED}'] = counts.get(f'library#{DELETED}', 0) + 1
        noted()
    for move in library_rules.moves_of(item, ws):
        held()
        if _delete_object_copy(store, ws, move, run) == row_objects.COPY_DELETED:
            counts[f'library#{OBJECTS_DELETED}'] = counts.get(f'library#{OBJECTS_DELETED}', 0) + 1
            noted()
    return taken


def _still_the_copy_read(store: Store, table: str, copy: Mapping[str, Any], family: str) -> dict[str, Any]:
    """``copy`` read again, strongly consistent: still the migration's copy the page read (its ``migrated_at`` and
    ``migrated_from``), else FamilyDiffers (gone, or written since); the row as read."""
    there = store.read_copy(table, copy)
    if there is None or there.get(copier.MIGRATED_AT) != copy.get(copier.MIGRATED_AT) or (
            there.get(copier.MIGRATED_FROM) != copy.get(copier.MIGRATED_FROM)):
        raise copier.FamilyDiffers(family)
    return dict(there)


def _persona_avatar_first(store: Store, ws: str, table: str, copy: Mapping[str, Any], counts: dict[str, int],
                          hold: tuple[Callable[[], None], Callable[[], None], tuple[str, str, str, bytes]]) -> None:
    """Before a gone company persona's copy goes, as the deployment's delete sweeps its persona's folder: a library
    row that is not a well-formed persona's refuses (``not_a_persona``: the judge stops on one first); the copy read
    again (``_still_the_copy_read``), its own key default's prefix plus its source's (else ``object_elsewhere``) and
    the avatar it names held to its own folder (migration_row_objects.py ``copied_avatar_key``, a check only); then
    every copy in that folder (``persona_avatar_copies``: a regenerated persona's earlier images too) by its owner
    stamp, all read before the first delete. A copy stamped as the library's, or a key of markers alone, is deleted
    with every version and recorded (``_delete_object_copy``, the record naming the persona's id), counted and noted
    at once; one stamped as another project's, or with no stamp, is kept, as the deployment's own sweep keeps it. A
    record a stopped run left ``pending`` whose copy has no version left (no longer listed) is settled ``deleted`` and
    counted first (``_settled_pending``). The deployment's objects are never read here: its sweep runs after the
    row's delete, best effort, so a source left there is no reason to keep default's copy."""
    if _library_persona(copy[copier.MIGRATED_FROM]) is None:
        raise objects.ObjectRefused(PERSONA_LIBRARY, NOT_A_PERSONA.removeprefix('#'))
    held, noted, run = hold
    there = _still_the_copy_read(store, table, copy, PERSONA_LIBRARY)
    source = there[copier.MIGRATED_FROM]
    if (there.get('pk'), there.get('sk')) != (f"{copier.default_prefix(ws)}{source.get('pk')}", source.get('sk')):
        raise objects.ObjectRefused(PERSONA_LIBRARY, row_objects.OBJECT_ELSEWHERE)  # its folder is another row's
    row_objects.copied_avatar_key(there, ws, store.raw_bucket_name(), PERSONA_LIBRARY)
    persona = row_objects.checked_persona(there, PERSONA_LIBRARY)
    copies = store.persona_avatar_copies(ws, persona)
    counted = f'{PERSONA_LIBRARY}#{OBJECTS_DELETED}'
    for _ in _settled_pending(store, ws, persona, {key for key, _owner in copies}, run[3]):
        counts[counted] = counts.get(counted, 0) + 1
        noted()
    for key, owner in copies:
        if owner not in (COMPANY_PERSONAS_CONTAINER, row_objects.MARKERS_ONLY):
            continue  # another project's or unstamped: kept, as the deployment keeps it
        held()
        move = row_objects.Move(key.removeprefix(f'ws/{ws}/'), key, PERSONA_LIBRARY, check_source=False)
        if _delete_object_copy(store, ws, move, run, persona=persona) == row_objects.COPY_DELETED:
            counts[counted] = counts.get(counted, 0) + 1
            noted()


def _settled_pending(store: Store, ws: str, persona: str, listed: set[str], key: bytes, *,
                     family: str = PERSONA_LIBRARY) -> list[dict[str, Any]]:
    """Each object record of ``persona``'s copies a stopped run left ``pending`` whose copy is no longer in its
    folder (no version or marker left: the listing takes them all), saved ``deleted``; those settled. A record names
    its copy by a keyed digest only, so a listed copy's digest is how it is told apart."""
    digests = {copier.keyed_digest(key, each) for each in listed}
    settled = []
    for row in store.object_records(ws, f'{OBJECT_DELETE_SK}{family}#'):
        digest = str(row['sk']).rsplit('#', 1)[-1]
        if row.get('persona') == persona and row.get('state') == row_objects.COPY_PENDING and digest not in digests:
            store.save_tombstone({**row, 'state': row_objects.COPY_DELETED})
            settled.append(row)
    return settled


def _delete_object_copy(store: Store, ws: str, move: row_objects.Move, run: tuple[str, str, str, bytes], *,
                        persona: str | None = None) -> str:
    """One object copy's delete (``delete_row_copy``), its contentless record (``OBJECT_DELETE_SK``, the keyed
    digest of the copy's key; its state, who, when, why) written at each state, through the tombstones' own write
    and read (``save_tombstone``, ``checkpoint``: one row of voc-workspaces by its key). A copy no version of which
    is left with its record still ``pending`` (a stop after the delete, before the record said so) is settled
    ``deleted``. A persona's copy's record also names the persona's id (an id, no key: ``_settled_pending``)."""
    holder, release, at, key = run
    row = {'pk': f'WS#{ws}', 'sk': f'{OBJECT_DELETE_SK}{move.family}#{copier.keyed_digest(key, move.target)}',
           'family': move.family, 'holder': holder, 'release': release, 'at': at, 'reason': TOMBSTONE_REASON,
           **({'persona': persona} if persona else {})}

    def record(state: str) -> None:
        store.save_tombstone({**row, 'state': state})

    outcome = store.delete_row_copy(ws, move, record)
    left = store.checkpoint({'pk': row['pk'], 'sk': row['sk']}) if outcome == row_objects.COPY_ABSENT else None
    if left is not None and left.get('state') == row_objects.COPY_PENDING:
        record(row_objects.COPY_DELETED)
        return row_objects.COPY_DELETED
    return outcome


def _refuse_pins_kept(store: Store, ws: str, table: str, family: str | None, source: Mapping[str, Any]) -> None:
    """Before a gone copy's delete: a pin form whose pins hold rows now (``_pins_kept``: in default or the
    deployment), written since the walk judged it (the judging walk's checkpoint is kept across the runs of one
    walk), is never deleted, as its row is how default's hard delete finds those pins: PinsKept."""
    if family == 'feedback_forms' and _pins_kept(store, ws, table, source):
        raise PinsKept


def _drop_listing(store: Store, ws: str, table: str, family: str, copy: Mapping[str, Any]) -> None:
    """The listing row of the partition ``copy`` sat in (migration_copy.py ``listing_of``, as its source listed it),
    dropped only once that partition holds nothing more in default and only while the row is the migration's own
    (``delete_copy``, its marks as read); a partition still holding a copy keeps its listing."""
    partition = copier.table_keys(table)[0]
    if not store.partition_empty(table, str(copy[partition])):
        return
    source = {**copy, **copy[copier.MIGRATED_FROM]}
    listing = copier.listing_of(table, family, source, ws)
    if listing is None:
        return
    listed_in = copier.listing_table(table, family)
    there = store.read_copy(listed_in, listing)
    if there is not None and copier.MIGRATED_AT in there and not store.delete_copy(listed_in, there):
        raise copier.FamilyDiffers(family)


def _applied(counts: Mapping[str, int], kind: str) -> dict[str, int]:
    return {key.rpartition('#')[0]: count for key, count in sorted(counts.items()) if key.endswith(f'#{kind}')}


def _apply_gone(store: Store, ws: str, holder: str, report: Callable[..., dict[str, Any]], now: Callable[[], datetime],
                walked: tuple[int, int, int], lock: LockState) -> dict[str, Any]:
    """The apply's walk (``_walk_tables``, ``walked``: ``max_pages``, the pages walked so far, the copies read), once the
    judging walk ended with only families whose apply is built: each table again from its own checkpoint
    (``DELTA_GONE_APPLY``), each gone copy of an expiring family deleted with the hold renewed first, the counts
    checkpointed after each delete (the page's own cursor kept, so a stop redoes the page) and the next cursor at the
    page's end. A copy changed since it was read stops the family (``family_differs``), the copy kept."""
    max_pages, pages, read = walked
    data_key = store.migration_key(ws, True)  # the tombstones' digests' key: M2's own data key (M2 made it)
    # read once per apply: a pending tombstone of a copy whose source came back is removed as its page meets it
    pending = {str(tombstone['sk']) for tombstone in store.pending_tombstones(ws)}

    def apply(table: str, cursor: Any, state: dict[str, Any], key: Mapping[str, str]) -> Any:
        items, after = store.scan_default(table, ws, cursor)

        def held() -> None:
            if not store.renew_lock(holder):
                raise PageLockHeld(MIGRATION_LOCK)

        gone_apply_page(store, ws, table, items, state, held,
                        lambda: _checkpointed(store, key, now, cursor, False, applied=dict(state)),
                        (holder, m1.checkout_version(), now().isoformat(), data_key), pending)
        _checkpointed(store, key, now, after, after is None, applied=dict(state))
        return after

    applied = _walk_tables(store, ws, holder, report, lock, (DELTA_GONE_APPLY, max_pages, pages), lambda row: {
        str(name): int(count) for name, count in (row.get('applied') or {}).items()}, apply, differs=True)
    if isinstance(applied, dict):
        return applied
    pages, states = applied
    counts: dict[str, int] = {}
    for state in states:
        for name, count in state.items():
            counts[name] = counts.get(name, 0) + count
    for tombstone in store.pending_tombstones(ws):
        # A completed apply leaves a pending tombstone only where its delete went through and its confirmation did
        # not (a stop between the two): every refused delete removed its own, and a copy kept because its source came
        # back (an operator's restore, which the freeze does not stop) had its own removed as its page met it, so
        # each is confirmed now.
        store.save_tombstone({**tombstone, 'state': TOMBSTONE_DELETED})
    return report(m1.READY, outcome=APPLIED, workspace_id=ws, read=read, pages=pages,
                  expired=_applied(counts, EXPIRED), deleted=_applied(counts, DELETED),
                  **({OBJECTS_DELETED: gone_objects} if (gone_objects := _applied(counts, OBJECTS_DELETED)) else {}),
                  **({'waiting': waiting} if (waiting := _applied(counts, DETAIL_WAITING)) else {}), **lock.shown())


#: Each step's run, by its name on the command line.
STEP_RUNS: Final = {CREATE_DEFAULT: create_default_step, MEMBERS: members_step,
                    **{step: copy_step(step) for step in COPY_STEPS}, PLUGINS: plugins_step,
                    DESIGN_TOOLS: design_tools_step, RADAR_EXA: radar_exa_step, OBJECTS: objects_step,
                    ENGINEERING_OBJECTS: engineering_objects_step, MEMORY_IMPORTS: memory_imports_step,
                    IMPORT_PROCESSED: import_processed_step, DELTA_GONE: delta_gone_step}
#: The steps that walk pages, given the operator's ``--max-pages``.
PAGED_STEPS: Final = frozenset({*COPY_STEPS, OBJECTS, ENGINEERING_OBJECTS, MEMORY_IMPORTS, IMPORT_PROCESSED,
                                DELTA_GONE})


# ── The AWS wiring (main) ────────────────────────────────────────────────────

def first_item_time(description: Mapping[str, Any]) -> str | None:
    """A table's creation time (``DescribeTable``'s ``Table``) as UTC ISO, or None for a table restored from a backup
    (it holds items older than itself) or one with no creation time."""
    if description.get('RestoreSummary'):
        return None
    created = description.get('CreationDateTime')
    return created.astimezone(UTC).isoformat() if isinstance(created, datetime) else None


#: The ingestion stack's shared secret (``new secretsmanager.Secret(this, 'VocApiSecrets', …)``).
PLUGIN_SETTINGS_LOGICAL_ID: Final = 'VocApiSecrets'
#: The API stack's workspaces function (lib/stacks/api-workspaces-lambda.ts ``'WorkspacesApi'``), whose
#: ``ENABLED_SOURCES`` is the deployment's ceiling (scripts/workspaces/enable_all_plugins.py reads it the same way).
WORKSPACES_API_LOGICAL_ID: Final = 'WorkspacesApi'


def _physical(resources: Iterable[Mapping[str, Any]], kind: str, logical: str) -> str:
    """The physical id of the one ``kind`` resource whose logical id is ``logical``'s; SetupError when none."""
    found = next((str(resource['PhysicalResourceId']) for resource in resources
                  if resource.get('ResourceType') == kind
                  and m1.is_logical(str(resource.get('LogicalResourceId', '')), logical)), None)
    if found is None:
        raise m1.SetupError(f'no {logical} in the stacks')
    return found


def erasure_reach(lambdas: Any, resources: Iterable[Mapping[str, Any]], prefix: str) -> frozenset[str]:
    """The ids voc-retention's ``MIGRATION_DEFAULT_WORKSPACE`` and ``ENGINEERING_WORKSPACE`` name (its erasure walks
    each beside ``default``); empty when neither is set or the stacks hold no retention function (fail closed: the
    gated steps refuse). One GetFunctionConfiguration, the call ``ceiling`` makes."""
    function = next((str(resource['PhysicalResourceId']) for resource in resources
                     if resource.get('ResourceType') == 'AWS::Lambda::Function'
                     and m1.quiet.is_named(str(resource.get('PhysicalResourceId', '')), RETENTION_FUNCTION, prefix)),
                    None)
    if function is None:
        return frozenset()
    variables = (lambdas.get_function_configuration(FunctionName=function).get('Environment') or {}).get('Variables')
    named = ((variables or {}).get(name) for name in (MIGRATION_DEFAULT_ENV, ENGINEERING_WORKSPACE_ENV))
    return frozenset(str(value) for value in named if value)


def enabled_sources(configuration: Mapping[str, Any]) -> list[str]:
    """The ``ENABLED_SOURCES`` of a function's configuration (``GetFunctionConfiguration``); SetupError when it is
    not a JSON list of plugin ids."""
    raw = configuration.get('Environment', {}).get('Variables', {}).get('ENABLED_SOURCES', '')
    try:
        plugins = json.loads(raw)
    except ValueError as error:
        raise m1.SetupError('ENABLED_SOURCES is not a JSON list of plugin ids') from error
    if not isinstance(plugins, list) or not all(isinstance(plugin, str) for plugin in plugins):
        raise m1.SetupError('ENABLED_SOURCES is not a JSON list of plugin ids')
    return plugins


def checkout_plugins(plugins: Path = m1.PLUGINS_DIR) -> list[str]:
    """Each plugin of the checkout (migration_people.py ``checkout_plugins``); SetupError when the checkout has no
    plugins folder (run from a clean checkout of the release: without it a removed plugin's keys could be misread)."""
    if not plugins.is_dir():
        raise m1.SetupError('no plugins folder in this checkout')
    return m1.people.checkout_plugins(plugins)


def _never_written(_client: Any, _secret_id: str, _secrets: dict) -> None:
    """The migration reads the shared secret only: it never writes it."""
    raise RuntimeError('the migration never writes the shared secret')


def parameter_prefix(prefix: str) -> str:
    """The workspaces' parameters' prefix (lib/utils/workspace-secrets.ts): ``/voc/ws``, or ``/<prefix>-voc/ws``."""
    return f'/{prefix}-voc/ws' if prefix else '/voc/ws'


def design_parameter_name(prefix: str) -> str:
    """The deployment's design-tool tokens' name (8.00.00, lib/utils/deployment-parameters.ts; the secret
    ``voc/design-integrations`` before, which the stack's update copied once): ``/voc/design/integrations``, or
    ``/<prefix>-voc/design/integrations``."""
    return f'/{prefix}-voc/design/integrations' if prefix else '/voc/design/integrations'


def exa_parameter_name(prefix: str) -> str:
    """The deployment's Radar Exa key's name (lib/utils/radar-exa-parameter.ts): ``/voc/radar/exa-api-key``, or
    ``/<prefix>-voc/radar/exa-api-key``."""
    return f'/{prefix}-voc/radar/exa-api-key' if prefix else '/voc/radar/exa-api-key'


def deployment_exa_key(ssm: Any, name: str) -> str | None:
    """The deployment's Exa key, decrypted, or None when none is stored (``ParameterNotFound``); every other failure
    raises as boto3 raised it (the step's error, recorded), never read as "no key"."""
    try:
        value = ssm.get_parameter(Name=name, WithDecryption=True)['Parameter']['Value']
    except ClientError as error:
        if error.response.get('Error', {}).get('Code') == 'ParameterNotFound':
            return None
        raise
    return value if isinstance(value, str) and value else None


def clear_plugin_values(ssm: Any, prefix: str, view: Any, plugin: str, held: Mapping[str, Any]) -> None:
    """M3's delta mirroring a plugin whose whole settings the deployment cleared (the "mirror" decision, 2026-12-10):
    only while default holds what the step judged (``held``: its credentials and its list, read again), its config
    list first, in one transaction with its history row conditioned on that row (shared/plugin_configs.py
    ``delete_configs``), then its credentials parameter. Anything else there, or a list changed meanwhile, stops the
    step as ``plugin_differs``, nothing more deleted. SSM's delete takes no condition: a write to the parameter in the
    moment between the read and the delete is the one window, as for a put. A stop between the two deletes is
    finished by the next pass: the pass's record names the clear, each key's digest, before either delete."""
    values, row = read_plugin_values(ssm, prefix, view, plugin)
    if copier.canonical(values) != copier.canonical(held):
        raise copier.FamilyDiffers(plugin)
    if row is not None:
        try:
            delete_configs(view, plugin, replaced=row, deleted_by=MIGRATION_ACTOR)
        except ConflictError as error:
            raise copier.FamilyDiffers(plugin) from error
    delete_credentials(ssm, prefix, view.scope.ws, plugin)


def _not_deployed(deployment: m1.Deployment, table: str) -> bool:
    """Whether ``table`` is one a deployment may leave out (migrate_default.py ``OPTIONAL_FAMILY_TABLES``) and this one
    has not: its step walks nothing. Any other table missing is a KeyError when walked, as before."""
    return table in m1.OPTIONAL_FAMILY_TABLES and table not in deployment.family_tables


@dataclass(frozen=True)
class LockWiring:
    """A store's migration lock on boto3 (shared/migration_lock.py, voc-aggregates): its take, release and renewal."""

    take: Callable[[str], None]
    release: Callable[[str], None]
    renew: Callable[[str], bool]


def lock_wiring(aggregates: Any, now: Callable[[], datetime]) -> LockWiring:
    """M2's and M3's stores' lock. A step stops when refused (never tries again), so it never marks the row: it would
    overwrite the mark of an erasure that waits."""
    return LockWiring(take=lambda holder: migration_lock.take(aggregates, holder, now(), mark=False),
                      release=lambda holder: migration_lock.release(aggregates, holder, now()),
                      renew=lambda holder: migration_lock.renew(aggregates, holder, now()))


def neither_group_count(aws: Any, pool: str | None, max_pages: int) -> int:
    """How many of the pool's accounts are in neither group (migration_people.py ``outside``, in bounded pages);
    SetupError with no user pool in the core stack."""
    if pool is None:
        raise m1.SetupError(f'no {m1.people.USER_POOL_LOGICAL_ID} in the core stack')
    return len(m1.people.outside(m1.people.pool_people(aws.client('cognito-idp'), pool, max_pages)))


def pool_person_sub(aws: Any, pool: str | None) -> Callable[[str], str | None]:
    """The ``engineering-audit`` step's people (stream R3A): the sub of the pool's account whose sub or username a
    recorded name is (migration_audit_people.py ``cognito_person_sub``); SetupError, when asked, with no user pool in
    the core stack (never a copy that drops a person it could have named)."""
    def person_sub(name: str) -> str | None:
        if pool is None:
            raise m1.SetupError(f'no {m1.people.USER_POOL_LOGICAL_ID} in the core stack')
        return audit_people.cognito_person_sub(aws.client('cognito-idp'), pool)(name)
    return person_sub


def shared_client(aws: Any, name: str) -> Callable[[], Any]:
    """One ``name`` client of ``aws``, made on its first use and then shared: a client is safe to share between
    threads, a Session making clients from several threads at once is not."""
    made: list[Any] = []
    lock = threading.Lock()

    def client() -> Any:
        with lock:
            if not made:
                made.append(aws.client(name))
            return made[0]
    return client


def store_for(aws: Any, deployment: m1.Deployment, now: Callable[[], datetime] = m1.utc_now,
              max_pages: int = m1.MAX_PAGES, prefix: str = '') -> Store:
    dynamodb = aws.resource('dynamodb')
    workspaces, aggregates = m1.control_tables(dynamodb, deployment)
    feedback = deployment.family_tables['voc-feedback']
    pool = m1.user_pool(deployment.resources)
    parameters = parameter_prefix(prefix)
    lock = lock_wiring(aggregates, now)
    s3_reader = shared_client(aws, 's3')   # the read-back's threads share one client

    def core_key() -> str:
        cmk = m1.kms_key(deployment.resources)
        if cmk is None:
            raise m1.SetupError(f'no {m1.KMS_KEY_LOGICAL_ID} in the core stack')
        return cmk

    def plugin_store(ws: str, plugin: str) -> WorkspaceStore:
        return WorkspaceStore(aws.client('ssm'), ws_table(WorkspaceScope(ws), aggregates), prefix=parameters,
                              plugins=(plugin,), key_id=core_key(), actor=lambda: MIGRATION_ACTOR)

    def read_secret(logical: str) -> dict[str, Any]:
        """A secret of the stacks, read only (the migration never writes one)."""
        secret_id = _physical(deployment.resources, 'AWS::SecretsManager::Secret', logical)
        clients = StoreClients(shared_secret=secret_id, secrets_client=aws.client('secretsmanager'), ssm_client=None,
                               put_secret=_never_written)
        return SharedSecretStore(clients).read()

    def save_plugin_values(ws: str, plugin: str, values: dict[str, Any]) -> None:
        writer = plugin_store(ws, plugin)
        # What default holds (the step compared it under the lock, and nothing else writes a migrating default), so
        # the write changes only what differs and is never a blind one.
        writer.read()
        writer.write({f'{plugin}_{key}': value for key, value in values.items()})

    def ceiling() -> list[str]:
        function = _physical(deployment.resources, 'AWS::Lambda::Function', WORKSPACES_API_LOGICAL_ID)
        return enabled_sources(aws.client('lambda').get_function_configuration(FunctionName=function))

    def members() -> list[tuple[Any, str]]:
        if pool is None:
            raise m1.SetupError(f'no {m1.people.USER_POOL_LOGICAL_ID} in the core stack')
        return [(listed_account(user), role)
                for user, role in m1.people.members_to_be(aws.client('cognito-idp'), pool, max_pages)]

    def raw_bucket() -> str:  # read when the objects step first needs it (M1's lookup: SetupError when absent)
        return m1.bucket_names(deployment.resources)['raw']

    def projects() -> Any:  # voc-projects, named only by the projects' steps (another step's deployment needs none)
        return dynamodb.Table(deployment.family_tables[PROJECTS_TABLE])

    return Store(
        default_holder=lambda: m1.slug_holder(workspaces, DEFAULT_WORKSPACE_SLUG),
        meta=lambda ws: m1.workspace_meta(workspaces, ws),
        first_item_time=lambda: first_item_time(aws.client('dynamodb').describe_table(TableName=feedback)['Table']),
        operator=lambda: m1.s0.applied_by(str(aws.client('sts').get_caller_identity()['Arn'])),
        take_lock=lock.take, release_lock=lock.release, renew_lock=lock.renew,
        create=lambda created_at: create_default(workspaces, created_at),
        members=members, person_sub=pool_person_sub(aws, pool),
        add_member=lambda ws, account, role: add_migration_member(
            workspaces, ws, DEFAULT_WORKSPACE_NAME, DEFAULT_WORKSPACE_SLUG, account, role, MIGRATION_ACTOR),
        remove_member=lambda ws, sub, role: remove_migration_member(
            workspaces, ws, sub, role, MIGRATION_ACTOR),
        set_member_role=lambda ws, sub, before, role: set_migration_role(
            workspaces, ws, sub, before, role, MIGRATION_ACTOR),
        neither_group=lambda: neither_group_count(aws, pool, max_pages),
        has_my_workspaces_row=lambda ws, sub: my_workspaces_row_exists(workspaces, ws, sub),
        membership_ended=lambda ws, sub, before_page: membership_ended_by_audit(workspaces, ws, sub, before_page),
        record_run=lambda holder, report: record_run(aggregates, holder, report, m1.checkout_version(),
                                                     now().isoformat()),
        migration_key=lambda ws, create: migration_key(workspaces, aws.client('kms'), m1.kms_key(deployment.resources),
                                                       ws, create),
        has_table=lambda table: not _not_deployed(deployment, table),
        scan_page=lambda table, cursor: scan_page(dynamodb.Table(deployment.family_tables[table]), cursor,
                                                  copier.SCAN_LIMIT, keys=copier.table_keys(table)),
        put_copy=lambda table, item: put_new(dynamodb.Table(deployment.family_tables[table]), item,
                                             keys=copier.table_keys(table)),
        read_copy=lambda table, item: read_item(dynamodb.Table(deployment.family_tables[table]), item,
                                                keys=copier.table_keys(table)),
        replace_copy=lambda table, copied, there: replace_ours(dynamodb.Table(deployment.family_tables[table]), copied,
                                                               there),
        scan_default=lambda table, ws, cursor: scan_default_page(
            dynamodb.Table(deployment.family_tables[table]), ws, cursor, copier.SCAN_LIMIT,
            keys=copier.table_keys(table), prefixes=default_prefixes(table, ws)),
        source_exists=lambda table, keys: read_item(dynamodb.Table(deployment.family_tables[table]), keys,
                                                    keys=copier.table_keys(table)) is not None,
        delete_copy=lambda table, copy: delete_ours(dynamodb.Table(deployment.family_tables[table]), copy,
                                                    keys=copier.table_keys(table)),
        partition_empty=lambda table, pk: partition_empty(dynamodb.Table(deployment.family_tables[table]), pk,
                                                          keys=copier.table_keys(table)),
        put_tombstone=lambda row: put_new(workspaces, row),
        save_tombstone=lambda row: workspaces.put_item(Item=dict(row)),
        drop_pending_tombstone=lambda row: drop_pending(workspaces, row),
        pending_tombstones=lambda ws: pending_tombstones(workspaces, ws),
        checkpoint=lambda key: read_item(workspaces, key),
        step_records=lambda ws, sort_key: step_records(workspaces, ws, sort_key),
        records=lambda ws, prefix: records_pages(workspaces, ws, prefix),
        erasure_waiting=lambda: erasure_waiting(aggregates, now()),
        put_checkpoint=lambda row, records: put_checkpoint(workspaces, row, records),
        is_member=lambda ws, sub: stored_role(workspaces, ws, sub) is not None,
        ceiling=ceiling,
        erasure_reach=lambda: erasure_reach(aws.client('lambda'), deployment.resources, prefix),
        brief_citations_indexed=lambda: backfill_done(aggregates),
        restart_review_citations=lambda: restart_review_walk(aggregates),
        known_plugins=checkout_plugins,
        shared_secret=lambda: read_secret(PLUGIN_SETTINGS_LOGICAL_ID),
        default_plugin_values=lambda ws, plugin: read_plugin_values(
            aws.client('ssm'), parameters, ws_table(WorkspaceScope(ws), aggregates), plugin)[0],
        save_plugin_values=save_plugin_values,
        clear_plugin_values=lambda ws, plugin, held: clear_plugin_values(
            aws.client('ssm'), parameters, ws_table(WorkspaceScope(ws), aggregates), plugin, held),
        enable_plugin=lambda ws, plugin: enable_migration_plugin(workspaces, ws, plugin, MIGRATION_ACTOR),
        design_secret=lambda: read_object_parameter(aws.client('ssm'), design_parameter_name(prefix)),
        default_design_tools=lambda ws: read_design_tools(aws.client('ssm'), parameters, ws),
        save_design_tools=lambda ws, tokens: save_design_tools(aws.client('ssm'), parameters, ws, stored={},
                                                               values=tokens, key_id=core_key()),
        clear_design_tools=lambda ws: delete_design_tools(aws.client('ssm'), parameters, ws),
        deployment_exa_key=lambda: deployment_exa_key(aws.client('ssm'), exa_parameter_name(prefix)),
        default_exa_key=lambda ws: read_radar_exa_key(aws.client('ssm'), parameters, ws),
        save_default_exa_key=lambda ws, key: save_radar_exa_key(aws.client('ssm'), parameters, ws, key,
                                                                key_id=core_key()),
        clear_default_exa_key=lambda ws: delete_radar_exa_key(aws.client('ssm'), parameters, ws),
        raw_bucket_name=raw_bucket,
        created_at=lambda ws: workspace_created_at(workspaces, ws),
        object_copied=lambda key: objects.object_exists(aws.client('s3'), raw_bucket(), key),
        object_listed=lambda key: objects.listed_object(aws.client('s3'), raw_bucket(), key),
        copy_matches=lambda family, key, copied: objects.copy_matches(aws.client('s3'), raw_bucket(), family, key,
                                                                      copied),
        lower_earliest_date=lambda ws, day: lower_earliest_date(aggregates, ws, day, now().isoformat()),
        object_page=lambda prefix, after: objects.listing_page(aws.client('s3'), raw_bucket(), prefix, after),
        copy_object=lambda ws, family, listed, renew: objects.copy_object(aws.client('s3'), raw_bucket(), ws, family,
                                                                          listed, renew),
        query_partition=lambda table, pk: query_partition(dynamodb.Table(deployment.family_tables[table]), pk,
                                                          max_pages),
        put_registered=lambda item, project, ws, at: put_registered(projects(), item, project, ws, at),
        project_claim=lambda project: claim_workspace(projects(), project),
        put_claim=lambda project, ws, at: put_claim(projects(), project, ws, at),
        read_source=lambda table, key: read_item(dynamodb.Table(deployment.family_tables[table]), key),
        copy_row_object=lambda ws, move, key, renew: row_objects.copy_row_object(aws.client('s3'), raw_bucket(), ws,
                                                                                 move, key, renew),
        # E2: the engineering workspace bucket M1 finds (its blocker bucket, by its logical id; None when not deployed).
        engineering_bucket=lambda: m1.blocker_bucket(deployment.resources, ENGINEERING_BUCKET),
        import_bucket_name=lambda: m1.bucket_names(deployment.resources)['import'],
        bucket_page=lambda bucket, prefix, after: objects.listing_page(aws.client('s3'), bucket, prefix, after),
        bucket_object=lambda bucket, family, listed: objects.read_listed(aws.client('s3'), bucket, family, listed),
        bucket_head=lambda bucket, key: objects_gone.expiry.head_or_none(aws.client('s3'), bucket, key),
        gone_erased=lambda labels: gone_labels.erased_ids(aggregates, labels),
        source_erasure_runs=lambda: gone_labels.source_runs(aggregates),
        copy_versions=lambda bucket, ws, key: copy_versions(aws.client('s3'), bucket, ws, key),
        read_back_object=lambda bucket, key: objects.read_back_copy(s3_reader(), bucket, key),
        bucket_copy=lambda bucket, ws, family, listed, renew, target, rewrite: objects.copy_object(
            aws.client('s3'), bucket, ws, family, listed, renew, target=target, placed=objects.placed_by_caller,
            rewrite=rewrite),
        recopy_row_object=lambda ws, move, key, renew: row_objects.copy_row_object(
            aws.client('s3'), raw_bucket(), ws, move, key, renew, recopy=True),
        deployment_boards=lambda: list_boards(dynamodb.Table(deployment.family_tables[FEATURE_REQUESTS_TABLE])),
        board_audience=lambda ws: read_item(dynamodb.Table(deployment.family_tables[PARTICIPANTS_TABLE]),
                                            board_audience_key(workspace=WorkspaceScope(ws))),
        write_board_audience=lambda ws, row: write_derived_row(
            dynamodb.Table(deployment.family_tables[PARTICIPANTS_TABLE]), row, workspace=WorkspaceScope(ws)),
        delete_row_copy=lambda ws, move, record: row_objects.delete_row_copy(aws.client('s3'), raw_bucket(), ws, move,
                                                                         record),
        persona_avatar_copies=lambda ws, persona: row_objects.persona_avatar_copies(
            aws.client('s3'), raw_bucket(), ws, persona, PERSONA_LIBRARY),
        object_records=lambda ws, prefix: records_beginning(workspaces, ws, prefix),
    )


#: The migration's data key's row in default's control partition: the key KMS generated under the customer-managed
#: key, kept only wrapped (the design's "stored digests are keyed"), destroyed with the records by the cleanup.
MIGRATION_KEY_SK: Final = 'MIGRATION#key'


def migration_key(workspaces: Any, kms: Any, cmk: str | None, ws: str, create: bool) -> bytes:
    """The migration's plaintext data key for default: unwrapped from its row, or, with ``create`` and no row yet,
    generated (AES-256 under the customer-managed key) and its wrapped form put only if new (a second taker's put is
    refused and it unwraps the first's). ``b''`` without ``create`` and no row; SetupError with no key in the stack."""
    key = {'pk': f'WS#{ws}', 'sk': MIGRATION_KEY_SK}
    row = workspaces.get_item(Key=key, ConsistentRead=True).get('Item')
    if row is None:
        if not create:
            return b''
        if cmk is None:
            raise m1.SetupError(f'no {m1.KMS_KEY_LOGICAL_ID} in the core stack')
        made = kms.generate_data_key(KeyId=cmk, KeySpec='AES_256', EncryptionContext=_key_context(ws))
        try:
            workspaces.put_item(Item={**key, 'wrapped': made['CiphertextBlob']},
                                ConditionExpression='attribute_not_exists(pk)')
            return bytes(made['Plaintext'])
        except ClientError as error:
            if not is_conditional_check_failure(error):
                raise
        row = workspaces.get_item(Key=key, ConsistentRead=True)['Item']
    wrapped = row['wrapped']
    return bytes(kms.decrypt(CiphertextBlob=bytes(getattr(wrapped, 'value', wrapped)),
                             EncryptionContext=_key_context(ws))['Plaintext'])


def _key_context(ws: str) -> dict[str, str]:
    """The data key's encryption context: it unwraps only for this purpose and this workspace (KMS refuses another)."""
    return {'purpose': 'voc-migration-digests', 'workspace_id': ws}


#: A Scan filter keeping out a workspace's items (``WS#ws_`` and its id): the deployment's, and every other form
#: (the engineering agents' literal ``WS#default#…`` among them), are classified by their keys.
WORKSPACE_ITEMS_PREFIX: Final = 'WS#ws_'


def scan_page(table: Any, cursor: Mapping[str, Any] | None, limit: int | None = None, *,
              keys: Sequence[str] = copier.DEFAULT_TABLE_KEYS) -> tuple[list[dict[str, Any]], dict[str, Any] | None]:
    """One strongly consistent Scan page of ``table``'s whole items but a workspace's (by its partition attribute,
    ``keys[0]``: ``source`` in voc-watermarks), and the next cursor (``limit``: the items a page reads, DynamoDB's 1 MB
    page by default)."""
    return _filtered_scan(table, cursor, limit, keys[0], 'NOT begins_with(#partition, :ws)',
                          {':ws': WORKSPACE_ITEMS_PREFIX})


def _filtered_scan(table: Any, cursor: Mapping[str, Any] | None, limit: int | None, partition: str, condition: str,
                   values: Mapping[str, str]) -> tuple[list[dict[str, Any]], dict[str, Any] | None]:
    """One strongly consistent Scan page of ``table`` whose items' ``partition`` attribute meets ``condition``
    (``#partition`` and ``values`` in it), and the next cursor."""
    request: dict[str, Any] = {'ConsistentRead': True, 'FilterExpression': condition,
                               'ExpressionAttributeNames': {'#partition': partition},
                               'ExpressionAttributeValues': dict(values), **({'Limit': limit} if limit else {})}
    if cursor:
        request['ExclusiveStartKey'] = dict(cursor)
    response = table.scan(**request)
    after = response.get('LastEvaluatedKey')
    return list(response.get('Items', [])), dict(after) if after else None


def default_prefixes(table: str, ws: str) -> list[str]:
    """Every prefix a copy of ``table``'s items takes in default's scope: ``WS#{ws}#``, and each head a family of the
    table puts the scope after (migration_copy.py ``SCOPED_HEADS``: voc-agents' ``CONNECTIONS#{ws}``, ``ISSUE_RUN#{ws}``,
    ``ISSUE_TRIAGE#{ws}``; a workspace id is of one length, so no other workspace's key begins with one)."""
    heads = [head for (named, _family), found in copier.SCOPED_HEADS.items() if named == table for head in found]
    return [f'WS#{ws}#', *(f'{head}{ws}' for head in heads)]


def scan_default_page(table: Any, ws: str, cursor: Mapping[str, Any] | None, limit: int | None = None, *,
                      keys: Sequence[str] = copier.DEFAULT_TABLE_KEYS, prefixes: Sequence[str] = ()
                      ) -> tuple[list[dict[str, Any]], dict[str, Any] | None]:
    """One strongly consistent Scan page of ``table``'s items in default's scope (its partition attribute,
    ``keys[0]``, under any of ``prefixes``, by default ``WS#{ws}#``), and the next cursor."""
    starts = list(prefixes) or [f'WS#{ws}#']
    values = {f':p{index}': start for index, start in enumerate(starts)}
    return _filtered_scan(table, cursor, limit, keys[0],
                          ' OR '.join(f'begins_with(#partition, {name})' for name in values), values)


def erasure_waiting(aggregates: Any, now: datetime) -> bool:
    """Whether an erasure (or a retention window) of the deployment's scope was refused the migration lock within
    ``WANTED_FOR`` and has not taken it since: the lock row's mark (shared/migration_lock.py ``wanted``), one
    strongly consistent GetItem of one key. Another migration step's mark is not yielded to (two steps yielding to
    each other would both stop)."""
    wanted_by = migration_lock.wanted(aggregates, now)
    return wanted_by is not None and not wanted_by.startswith(migration_lock.MIGRATION_HOLDER_PREFIX)


def workspace_text(workspaces: Any, ws: str, attribute: str) -> str | None:
    """One text attribute of a workspace's ``META``, read strongly consistent, that attribute only (through an alias,
    so a reserved word such as ``name`` reads); None without one, or when it is no text."""
    row = workspaces.get_item(Key={'pk': f'WS#{ws}', 'sk': 'META'}, ConsistentRead=True, ProjectionExpression='#a',
                              ExpressionAttributeNames={'#a': attribute}).get('Item') or {}
    value = row.get(attribute)
    return value if isinstance(value, str) else None


def workspace_created_at(workspaces: Any, ws: str) -> str | None:
    """A workspace's ``META`` ``created_at`` (``workspace_text``)."""
    return workspace_text(workspaces, ws, 'created_at')


def lower_earliest_date(aggregates: Any, ws: str, day: str, at: str) -> None:
    """Lower default's earliest-date watermark to ``day`` when that is earlier (shared/earliest_date.py
    ``lower_watermark_request``, the aggregator's own conditional update): a refusal is the stored day already as old
    or older, anything else raises."""
    try:
        aggregates.update_item(**lower_watermark_request(day, at, WorkspaceScope(ws)))
    except ClientError as error:
        if not is_conditional_check_failure(error):
            raise


def put_new(table: Any, item: Mapping[str, Any], *, keys: Sequence[str] = copier.DEFAULT_TABLE_KEYS) -> bool:
    """Put ``item`` only if its key is new (``keys[0]``, the table's partition attribute, absent there); False when it
    is taken (anything else raises)."""
    return _put_if(table, item, 'attribute_not_exists(#partition)', {'#partition': keys[0]})


def _put_if(table: Any, item: Mapping[str, Any], condition: str, names: Mapping[str, str],
            values: Mapping[str, Any] | None = None) -> bool:
    """Put ``item`` only if ``condition`` holds; False when it does not (anything else raises)."""
    try:
        table.put_item(Item=dict(item), ConditionExpression=condition, ExpressionAttributeNames=dict(names),
                       **({'ExpressionAttributeValues': dict(values)} if values else {}))
    except ClientError as error:
        if is_conditional_check_failure(error):
            return False
        raise
    return True


def partition_empty(table: Any, pk: str, *, keys: Sequence[str] = copier.DEFAULT_TABLE_KEYS) -> bool:
    """Whether ``table`` holds no item in partition ``pk`` (one strongly consistent Query of at most one item)."""
    response = table.query(KeyConditionExpression='#pk = :pk', ExpressionAttributeNames={'#pk': keys[0]},
                           ExpressionAttributeValues={':pk': pk}, ConsistentRead=True, Limit=1)
    return not response.get('Items')


def drop_pending(workspaces: Any, row: Mapping[str, Any]) -> None:
    """Remove a tombstone only while it is ``pending`` (a refused delete's); a confirmed one is never removed."""
    _delete_if(workspaces, {'pk': row['pk'], 'sk': row['sk']}, '#s = :pending', {'#s': 'state'},
               {':pending': TOMBSTONE_PENDING})


def _delete_if(table: Any, key: Mapping[str, Any], condition: str, names: Mapping[str, str],
               values: Mapping[str, Any]) -> bool:
    """Delete the item at ``key`` only if ``condition`` holds; False when it does not (anything else raises)."""
    try:
        table.delete_item(Key=dict(key), ConditionExpression=condition, ExpressionAttributeNames=dict(names),
                          ExpressionAttributeValues=dict(values))
    except ClientError as error:
        if is_conditional_check_failure(error):
            return False
        raise
    return True


def pending_tombstones(workspaces: Any, ws: str) -> list[dict[str, Any]]:
    """Default's tombstones still ``pending`` (strongly consistent, every page of its control partition's tombstones)."""
    return query_all(workspaces, {
        'KeyConditionExpression': '#pk = :pk AND begins_with(#sk, :tomb)', 'FilterExpression': '#s = :pending',
        'ExpressionAttributeNames': {'#pk': 'pk', '#sk': 'sk', '#s': 'state'},
        'ExpressionAttributeValues': {':pk': f'WS#{ws}', ':tomb': TOMBSTONE_SK, ':pending': TOMBSTONE_PENDING},
        'ConsistentRead': True})


def delete_ours(table: Any, copy: Mapping[str, Any], *, keys: Sequence[str] = copier.DEFAULT_TABLE_KEYS) -> bool:
    """Delete ``copy`` (``delta-gone``'s apply) only if the item at its key is still the migration's copy read
    (``migrated_at`` and ``migrated_from`` as ``copy`` holds them); False when the condition failed (anything else
    raises)."""
    return _delete_if(table, {name: copy[name] for name in keys}, '#at = :at AND #from = :from',
                      {'#at': copier.MIGRATED_AT, '#from': copier.MIGRATED_FROM},
                      {':at': copy[copier.MIGRATED_AT], ':from': copy[copier.MIGRATED_FROM]})


def replace_ours(table: Any, copied: Mapping[str, Any], there: Mapping[str, Any]) -> bool:
    """Put ``copied`` over ``there`` (M3's delta pass), only if the item at its key is still the migration's copy
    read (``migrated_at`` and ``migrated_from`` as ``there`` holds them: a copy put again since, or any other item,
    fails it); False when the condition failed (anything else raises).

    The condition tells the migration's copies apart, not an in-place update that keeps both attributes: that no
    such write reaches default between the read and the put rests on the cut-over's hold (default is ``migrating``,
    which every writer of a workspace refuses, and the erasure waits for the lock M3 holds), not on this check."""
    return _put_if(table, copied, '#at = :at AND #from = :from',
                   {'#at': copier.MIGRATED_AT, '#from': copier.MIGRATED_FROM},
                   {':at': there[copier.MIGRATED_AT], ':from': there[copier.MIGRATED_FROM]})


def query_partition(table: Any, pk: str, max_pages: int) -> list[dict[str, Any]]:
    """Every row of ``table``'s partition ``pk``, strongly consistent, page by page; m1.PageCapReached past
    ``max_pages`` (never part of a partition)."""
    rows: list[dict[str, Any]] = []
    start: Mapping[str, Any] | None = None
    for _page in range(max_pages):
        request: dict[str, Any] = {'KeyConditionExpression': '#pk = :pk', 'ExpressionAttributeNames': {'#pk': 'pk'},
                                   'ExpressionAttributeValues': {':pk': pk}, 'ConsistentRead': True}
        if start:
            request['ExclusiveStartKey'] = dict(start)
        response = table.query(**request)
        rows.extend(response.get('Items', []))
        start = response.get('LastEvaluatedKey')
        if not start:
            return rows
    raise m1.PageCapReached(f'more than {max_pages} pages of the partition {pk}: raise --max-pages')


@contextmanager
def _as_projects_table(table: Any) -> Generator[None]:
    """The workspace layer writes a claim in the projects table only (operator_common.py ``projects_table_named``):
    named so for one write, as it was after. A process naming another table refuses (m1.SetupError): a claim is never
    written where its readers do not look."""
    with projects_table_named(table.name, lambda setting: m1.SetupError(
            f"{setting} names another table than the deployment's voc-projects")):
        yield


def _claimed_with(table: Any, items: Sequence[Mapping[str, Any]], project: str, ws: str, at: str) -> bool:
    """``items`` (each put only if absent) and ``project``'s claim naming ``ws`` (``claim_project_id``, put only if
    absent) in one transaction through default's scoped view of voc-projects; False when it was cancelled."""
    scope = WorkspaceScope(ws)
    entries = [{'Put': {'Item': dict(item), 'ConditionExpression': 'attribute_not_exists(pk)'}} for item in items]
    with _as_projects_table(table):
        try:
            ws_table(scope, table).transact_write_items(
                entries, outside=claim_project_id(project, workspace=scope, claimed_at=at))
        except ClientError as error:
            if error.response.get('Error', {}).get('Code') == 'TransactionCanceledException':
                return False
            raise
    return True


def put_registered(table: Any, item: Mapping[str, Any], project: str, ws: str, at: str) -> bool:
    """Default's registry row ``item`` and ``project``'s claim, together, each only if absent (``_claimed_with``)."""
    return _claimed_with(table, [item], project, ws, at)


def put_claim(table: Any, project: str, ws: str, at: str) -> bool:
    """``project``'s claim naming ``ws`` alone, only if absent; False when one exists."""
    return _claimed_with(table, [], project, ws, at)


def claim_workspace(table: Any, project: str) -> str | None:
    """The workspace id ``project``'s claim names (shared/ws_repo.py ``project_claim``), None with no claim, ``''``
    for a claim naming none (never read as default's)."""
    try:
        scope = project_claim(table, project)
    except ValueError:
        return ''
    return None if scope is None else scope.ws


def read_item(table: Any, item: Mapping[str, Any], *,
              keys: Sequence[str] = copier.DEFAULT_TABLE_KEYS) -> Mapping[str, Any] | None:
    """The item at ``item``'s key (``keys``: ``pk`` and ``sk``, or voc-watermarks' ``source``), read strongly
    consistent, or None."""
    return table.get_item(Key={name: item[name] for name in keys}, ConsistentRead=True).get('Item')


def copy_versions(s3: Any, bucket: str, ws: str, key: str) -> list[dict[str, Any]]:
    """Every version and delete marker of default's copy of the raw or Silver source ``key`` (ListObjectVersions by
    its prefix, paged, the exact key only); none when ``key`` is neither (shared/retention.py ``migration_copy_key``)."""
    copy = migration_copy_key(key, WorkspaceScope(ws))
    if copy is None:
        return []
    found: list[dict[str, Any]] = []
    for page in s3.get_paginator('list_object_versions').paginate(Bucket=bucket, Prefix=copy):
        found += [entry for entry in (*page.get('Versions', []), *page.get('DeleteMarkers', []))
                  if entry.get('Key') == copy]
    return found


#: A gone source's label not read: every key named ``gone (no tombstone)``, the report saying so
#: (``objects_gone_labels``) and why (``objects_gone_labels_fault``: ``LABEL_FAULTS``' name, or ``aws:<code>``, so a
#: refused grant is told from a throttle), never a crash past the stop.
GONE_LABELS_UNREAD: Final = 'unread'
LABEL_FAULTS: Final[Mapping[type[Exception], str]] = {
    gone_labels.TombstonesUnreadable: 'tombstones_unread', gone_labels.SourceRunsTooMany: 'too_many_runs',
    LabelReadNotWired: 'not_wired'}
_LABEL_FAULTS: Final = (*LABEL_FAULTS, ClientError, BotoCoreError)


def _label_fault(fault: Exception) -> str:
    """A label read's fault by name: ``LABEL_FAULTS``', ``aws:<code>`` for a ClientError, ``aws`` for another AWS one."""
    if isinstance(fault, ClientError):
        return f"aws:{fault.response.get('Error', {}).get('Code', 'unknown')}"
    return next((name for kind, name in LABEL_FAULTS.items() if isinstance(fault, kind)), 'aws')


def labelled_gone(store: Store, named: Sequence[Mapping[str, str]], ws: str) -> tuple[list[dict[str, str]], str | None]:
    """``named`` gone sources, each with why it went (shared/gone_labels.py ``label``: ``erased`` or ``gone (no
    tombstone)``), read through the store; and the reads' fault by name (``_label_fault``), None when they went
    through (else every key ``gone (no tombstone)``)."""
    try:
        return gone_labels.label(named, erased=store.gone_erased, runs=store.source_erasure_runs,
                                 versions=lambda key: store.copy_versions(store.raw_bucket_name(), ws, key)), None
    except _LABEL_FAULTS as fault:
        return [{**item, 'kind': gone_labels.NO_TOMBSTONE} for item in named], _label_fault(fault)


def labels_unread(fault: str | None) -> dict[str, str]:
    """What a report says of labels not read: nothing when they were read."""
    return {} if fault is None else {'objects_gone_labels': GONE_LABELS_UNREAD, 'objects_gone_labels_fault': fault}


def put_checkpoint(workspaces: Any, row: Mapping[str, Any], records: Sequence[Mapping[str, Any]]) -> None:
    """The page's digest records, then the checkpoint (the lock's holder is the one writer: plain puts)."""
    for record in records:
        workspaces.put_item(Item=dict(record))
    workspaces.put_item(Item=dict(row))


#: The report's file name, before its step and time (M3's steps give their own: scripts/workspaces/migrate_cutover.py).
REPORT_NAME: Final = 'migrate-copy-m2'


def step_arguments(description: str, steps: Iterable[str], report_name: str) -> argparse.ArgumentParser:
    """A migration script's arguments: its step, ``--apply`` and M1's (``add_dry_run_arguments``); M2's and M3's."""
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument('step', choices=tuple(steps))
    parser.add_argument('--apply', action='store_true', help='write (default: a dry run of the step, nothing written)')
    return m1.add_dry_run_arguments(parser, f'{report_name}-<step>')


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    return step_arguments("The migration's copy into default, one step a run.", STEP_RUNS,
                          REPORT_NAME).parse_args(argv)


def report_path(report: Mapping[str, Any], path: str | None, reports_dir: Path = m1.REPORTS_DIR,
                name: str = REPORT_NAME) -> Path:
    if path:
        return Path(path)
    return reports_dir / f"{name}-{report['step']}-{str(report['checked_at']).replace(':', '')}.json"


def run_and_report(options: argparse.Namespace, context: dict[str, Any], run: Callable[[Any], dict[str, Any]],
                   name: str = REPORT_NAME) -> int:
    """``run(aws)``'s report on boto3 (M1's wiring: the commit and region in ``context``), an error's too, printed
    and written on every outcome; the exit status as M1's (2 when the report could not be written)."""
    try:
        import boto3  # deferred: the module imports, and its tests run, with no AWS configuration

        context['commit'] = m1.checkout_commit()[0]  # in every report, a setup error's too, as M1's
        aws = boto3.session.Session(region_name=options.region)
        context['region'] = aws.region_name
        report = {**run(aws), **context}
    except m1.SetupError as error:
        report = {**m1.error_report(context, str(error)), 'step': options.step}
    except (ClientError, BotoCoreError) as error:
        report = {**m1.error_report(context, m1.s0.error_code(error)), 'step': options.step}
    except Exception as error:  # noqa: BLE001  anything else: its type only, exit 2
        report = {**m1.error_report(context, type(error).__name__), 'step': options.step}
    print(f"{report['step']}: {report['status']} {report.get('outcome') or report.get('reason') or ''}".rstrip())
    try:
        written = m1.write_report(report, report_path(report, options.report, name=name))
        print('report: ' + m1.shown_path(written))
    except OSError as error:
        print(f'the report could not be written: {type(error).__name__}', file=sys.stderr)
        return 2
    return m1.exit_code(report)


def main(argv: list[str] | None = None) -> int:
    """Run the step on boto3 (M1's wiring), write the report on every outcome, print its outcome."""
    options = parse_args(argv)
    context = m1.run_context(options)
    holder = new_holder()

    def dry_run() -> Mapping[str, Any]:  # its own session and stack reads: M1's, unchanged (a few calls more)
        # (7.610.00) without voc-projects' TTL: M3's precondition, never M2's (its steps copy, M3's delta judges ttl)
        return m1.wired_dry_run(options, context, projects_ttl=False)

    def run(aws: Any) -> dict[str, Any]:
        store = store_for(aws, m1.read_deployment(aws, options.prefix), max_pages=options.max_pages,
                          prefix=options.prefix)
        step = STEP_RUNS[options.step]
        paged = {'max_pages': options.max_pages} if options.step in PAGED_STEPS else {}
        return step(store, dry_run, apply=options.apply, holder=holder, now=m1.utc_now, **paged)

    return run_and_report(options, context, run)


if __name__ == '__main__':
    sys.exit(main())
