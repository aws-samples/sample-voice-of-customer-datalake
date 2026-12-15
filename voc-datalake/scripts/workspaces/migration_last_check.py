"""3h-M3, step 7's last check of the deployment's side (7.603.00; docs/multi-workspace.md, the cut-over's step 7 and
precondition (b); voc-lead's ruling (i) of 12-14): ``migrate_opening.py``'s ``steps.last_check``, after the mark, in the
run's one hold, before ``open_writes``. Read-only but for its carries: it never writes a membership.

**The rows** (``last_check_rows``). Every copy step's table is walked again (the deployment's sources, a Scan page at
a time, the hold renewed before each), each source made into the copy its step makes of it (migrate_copy.py
``copies_on_page`` with ``copy_transforms``: the keys' rewrite and the family's own rule, as a dry run applies it, a
link's object left to the objects' read-back) and digested as the delta digested default's copy
(``keyed_digest(canonical(copy))``), then matched against the delta pass's records per family
(``migration_verify.recorded``: a step's delta walk not done refuses ``delta_not_done``). With the deployment's
writes frozen since step 3, every source matches but a late write and two writes of the cut-over's own:

* a review link step 5 routed to default (its deployment row now default's routing row: ``LINK_ROUTING_FIELDS``) is
  judged by the link step 5 saved whole (``WS#{d}`` / ``MIGRATION#docshare#{id}``), the row the delta copied;
* a carry of an earlier run of this check under the same freeze (below), found by its record.

The freeze leaves open what removes access (shared/deployment_freeze_routes.py ``REMOVES_ACCESS``), so a source may
have changed by design. Of those, the one that changes a row of a family that moves is **one-click unsubscribe**:
a participant's ``PERSON#…`` / ``META`` row set ``unsubscribed``, its ``updated_at`` set and its ``unsubscribed_at``
set only when it had none, nothing else changed (participants_store.py ``mark_unsubscribed``). Such a source, over
the copy the delta recorded (read strongly consistent), is carried: its record put first (contentless: the source
key's, the delta's copy's and the new copy's keyed digests), then re-copied through the delta's own ``replace_copy``
(only while default's copy is still the one read) with the run's time as ``migrated_at``, read back and checked;
named in the answer by kind, table and source key. A rerun under the same freeze finds the record, so the delta's
copy is still known: a copy already carried is named again (``carried_earlier``), one cut short is carried again,
and a person who unsubscribed again since (``updated_at`` alone changed) is carried again, its record rewritten. Any
other difference stops step 7 by count, never a key or a value (``last_check_differs``: changed,
new or gone per family; an edit of the same row included), judged as the walk goes and whole before any carry is
written: a stop writes nothing. Before writes open only the migration and a writer that reaches both sides (an
erasure, a retention window: they reach default's copies with the deployment's rows once the mark names default, and
DynamoDB's sweep) change default, so default's copy is judged too: a source whose copy default already holds as it
is now is a note (``matched_in_default``), a recorded copy gone from both sides is a note (``gone_both_sides``); a
recorded copy whose source is gone while default still holds it counts gone (a stop) unless its ``ttl`` has passed
(the sweep's: taken off as the verify takes it). Default's copies are read only for a table with copies left over.
A row the rules
refuse stops by name (``last_check_row_refused``); a carry that fails stops (``last_check_carry_failed``). The kept
families are no copy step's and are never walked (``AUDIT#delete``, ``MCPAUDIT#``, a platform admin's
``AUDIT#WS#{ws}`` entry row).

**The members** (``last_check_members``). The groups and default's members are read again (a Query page at a time,
the hold renewed before each). A user deleted during the freeze leaves both (the delete removes their memberships,
default's included, each audited), so they must agree but for a member default lost whose newest audit row records
the membership ended by anyone but the migration (``membership_ended``), kept so and named
(``members_removed_in_default``). While default is ``migrating`` its member routes answer 404 (shared/workspace.py
reads ``active`` only), so in practice that is a user's delete whose memberships went and whose account's delete did
not (users_handler.py ``delete_user``: ``member_removed``, ``via`` ``user_deleted``); such a row is written before its
transaction (it records the attempt), so a membership removed by hand after a refused delete reads as ended too:
access stays removed, the safe way. Anything else stops by count, judged before any answer and writing nothing
(``last_check_members_differ``): a member default holds whom no group lists (``not_listed``), one it lost with no
such record (``missing``), a role that differs (``role_differs``).

**Narrowed (the design's named gap, docs/multi-workspace.md precondition (b)):** one-click unsubscribe stays open
during the hold. From step 5 on, every token the deployment held names default (migration_routes.py
``participant-tokens``), so an opt-out writes default's copy, which this check does not judge against a source: the
source still matches the delta's record. An opt-out by a token put after the route passed it, landing after its
person's row was walked, would reach the deployment's row and not default's copy: the opening reads the participants again
right before step 7 marks itself begun (migrate_opening.py ``reread``, migration_m3_checks.py ``reread_participants``,
this module's rows check on that table alone), leaving the seconds from that re-read to the close's end (the run's
report names them).

The MCP tokens and the OAuth grants (their revokes) are judged by their serving records, apart
(``migration_last_check_tokens.py``)."""
from __future__ import annotations

import json
import sys
from collections import Counter
from collections.abc import Callable, Iterable, Mapping, Sequence
from functools import partial
from pathlib import Path
from typing import Any, Final

sys.path.insert(0, str(Path(__file__).resolve().parent))   # this folder

import migrate_copy as m2  # this folder: M2's steps, their store, their copies
import migration_routes as routes  # this folder: step 5's routing rows and saved links
import migration_verify as verify  # this folder: the delta's records' reader and the verify's answers

from shared.participants_store import STATUS_UNSUBSCRIBED  # lambda/, on the path migrate_copy.py set

copier = m2.copier

LAST_CHECK_DIFFERS: Final = 'last_check_differs'
LAST_CHECK_CARRY_FAILED: Final = 'last_check_carry_failed'
#: A row the copy's own rules refuse (never ``last_check_refused``: the opening's name for any stop of this check).
LAST_CHECK_ROW_REFUSED: Final = 'last_check_row_refused'
LAST_CHECK_MEMBERS_DIFFER: Final = 'last_check_members_differ'
UNSUBSCRIBE: Final = 'unsubscribe'
#: One-click unsubscribe's row and what it writes (shared/participants_store.py ``mark_unsubscribed``).
PARTICIPANTS: Final = ('voc-participants', 'participants')
UNSUBSCRIBE_FIELDS: Final = frozenset({'status', 'unsubscribed_at', 'updated_at'})
#: A keyed digest's hex length (HMAC-SHA256).
DIGEST_HEX: Final = 64
#: A person's partition (``PERSON#{id}``), below default's prefix in its copy's key: the one row unsubscribe writes.
PERSON_PREFIX: Final = 'PERSON#'


def _is_text(value: object) -> bool:
    return isinstance(value, str) and bool(value)


def removal_kind(table: str, family: str, there: Mapping[str, Any], copied: Mapping[str, Any]) -> str | None:
    """The kind of removal the freeze leaves open that turns default's copy ``there`` into ``copied`` (the source's
    copy now), or None: only one-click unsubscribe, exactly as ``mark_unsubscribed`` writes it to a participant's
    ``PERSON#…`` / ``META`` row (again for a person already unsubscribed: its ``updated_at`` alone then changes):
    ``status`` ``unsubscribed``, ``updated_at`` set, ``unsubscribed_at`` set only when there was none (else kept),
    nothing else changed (a field removed included: each of the three is set)."""
    if (table, family) != PARTICIPANTS or str(copied.get('sk', '')) != 'META':
        return None
    if not str(copied.get('pk', '')).split('#', 2)[-1].startswith(PERSON_PREFIX):   # WS#{d}#PERSON#{id}
        return None
    if copied.get('status') != STATUS_UNSUBSCRIBED:
        return None
    if not (_is_text(copied.get('updated_at')) and _is_text(copied.get('unsubscribed_at'))):
        return None
    if 'unsubscribed_at' in there and there.get('unsubscribed_at') != copied.get('unsubscribed_at'):
        return None
    kept = set(copier.MIGRATION_ATTRIBUTES)
    changed = {name for name in (set(there) | set(copied)) - kept if there.get(name) != copied.get(name)}
    return UNSUBSCRIBE if changed <= UNSUBSCRIBE_FIELDS else None


def unsubscribed_both(table: str, family: str, there: Mapping[str, Any], copied: Mapping[str, Any]) -> bool:
    """Whether default's copy ``there`` and the source's copy ``copied`` of a participant's ``PERSON#…`` / ``META``
    row are both unsubscribed and differ in the unsubscribe's own fields only (``UNSUBSCRIBE_FIELDS``): two opt-outs,
    one on each side (M4's rollback, migration_rollback_compare.py)."""
    if (table, family) != PARTICIPANTS or str(copied.get('sk', '')) != 'META':
        return False
    if not str(copied.get('pk', '')).split('#', 2)[-1].startswith(PERSON_PREFIX):
        return False
    if there.get('status') != STATUS_UNSUBSCRIBED or copied.get('status') != STATUS_UNSUBSCRIBED:
        return False
    # each side as ``mark_unsubscribed`` writes it: its two times set (``removal_kind``'s rule)
    if not all(_is_text(side.get(name)) for side in (there, copied) for name in ('updated_at', 'unsubscribed_at')):
        return False
    kept = set(copier.MIGRATION_ATTRIBUTES)
    changed = {name for name in (set(there) | set(copied)) - kept if there.get(name) != copied.get(name)}
    return changed <= UNSUBSCRIBE_FIELDS


def _digest(digest_key: bytes, item: Mapping[str, Any]) -> bytes:
    return bytes.fromhex(copier.keyed_digest(digest_key, copier.canonical(item)))


def _source_key(table: str, source: Mapping[str, Any]) -> dict[str, str]:
    return {name: str(source.get(name, '')) for name in copier.table_keys(table)}


def carry_key(ws: str, table: str, delta: str, digest_key: bytes, source_key: Mapping[str, str]) -> dict[str, str]:
    """A carry's record's key in default's control partition: the pass and the table, and the source key's keyed
    digest (never the key itself)."""
    keyed = copier.keyed_digest(digest_key, json.dumps(dict(source_key), sort_keys=True))
    return {'pk': f'WS#{ws}', 'sk': f'MIGRATION#{table}#last-check#{delta}#carry#{keyed}'}


def sources_of_page(store: m2.Store, ws: str, table: str, items: Iterable[Mapping[str, Any]]) -> list[Mapping[str, Any]]:
    """A page's items, each review link step 5 routed to default judged by the link it saved (the row the delta
    copied); a routing row with no saved link is left as it is (no family's: its recorded copy then counts gone)."""
    if table != routes.PROJECTS_TABLE:
        return list(items)
    found: list[Mapping[str, Any]] = []
    for item in items:
        routed = set(item) == set(routes.LINK_ROUTING_FIELDS) and item.get(routes.ROUTE_WORKSPACE_FIELD) == ws
        share = str(item.get('pk', '')).removeprefix('DOCSHARE#')
        saved = store.checkpoint({'pk': f'WS#{ws}', 'sk': f'{routes.SAVED_LINK_SK_PREFIX}{share}'}) if routed else None
        link = saved.get(routes.SAVED_LINK_ATTRIBUTE) if saved is not None else None
        found.append(link if isinstance(link, Mapping) else item)
    return found


def recorded_from(record: Mapping[str, Any]) -> bytes | None:
    """A carry record's ``from``: the delta's copy's digest, or None when it is no digest (a record edited by hand)."""
    text = record.get('from')
    if not isinstance(text, str) or len(text) != DIGEST_HEX:
        return None
    try:
        return bytes.fromhex(text)
    except ValueError:
        return None


class _Check:
    """One table's walk: the tally of the delta's records, the differences, the carries."""

    def __init__(self, store: m2.Store, ws: str, table: str, digest_key: bytes, tally: verify.Tally,
                 differences: Counter[tuple[str, str, str]]) -> None:
        self.store, self.ws, self.table, self.digest_key, self.tally = store, ws, table, digest_key, tally
        self.differences = differences
        self.carries: list[dict[str, Any]] = []
        #: Per family: sources default's copy already equals (a writer that reaches both sides), and recorded copies
        #: gone from both sides: no difference, counted as notes.
        self.matched: Counter[str] = Counter()
        self.gone_both: Counter[str] = Counter()

    def judge(self, family: str, source: Mapping[str, Any], copied: dict[str, Any]) -> None:
        """A source whose copy matches no record: carried (or found carried), a note, or a difference counted.

        With a carry's record of this pass naming default's copy (an earlier run's carry, done or cut short), the
        delta's copy is the record's ``from``: a copy done is named again, a further unsubscribe carried again. With
        none, default's copy equal to the source's copy is a note (``matched``: only a writer that reaches both sides,
        an erasure's or a retention run's, changes default before writes open), the delta's copy left over and judged
        with the rest; default's copy the delta recorded, judged with its changed source, is carried when an
        unsubscribe; anything else is a difference."""
        there = self.store.read_copy(self.table, copied)
        if there is None:
            self.differences[(self.table, family, 'new')] += 1
            return
        now, held = _digest(self.digest_key, copied), _digest(self.digest_key, there)
        key = _source_key(self.table, source)
        record = self.store.checkpoint(carry_key(self.ws, self.table, self.store.delta, self.digest_key, key))
        if record is not None and held.hex() in {str(record.get('from', '')), str(record.get('to', ''))}:
            recorded = recorded_from(record)
            if recorded is None:   # a record edited by hand: never an earlier carry
                self.differences[(self.table, family, 'changed')] += 1
                return
            if self.tally[(family, recorded)] > 0:
                # else the record names no copy the delta recorded: default's own recorded copy stays over and, still
                # held, counts gone (a stop before any carry); one default no longer holds is gone from both sides
                self.tally[(family, recorded)] -= 1
            if held == now:   # an earlier run's carry, done
                self.carries.append(self._named(family, key, earlier=True))
                return
        elif held == now:
            self.matched[family] += 1
            return
        elif self.tally[(family, held)] > 0:
            recorded = held
            self.tally[(family, held)] -= 1
        else:
            self.differences[(self.table, family, 'changed')] += 1   # default's copy is no copy the delta recorded
            return
        if removal_kind(self.table, family, there, copied) is None:
            self.differences[(self.table, family, 'changed')] += 1
            return
        self.carries.append({**self._named(family, key, earlier=False), 'copied': copied, 'there': there,
                             'from': recorded})

    def _named(self, family: str, key: Mapping[str, str], *, earlier: bool) -> dict[str, Any]:
        return {'kind': UNSUBSCRIBE, 'table': self.table, 'family': family, 'key': dict(key), 'earlier': earlier}


def _walk(check: _Check, names: Sequence[str], renew: Callable[[], bool], transforms: Mapping[str, Any],
          at: str) -> None:
    """The table's sources walked, each copy's digest taken off the tally when recorded, the rest judged at once."""
    cursor: Mapping[str, Any] | None = None
    while True:
        _renewed(renew)
        items, cursor = check.store.scan_page(check.table, cursor)
        sources = sources_of_page(check.store, check.ws, check.table, items)
        for family, source, copied in m2.copies_on_page(sources, check.table, names, check.ws, transforms, at):
            entry = (family, _digest(check.digest_key, copied))
            if check.tally[entry] > 0:
                check.tally[entry] -= 1
            else:
                check.judge(family, source, copied)
        if cursor is None:
            return


def _leftovers(check: _Check, renew: Callable[[], bool], at: str) -> None:
    """The recorded copies no source matched, judged against default's copies in the table (Scan pages, the hold
    renewed before each): one default still holds is a source gone (``gone``, a stop) unless its ``ttl`` has passed
    by ``at`` (DynamoDB's sweep: taken off, as the verify's ``held`` takes it); one default no longer holds is gone
    from both sides (a note: only the sweep, or a writer that reaches both sides, deletes default's copy before
    writes open)."""
    standing: Counter[tuple[str, bytes]] = Counter()
    cursor: Mapping[str, Any] | None = None
    while True:
        _renewed(renew)
        items, cursor = check.store.scan_default(check.table, check.ws, cursor)
        for item in items:
            family = m2.gone_family(check.table, item)
            entry = (family, _digest(check.digest_key, item)) if family is not None else None
            if entry is None or check.tally[entry] <= 0:
                continue
            if m2.ttl_passed(item, at):
                check.tally[entry] -= 1
            else:
                standing[entry] += 1
        if cursor is None:
            break
    for entry, count in check.tally.items():
        gone = min(count, standing[entry]) if count > 0 else 0
        if gone:
            check.differences[(check.table, entry[0], 'gone')] += gone
        if count > gone:
            check.gone_both[entry[0]] += count - gone
    for family, matched in check.matched.items():   # a matched source's recorded copy, default's no longer: no row gone
        check.gone_both[family] -= min(matched, check.gone_both[family])
        if check.gone_both[family] == 0:
            del check.gone_both[family]


def _checked_table(store: m2.Store, ws: str, table: str, names: Sequence[str],
                   families: Sequence[str], digest_key: bytes, renew: Callable[[], bool],
                   transforms: Mapping[str, Any], at: str,
                   differences: Counter[tuple[str, str, str]]) -> dict[str, Any] | _Check:
    """One table's check (its steps ``names``, their ``families``): its carries and notes, or a refusal (a step's delta
    walk not done, a row the rules refuse)."""
    tally: verify.Tally = Counter()
    for step in names:
        if not verify.recorded(store, ws, table, step, tally, renew):
            return {'status': verify.REFUSED, 'reason': verify.DELTA_NOT_DONE, 'table': table, 'step': step}
    check = _Check(store, ws, table, digest_key, tally, differences)
    try:
        _walk(check, families, renew, transforms, at)
    except m2.REFUSALS as refused:
        return {'status': verify.REFUSED, 'reason': LAST_CHECK_ROW_REFUSED, 'table': table,
                'family': str(getattr(refused, 'family', '')), 'refused': str(getattr(refused, 'reason', ''))}
    except copier.ItemNamesWorkspace:
        return {'status': verify.REFUSED, 'reason': LAST_CHECK_ROW_REFUSED, 'table': table,
                'refused': 'names_workspace'}
    if any(count > 0 for count in tally.values()):
        _leftovers(check, renew, at)
    return check


def _carried(store: m2.Store, ws: str, digest_key: bytes, carry: Mapping[str, Any],
             renew: Callable[[], bool]) -> bool:
    """A carry's record put first (the delta's copy as ``from``, the copy now as ``to``: over an earlier run's), then
    the copy re-copied over default's copy only while it is the one read, read back and checked."""
    _renewed(renew)
    table, copied, there = str(carry['table']), carry['copied'], carry['there']
    store.put_checkpoint({**carry_key(ws, table, store.delta, digest_key, carry['key']),
                          'from': bytes(carry['from']).hex(), 'to': _digest(digest_key, copied).hex()}, ())
    if not store.replace_copy(table, copied, there):
        return False
    back = store.read_copy(table, copied)
    return back is not None and _digest(digest_key, back) == _digest(digest_key, copied)


def last_check_rows(store: m2.Store, ws: str, renew: Callable[[], bool], *, at: str,
                    steps: Mapping[str, tuple[str, tuple[str, ...]]] = m2.COPY_STEPS) -> dict[str, Any]:
    """The module docstring's rows check for default ``ws``, in the delta pass ``store.delta``, at the run's time
    ``at``: its answer."""
    if not store.delta:
        return {'status': verify.REFUSED, 'reason': verify.DELTA_ONLY}
    digest_key = store.migration_key(ws, False)
    if not digest_key:
        return {'status': verify.REFUSED, 'reason': verify.NO_MIGRATION_KEY}
    transforms = m2.copy_transforms(store, ws)
    differences: Counter[tuple[str, str, str]] = Counter()
    carries: list[dict[str, Any]] = []
    notes: dict[str, Counter[str]] = {'matched_in_default': Counter(), 'gone_both_sides': Counter()}
    try:
        tables = verify.steps_by_table(store, steps)
        for table, names in tables.items():
            families = [family for step in names for family in steps[step][1]]
            found = _checked_table(store, ws, table, names, families, digest_key, renew, transforms, at, differences)
            if isinstance(found, dict):
                return found
            carries += found.carries
            notes['matched_in_default'].update(found.matched)
            notes['gone_both_sides'].update(found.gone_both)
        if differences:   # judged whole before any carry: a stop writes nothing
            return {'status': verify.REFUSED, 'reason': LAST_CHECK_DIFFERS, 'differences': _by_family(differences)}
        for carry in carries:
            if not carry['earlier'] and not _carried(store, ws, digest_key, carry, renew):
                return {'status': verify.REFUSED, 'reason': LAST_CHECK_CARRY_FAILED, 'table': carry['table'],
                        'family': carry['family']}
    except verify.LockLost:
        return {'status': verify.REFUSED, 'reason': verify.LOCK_LOST}
    named = [{'kind': carry['kind'], 'table': carry['table'], 'key': carry['key'], 'recopied': True,
              **({'carried_earlier': True} if carry['earlier'] else {})} for carry in carries]
    kept = {name: dict(sorted(counts.items())) for name, counts in notes.items() if counts}
    return {'status': verify.READY, 'summary': {'tables_checked': len(tables)}, **({'carried': named} if named else {}),
            **kept}


def _by_family(differences: Counter[tuple[str, str, str]]) -> list[dict[str, Any]]:
    """The differences by table and family, each with how many sources changed, are new and are gone: counts only."""
    rows: dict[tuple[str, str], dict[str, Any]] = {}
    for (table, family, how), count in sorted(differences.items()):
        rows.setdefault((table, family), {'table': table, 'family': family, 'changed': 0, 'new': 0, 'gone': 0})[how] \
            += count
    return list(rows.values())


def _renewed(renew: Callable[[], bool]) -> bool:
    """The hold renewed, or LockLost."""
    if not renew():
        raise verify.LockLost
    return True


def last_check_members(store: m2.Store, ws: str, renew: Callable[[], bool]) -> dict[str, Any]:
    """The module docstring's members check for default ``ws``: its answer. Nothing is written."""
    expected = {str(account.sub): role for account, role in store.members()}
    try:
        held = verify.members_held(store, ws, renew)
        lost = sorted(sub for sub in expected if sub not in held)
        ended = [sub for sub in lost if store.membership_ended(ws, sub, partial(_renewed, renew))]
    except verify.LockLost:
        return {'status': verify.REFUSED, 'reason': verify.LOCK_LOST}
    off = {'not_listed': sum(1 for sub in held if sub not in expected), 'missing': len(lost) - len(ended),
           'role_differs': sum(1 for sub in set(held) & set(expected) if held[sub] != expected[sub])}
    if any(off.values()):
        return {'status': verify.REFUSED, 'reason': LAST_CHECK_MEMBERS_DIFFER, **off}
    return {'status': verify.READY, 'summary': {'members_checked': len(held)},
            **({'members_removed_in_default': ended} if ended else {})}
