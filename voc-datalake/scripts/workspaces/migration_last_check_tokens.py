"""3h-M3, step 7's last check of the MCP tokens and OAuth grants (7.603.00, piece 5b; docs/multi-workspace.md, the
cut-over's step 7; voc-lead's ruling 3 of 12-15 01:04 and 13:27): beside ``migration_last_check.py``'s rows and
members, after the mark, in the run's one hold, before ``open_writes``.

Step 5's ``tokens`` route (migration_routes.py) moved every token and grant minted in the deployment to default in
place (voc-projects ``MCPGTOKEN`` / ``TOKEN#{id}``) and recorded each row that serves default by the keyed digest of
its routing fields (``TOKEN_ROUTING_FIELDS``). Nothing else records them, so this check reads them again (a page at
a time, the hold renewed before each, only their routing fields: never a secret's hash) and compares each row that
names default with that record:

* **The stamps pass.** A live token's or grant's use writes ``TOKEN_STAMP_FIELDS`` (the closed list, in
  migration_routes.py beside the routing fields): none is a routing field, none is read or digested, so a stamp-only
  change matches.
* **A revoke during the freeze is carried.** The freeze leaves open what removes access
  (shared/deployment_freeze_routes.py ``REMOVES_ACCESS``): a token's revoke (``DELETE /connect/tokens/<id>``) and a
  grant's (``DELETE /connect/oauth/grants/<id>``) set ``revoked_at``, a routing field, and nothing else of them. A row
  that holds ``revoked_at`` and whose digest without it is the record's is that revoke: re-recorded (a contentless
  carry record under the route's own record, ``MIGRATION#serving#tokens#revoked#{ref}``: the row's digest now and
  as step 5 recorded it, ``ref`` a keyed digest of its key), read back and checked, and named by kind and id: the
  revoke on record before writes open. A rerun under the same freeze finds the record and names the revoke again
  (``carried_earlier``). ``POST /oauth/revoke`` is the sign-in service's alone and changes no row.
* **Anything else stops** (``last_check_tokens_differ``), by count, never a key or a value, judged whole before any
  carry is written (a stop writes nothing): a row naming default that the record does not hold (``unrecorded``: a
  scope widened, a client changed, a grant added or re-consented), a row naming no workspace (``unrouted``: minted
  after step 5's route, which the freeze refuses), a digest of the record no row matches (``gone``: a row
  changed by hand, or a person's own consent approved again from another workspace, which the freeze lets
  through and which replaces the grant, shared/mcp_oauth_store.py ``put_grant``, so it then names that
  workspace). A route whose
  closing record does not say done stops too (``tokens_route_not_done``), as does a carry record that holds no single
  digest and the one it replaced (``carry_record_malformed``). Rows of another workspace are not default's and are
  not compared. The route's record is read a page at a time too, the hold renewed before each.

M4's rollback judges every revoke during the hold by the same rule (migration_routes.py ``digest_before_revoke``:
migration_unroute.py ``revoked_in_hold``), carried or not, and reads none of this check's carry records, so a stop
here always has its way back and no carry record can vouch for a row to the rollback; the carry keeps the revoke
named in this check's answer and on record before writes open.

The platform-admin revoke (``REMOVES_ACCESS``'s platform-admin route) is the sign-in service's group alone: no row
moves, so this check has nothing to compare and reads none (voc-lead, 12-15 13:27 (2)).

The record's digests are of routing fields only, so a change of another field (a token's ``name``) is neither
recorded nor seen: such a field neither routes a request nor decides what it may do."""
from __future__ import annotations

import sys
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any, Final

sys.path.insert(0, str(Path(__file__).resolve().parent))   # this folder

import migration_routes as routes  # this folder: step 5's routes, their record and store
import migration_verify as verify  # this folder: the verify's answers

from shared.mcp_global_tokens import GLOBAL_TOKEN_PK, WORKSPACE_ATTRIBUTE  # lambda/, on the path script_paths set
from shared.mcp_oauth_grants import KIND_OAUTH_GRANT

copier = routes.copier

LAST_CHECK_TOKENS_DIFFER: Final = 'last_check_tokens_differ'
TOKENS_ROUTE_NOT_DONE: Final = 'tokens_route_not_done'
LAST_CHECK_CARRY_FAILED: Final = 'last_check_carry_failed'
#: A carry record under the route's record that holds no one digest and the one it replaced.
CARRY_RECORD_MALFORMED: Final = 'carry_record_malformed'
#: The route's record (migration_routes.py): its pages and closing record, and this check's carry records under it.
ROUTE_PREFIX: Final = f'{routes.SERVING_SK_PREFIX}{routes.ROUTE_TOKENS}#'
CARRY_SK_PREFIX: Final = f'{ROUTE_PREFIX}{routes.CARRY_INFIX}'
END_KEY_SK: Final = f'{ROUTE_PREFIX}{routes.END_SK}'
REVOKE: Final = 'revoke'


def _renewed(renew: Callable[[], bool]) -> None:
    """The hold renewed, or LockLost."""
    if not renew():
        raise verify.LockLost


def _ref(key: bytes, row: Mapping[str, Any]) -> str:
    """A token's carry record's name: a keyed digest of its key, never the key."""
    return copier.keyed_digest(key, copier.canonical({'pk': row['pk'], 'sk': row['sk']}))


def _packed(value: Any) -> bytes:
    """A stored Binary's bytes (DynamoDB answers a Binary; a test's fake the bytes)."""
    return bytes(getattr(value, 'value', value))


def _carry_of(row: Mapping[str, Any]) -> tuple[str, str]:
    """An earlier carry record's digest now and the one it replaced; RouteStopped by ``carry_record_malformed``
    unless it holds exactly one of each."""
    now = _packed(row['digests']) if 'digests' in row else b''
    was = _packed(row['was']) if 'was' in row else b''
    if len(now) != routes.DIGEST_BYTES or len(was) != routes.DIGEST_BYTES:
        raise routes.RouteStopped(CARRY_RECORD_MALFORMED)
    return now.hex(), was.hex()


def _recorded(store: routes.Store, ws: str, renew: Callable[[], bool],
              max_pages: int) -> tuple[set[str], dict[str, str]]:
    """The route's page digests, and this check's earlier carries (each carried digest to the one it replaced), a
    page at a time, the hold renewed before each."""
    pages: set[str] = set()
    carried: dict[str, str] = {}
    cursor: routes.Cursor = None
    for _page in range(max_pages):
        _renewed(renew)
        rows, cursor = store.query_control(f'WS#{ws}', ROUTE_PREFIX, ('pk', 'sk', 'digests', 'was'), cursor)
        for row in rows:
            if str(row['sk']).startswith(CARRY_SK_PREFIX):
                now, was = _carry_of(row)
                carried[now] = was
            elif 'digests' in row:
                pages.update(routes.unpacked_digests(row))
        if cursor is None:
            return pages, carried
    raise routes.RouteStopped(routes.PAGE_CAP_REACHED)


def _named(row: Mapping[str, Any], *, earlier: bool) -> dict[str, Any]:
    """A carried revoke as the answer names it: its kind (token or grant) and its id (ids are not secrets)."""
    kind = 'grant' if row.get('kind') == KIND_OAUTH_GRANT else 'token'
    return {'kind': REVOKE, 'family': kind, 'token_id': str(row['sk']).removeprefix(routes.TOKEN_SK_PREFIX),
            **({'carried_earlier': True} if earlier else {})}


class _Check:
    """One walk's state: the record, what each row matched, and the revokes to carry."""

    def __init__(self, ws: str, key: bytes, pages: set[str], carried: dict[str, str]) -> None:
        self.ws, self.key, self.carried = ws, key, carried
        self.pending = set(pages)
        self.off = {'unrecorded': 0, 'unrouted': 0, 'gone': 0}
        self.carries: list[tuple[Mapping[str, Any], str, str]] = []
        self.named: list[dict[str, Any]] = []
        self.checked = 0

    def row(self, row: Mapping[str, Any]) -> None:
        """One token row: another workspace's skipped; default's matched, a revoke, or a difference."""
        named = row.get(WORKSPACE_ATTRIBUTE)
        if named is None:
            self.off['unrouted'] += 1
            return
        if named != self.ws:
            return
        self.checked += 1
        now = routes.serving_digest(self.key, row)
        if now in self.pending:
            self.pending.discard(now)
            return
        if now in self.carried and self.carried[now] in self.pending:   # an earlier carry, of a digest step 5 recorded
            self.pending.discard(self.carried[now])
            self.named.append(_named(row, earlier=True))
            return
        was = routes.digest_before_revoke(self.key, row)
        if was is not None and was in self.pending:
            self.pending.discard(was)
            self.carries.append((row, now, was))
            return
        self.off['unrecorded'] += 1


def _walked(store: routes.Store, check: _Check, renew: Callable[[], bool], max_pages: int) -> None:
    """Every token row, a page at a time, the hold renewed before each, each handed to ``check``; RouteStopped past
    ``max_pages``."""
    cursor: routes.Cursor = None
    for _page in range(max_pages):
        _renewed(renew)
        rows, cursor = store.query_page(routes.TOKENS_TABLE, GLOBAL_TOKEN_PK, routes.TOKEN_SK_PREFIX,
                                        routes.TOKEN_ROUTING_FIELDS, cursor)
        for row in rows:
            check.row(row)
        if cursor is None:
            return
    raise routes.RouteStopped(routes.PAGE_CAP_REACHED)


def _carried(store: routes.Store, ws: str, key: bytes, row: Mapping[str, Any], now: str, was: str) -> bool:
    """A revoke's carry record put (over an earlier run's), read back and checked."""
    record = {'pk': f'WS#{ws}', 'sk': f'{CARRY_SK_PREFIX}{_ref(key, row)}', 'route': routes.ROUTE_TOKENS,
              'digests': bytes.fromhex(now), 'was': bytes.fromhex(was)}
    store.put_record(record)
    back = store.read_control({'pk': record['pk'], 'sk': record['sk']}, ('pk', 'sk', 'digests', 'was'))
    return back is not None and 'digests' in back and 'was' in back and \
        (_packed(back['digests']), _packed(back['was'])) == (bytes.fromhex(now), bytes.fromhex(was))


def last_check_tokens(store: routes.Store, ws: str, key: bytes, renew: Callable[[], bool], *,
                      max_pages: int = routes.MAX_PAGES) -> dict[str, Any]:
    """The module docstring's check for default ``ws`` under the migration key ``key``: its answer."""
    try:
        _renewed(renew)
        closing = store.read_control({'pk': f'WS#{ws}', 'sk': END_KEY_SK}, ('pk', 'sk', 'done'))
        if closing is None or closing.get('done') is not True:
            return {'status': verify.REFUSED, 'reason': TOKENS_ROUTE_NOT_DONE}
        check = _Check(ws, key, *_recorded(store, ws, renew, max_pages))
        _walked(store, check, renew, max_pages)
        check.off['gone'] = len(check.pending)
        if any(check.off.values()):   # judged whole before any carry: a stop writes nothing
            return {'status': verify.REFUSED, 'reason': LAST_CHECK_TOKENS_DIFFER, **check.off}
        for row, now, was in check.carries:
            _renewed(renew)
            if not _carried(store, ws, key, row, now, was):
                return {'status': verify.REFUSED, 'reason': LAST_CHECK_CARRY_FAILED, 'route': routes.ROUTE_TOKENS}
            check.named.append(_named(row, earlier=False))
    except verify.LockLost:
        return {'status': verify.REFUSED, 'reason': verify.LOCK_LOST}
    except routes.RouteStopped as stopped:
        return {'status': verify.REFUSED, 'reason': stopped.reason}
    return {'status': verify.READY, 'summary': {'tokens_checked': check.checked},
            **({'carried': check.named} if check.named else {})}
