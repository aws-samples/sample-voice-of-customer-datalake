"""M3-5a: the open-writes steps (docs/multi-workspace.md, "The cut-over mark", step 7; voc-mp-e's 11:0x split of M3-5).

``open_writes(store, default, *, apply, guard, max_pages)`` opens default to its people once M3's mark names it as
where the deployment moved, and before the freeze row's lift. Its caller is M3-5's opening
(scripts/workspaces/migrate_opening.py, 7.525.00), in the run's one hold, after the mark, M3-4's routes, the
counters and step 7's last check, each page renewing the hold through ``guard``; M3-5's close follows (default's
listing row to ``active`` and the freeze's lift, in one transaction). Its four steps, in this order, each its own
function:

1. ``turn_agents_on``: default's copied agents that were on at the source are turned back on. M2's agents copy wrote
   each such agent off (``enabled`` false, ``migration_enabled`` true; a paused one ``paused`` false and its pause kept
   in ``migration_paused``: migration_agents.py ``_copied_off``). Here ``enabled`` is set true again, a kept pause
   restored as the pause it was (``paused`` true, ``paused_at``, ``paused_by``; a ``by`` retention took off stays
   off), both marks dropped, and the row stamped (``updated_at``, ``updated_by`` ``migration``: D4). Each agent's write
   is made only while its mark is there, it has an owner (an erasure that reached its owner turned it off and removed
   ``owner_sub``, jobs/retention/person_fields.py ``_turned_off``: only an admin turns it on again, becoming its owner),
   that owner is one of default's members (7.525.00, 7.504.00's carry: an agent whose owner left default stays off,
   counted ``owner_not_member``, as 7.484.00's enable refuses an owner who left; the turn-on and a check of the owner's
   ``MEMBER#`` row are one transaction, so a removal landing between them is counted ``changed``) and its kept pause
   is the one read; any of those changed meanwhile is counted, never overwritten. A kept pause that
   is not a mapping is counted (``malformed``) and the agent left off. Default's agents are found by its registry
   (``WS#{d}#AGENT_REGISTRY``); workflows are never read (M2 copied them as they were).
   **Precondition for the caller:** a workspace agent turned on is refused by the agents API at this base
   (api/agents_handler.py ``_workspace_agent_fields``, until 3g3-r2's 7.471.00 lifts it) and no heartbeat walks
   default before 3g3-r2's; M3-5 wires this step only on a base that has them.
2. ``clear_pending``: ``migration_pending`` comes off each of default's members' ``USER#{sub}`` / ``WS#{d}`` rows (M2's
   members step wrote it, shared/workspace_members.py ``add_migration_member``; shared/workspace.py
   ``list_my_workspaces`` hides default from them while it is there), found by default's ``MEMBER#`` rows. A member
   with no such row is counted (``missing``: M2 writes both in one transaction).
3. ``bump_version``: default's data_version is bumped once (shared/data_version.py): a backstop, so a read cached
   before the opening is not served after it (the counters' rebuild bumps its own).
4. ``drop_saved_links``: the review links' saved deployment rows (``WS#{d}`` / ``MIGRATION#docshare#{id}``, 7.449.00's
   route) are deleted, the lead's (b) (migration_routes.py, 7.463.00): **the last write under the hold**, as the design
   says, so a run that stops before it still leaves M4's rollback the rows it writes the links back from.

A dry run (``apply`` false) counts what it would change and writes nothing. Each step changes only what is still to
change, so a rerun changes nothing more (the bump excepted: it bumps again, which only invalidates caches). ``guard``
(the hold's renewal; raises ``RouteStopped``) is called before each page, whose writes follow before the next page is
read: a stop ends the run there, ``stopped`` with its reason, the step it stopped in (``stopped_at``) and that step's
counts so far, and no later step runs. Its reasons are codes only. Not here: the mark, the routes, step 7's last
check (the opening's, before this engine runs), M3-5's close (the listing row, the lift) and the schedules (the
run's).
"""
from __future__ import annotations

import sys
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Final

sys.path.insert(0, Path(__file__).parent.resolve().as_posix())  # migration_routes.py, beside this module
sys.path.insert(0, Path(__file__).resolve().parents[2].joinpath('lambda').as_posix())  # shared.*

import migration_routes as routes
from botocore.exceptions import ClientError
from migration_agents import AGENT_PREFIX, META_SK, MIGRATION_ENABLED, MIGRATION_PAUSED

from shared.agent_ids import AGENT_ID_RE
from shared.aws import cancelled_by_condition, is_conditional_check_failure
from shared.data_version import bump_data_version
from shared.platform_workspaces import MIGRATION_ACTOR
from shared.workspace import MIGRATION_PENDING, ROLES
from shared.ws_repo import WorkspaceScope, agent_registry_pk

#: The step's name in the report, and each of its steps'.
OPEN_WRITES: Final = 'open-writes'
TURN_AGENTS_ON: Final = 'turn-agents-on'
CLEAR_PENDING: Final = 'clear-pending'
BUMP_VERSION: Final = 'bump-version'
#: voc-agents, the agents' table (M1's family table name, the stack's).
AGENTS_TABLE: Final = 'voc-agents'
AGGREGATES_TABLE: Final = routes.AGGREGATES_TABLE
MEMBER_SK_PREFIX: Final = 'MEMBER#'
OWNER_FIELD: Final = 'owner_sub'
#: The member check's placeholders, one per role (shared/workspace.py ``ROLES``, the pre-read's own set: round 2's nit).
MEMBER_ROLES: Final = tuple(f':{role}' for role in sorted(ROLES))
#: What step 1 reads of an agent's ``META`` row.
AGENT_FIELDS: Final = ('enabled', OWNER_FIELD, MIGRATION_ENABLED, MIGRATION_PAUSED)
#: The bump's stop reason.
VERSION_NOT_BUMPED: Final = 'data_version_not_bumped'

Row = dict[str, Any]


@dataclass(frozen=True)
class Store:
    """What the steps read and write (``dynamodb_store`` over boto3; a test's fakes otherwise)."""

    #: The routes' store (its pages and reads, its saved links' delete).
    routes: routes.Store
    #: An agent's ``META`` row turned on (``enabled`` true; the kept ``paused`` mapping, when given, restored as the
    #: pause it was; both marks removed; stamped) only while it holds ``migration_enabled`` true, a non-empty owner,
    #: and the kept pause given (none when None), and the owner's member row (its key, the third) stands, in one
    #: transaction: False when any of those does not hold.
    turn_agent_on: Callable[[dict[str, str], Mapping[str, Any] | None, dict[str, str]], bool]
    #: ``migration_pending`` removed from a voc-workspaces ``USER#`` row while it is there: False when it is not.
    clear_pending: Callable[[dict[str, str]], bool]
    #: Default's data_version bumped once: False when the bump failed.
    bump_version: Callable[[str], bool]


class StepStopped(Exception):
    """A step stopped by name, with its counts so far."""

    def __init__(self, step: str, reason: str, counts: Mapping[str, int]) -> None:
        super().__init__(f'{step} stopped: {reason}')
        self.step, self.reason, self.counts = step, reason, dict(counts)


def _written(write: Callable[[], Any]) -> bool:
    """A conditional write's answer: True when made, False when its condition failed (any other error raises)."""
    try:
        write()
    except ClientError as error:
        if is_conditional_check_failure(error):
            return False
        raise
    return True


def _transacted(write: Callable[[], Any]) -> bool:
    """A conditional transaction's answer: True when made, False when one of its conditions failed (any other error,
    a cancellation for another cause included, raises)."""
    try:
        write()
    except ClientError as error:
        if cancelled_by_condition(error):
            return False
        raise
    return True


def _pages(page: Callable[[routes.Cursor], tuple[list[Row], routes.Cursor]], guard: Callable[[], None],
           max_pages: int) -> Iterator[list[Row]]:
    """Each page of ``page`` from the start, ``guard`` called before each is read (RouteStopped stops it); the caller
    writes a page before the next is read. At most ``max_pages`` (more: RouteStopped ``page_cap_reached``)."""
    cursor: routes.Cursor = None
    for _ in range(max_pages):
        guard()
        rows, cursor = page(cursor)
        yield rows
        if not cursor:
            return
    raise routes.RouteStopped(routes.PAGE_CAP_REACHED)


def _stepped(step: str, counts: dict[str, int], walk: Callable[[], None]) -> dict[str, int]:
    """``walk`` run, its stop raised as ``StepStopped`` with ``step``'s counts so far."""
    try:
        walk()
    except routes.RouteStopped as stop:
        raise StepStopped(step, stop.reason, counts) from stop
    return counts


def turn_agents_on(store: Store, scope: WorkspaceScope, *, apply: bool, guard: Callable[[], None],
                   max_pages: int) -> dict[str, int]:
    """Step 1: each of default's registered agents whose ``META`` holds ``migration_enabled`` turned back on."""
    counts = {'read': 0, 'enabled': 0, 'paused_restored': 0, 'changed': 0, 'no_owner': 0, 'owner_not_member': 0,
              'malformed': 0}

    def one(agent: object) -> None:
        if not isinstance(agent, str) or not AGENT_ID_RE.fullmatch(agent):
            return
        counts['read'] += 1
        key = {'pk': f'{scope.prefix}{AGENT_PREFIX}{agent}', 'sk': META_SK}
        meta = store.routes.read_row(AGENTS_TABLE, key, AGENT_FIELDS)
        if meta is None or meta.get(MIGRATION_ENABLED) is not True:
            return
        owner = meta.get(OWNER_FIELD)
        if not isinstance(owner, str) or not owner:
            counts['no_owner'] += 1
            return
        member = {'pk': f'WS#{scope.ws}', 'sk': f'{MEMBER_SK_PREFIX}{owner}'}
        if (store.routes.read_control(member, ('role',)) or {}).get('role') not in ROLES:   # left: stays off
            counts['owner_not_member'] += 1
            return
        kept = meta.get(MIGRATION_PAUSED)
        if kept is not None and not isinstance(kept, Mapping):
            counts['malformed'] += 1
            return
        if apply and not store.turn_agent_on(key, kept, member):
            counts['changed'] += 1
            return
        counts['enabled'] += 1
        counts['paused_restored'] += kept is not None

    def walk() -> None:
        registry = agent_registry_pk(scope)
        for rows in _pages(lambda at: store.routes.query_page(AGENTS_TABLE, registry, AGENT_PREFIX, ('agent_id',), at),
                           guard, max_pages):
            for listed in rows:
                one(listed.get('agent_id'))

    return _stepped(TURN_AGENTS_ON, counts, walk)


def clear_pending(store: Store, scope: WorkspaceScope, *, apply: bool, guard: Callable[[], None],
                  max_pages: int) -> dict[str, int]:
    """Step 2: ``migration_pending`` off each of default's members' ``USER#{sub}`` / ``WS#{d}`` rows."""
    counts = {'read': 0, 'cleared': 0, 'changed': 0, 'missing': 0}

    def one(member: Mapping[str, Any]) -> None:
        sub = str(member.get('sk', '')).removeprefix(MEMBER_SK_PREFIX)
        if not sub:
            return
        counts['read'] += 1
        key = {'pk': f'USER#{sub}', 'sk': f'WS#{scope.ws}'}
        row = store.routes.read_control(key, (MIGRATION_PENDING,))
        if row is None:
            counts['missing'] += 1
            return
        if row.get(MIGRATION_PENDING) is not True:
            return
        if apply and not store.clear_pending(key):
            counts['changed'] += 1
            return
        counts['cleared'] += 1

    def walk() -> None:
        for rows in _pages(lambda at: store.routes.query_control(f'WS#{scope.ws}', MEMBER_SK_PREFIX, (), at),
                           guard, max_pages):
            for member in rows:
                one(member)

    return _stepped(CLEAR_PENDING, counts, walk)


def open_writes(store: Store, default: str, *, apply: bool, guard: Callable[[], None],
                max_pages: int = routes.MAX_PAGES) -> dict[str, Any]:
    """The four steps in order; the report: ``status`` ``ready`` (``outcome`` ``opened``, or ``would_open`` for a dry
    run) or ``stopped`` (``reason``, ``stopped_at``), each step's counts. ValueError for a ``default`` that is no
    workspace id, before anything is read."""
    scope = WorkspaceScope(default)
    report: dict[str, Any] = {'step': OPEN_WRITES, 'workspace_id': scope.ws, 'applied': apply}
    try:
        report['agents'] = turn_agents_on(store, scope, apply=apply, guard=guard, max_pages=max_pages)
        report['members'] = clear_pending(store, scope, apply=apply, guard=guard, max_pages=max_pages)
    except StepStopped as stop:
        key = 'agents' if stop.step == TURN_AGENTS_ON else 'members'
        return {**report, key: stop.counts, 'status': 'stopped', 'reason': stop.reason, 'stopped_at': stop.step}
    report['agents_enabled'] = report['agents']['enabled']
    try:
        guard()
    except routes.RouteStopped as stop:
        return {**report, 'status': 'stopped', 'reason': stop.reason, 'stopped_at': BUMP_VERSION}
    bumped = apply and store.bump_version(scope.ws)
    report['data_version_bumped'] = bumped
    if apply and not bumped:
        # The agents and members are done and stay done; the saved links stay for a rollback: a rerun finishes.
        return {**report, 'status': 'stopped', 'reason': VERSION_NOT_BUMPED, 'stopped_at': BUMP_VERSION}
    links = routes.drop_saved_links(store.routes, scope.ws, apply=apply, guard=guard, max_pages=max_pages)
    report['links'] = {name: links[name] for name in ('read', 'dropped') if name in links}
    if links.get('status') != 'ready':
        return {**report, 'status': 'stopped', 'reason': links.get('reason'), 'stopped_at': routes.DROP_SAVED_LINKS}
    return {**report, 'status': 'ready', 'outcome': 'opened' if apply else 'would_open'}


def dynamodb_store(resource: Any, tables: Mapping[str, str], workspaces_table: str, *,
                   page_rows: int = routes.PAGE_ROWS, clock: Callable[[], datetime] = lambda: datetime.now(UTC)) -> Store:
    """The steps' store over boto3: ``tables`` maps the family tables' logical names (``voc-agents``,
    ``voc-aggregates``) to their deployed names; ``page_rows`` rows a page."""
    route_store = routes.dynamodb_store(resource, tables, workspaces_table, page_rows=page_rows)
    agents, workspaces = resource.Table(tables[AGENTS_TABLE]), resource.Table(workspaces_table)
    aggregates = resource.Table(tables[AGGREGATES_TABLE])

    def turn_agent_on(key: dict[str, str], kept: Mapping[str, Any] | None, member: dict[str, str]) -> bool:
        names = {'#enabled': 'enabled', '#mark': MIGRATION_ENABLED, '#kept': MIGRATION_PAUSED, '#owner': OWNER_FIELD,
                 '#updated_at': 'updated_at', '#updated_by': 'updated_by'}
        owner = member['sk'].removeprefix(MEMBER_SK_PREFIX)   # the owner read: the member row is that owner's
        values: dict[str, Any] = {':on': True, ':empty': '', ':at': clock().isoformat(), ':actor': MIGRATION_ACTOR,
                                  ':owner': owner}
        sets = ['#enabled = :on', '#updated_at = :at', '#updated_by = :actor']
        held = '#mark = :on AND attribute_exists(#owner) AND #owner <> :empty AND #owner = :owner'
        if kept is None:
            held += ' AND attribute_not_exists(#kept)'
        else:
            names['#paused'] = 'paused'
            sets.append('#paused = :on')
            values[':kept'] = dict(kept)
            held += ' AND #kept = :kept'
            for part, field in (('at', 'paused_at'), ('by', 'paused_by')):
                if isinstance(kept.get(part), str) and kept[part]:
                    names[f'#{field}'] = field
                    values[f':{field}'] = kept[part]
                    sets.append(f'#{field} = :{field}')
        return _transacted(lambda: agents.meta.client.transact_write_items(TransactItems=[
            {'Update': {'TableName': agents.name, 'Key': key,
                        'UpdateExpression': f"SET {', '.join(sets)} REMOVE #mark, #kept", 'ConditionExpression': held,
                        'ExpressionAttributeNames': names, 'ExpressionAttributeValues': values}},
            {'ConditionCheck': {'TableName': workspaces.name, 'Key': dict(member),
                                'ConditionExpression': f"#role IN ({', '.join(MEMBER_ROLES)})",
                                'ExpressionAttributeNames': {'#role': 'role'},
                                'ExpressionAttributeValues': {f':{role}': role for role in sorted(ROLES)}}}]))

    def clear(key: dict[str, str]) -> bool:
        return _written(lambda: workspaces.update_item(
            Key=key, UpdateExpression='REMOVE #pending', ConditionExpression='#pending = :on',
            ExpressionAttributeNames={'#pending': MIGRATION_PENDING}, ExpressionAttributeValues={':on': True}))

    return Store(routes=route_store, turn_agent_on=turn_agent_on, clear_pending=clear,
                 bump_version=lambda ws: bump_data_version(aggregates, WorkspaceScope(ws)))
