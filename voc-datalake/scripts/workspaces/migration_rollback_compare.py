"""3h-M4, the comparison M4's rollback is given (7.603.00, piece 5c-2; docs/multi-workspace.md step 6, "the rollback
still compares, and refuses on any difference", and "A removal during the hold"): migrate_rollback.py
``RollbackSteps.compare``, run under the rollback's own hold of the lock, after its checks and before step 5's routes
are undone, on the held store (migrate_cutover.py ``held_store``: the run's delta pass, its renewal the rollback's).

Rolling back makes the deployment serve its own data again and sends default back to ``migrating`` with its copy.
The question is whether that loses anything written in default since M3's record, so each part asks it of one
family of default's rows, each part's refusal naming it (``compare_step``) beside its own reason:

1. **The projects** (migration_verify.py ``verify_projects``): default's registry holds the deployment's ids, each
   claim names default. Step 5's ``deleted-projects`` route marks registry rows ``deleted_at`` but changes no id.
2. **The members** (migration_last_check.py ``last_check_members``): default's ``MEMBER#`` rows against the groups. A
   member default lost whose newest audit row records the membership ended by anyone but the migration (the freeze
   leaves a removal open in the marked workspace: ``REMOVES_ACCESS``) is kept so and named
   (``members_removed_in_default``, and how many, ``members_to_finish``): default, ``migrating`` again, keeps the
   removal, but the deployment serves again from the groups, where that account still is, so the operator finishes
   that account's delete. Anything else refuses (``last_check_members_differ``).
3. **The one-record steps** (migration_verify.py ``verify_settings``): default's plugin values, design tools and Exa key
   against the delta pass's records. Writes in the marked workspace refuse these routes.
4. **The rows** (``rollback_rows``, voc-lead's 16:10 of 12-15, two-sided): per copy step's table, default's copies are
   read (each keyed by its source's key, ``migrated_from``) and the deployment's sources walked again, each made into
   the copy its step makes (step 7's walk: migrate_copy.py ``copies_on_page``, a routed review link judged by the
   link step 5 saved), against the delta pass's records. For each source:

   * default's copy equals it: nothing, or a note (``matched_in_default``) when that copy is not the delta's one (an
     erasure's de-identification on both sides, or step 7's own carry);
   * default's copy (the delta's, or step 7's carry of an earlier unsubscribe, its record naming that copy) and the
     source differ by one-click
     unsubscribe only (migration_last_check.py ``removal_kind``): a note (``unsubscribed_in_deployment``): the
     deployment keeps its own row when it serves again, and the next cut-over copies it;
   * the source is the delta's copy and default's copy differs from it by one-click unsubscribe only, in default
     (``removal_kind`` the other way: an opt-out during the hold by a token step 5's ``participant-tokens`` route
     stamped, which writes default's copy): a note (``unsubscribed_in_default``, voc-lead's (a) of 12-15 18:06), and
     the person named for the rollback's write-back (``UNSUBSCRIBED_BACK``: the source's keys and the opt-out's two
     times, never an address; migrate_rollback.py ``write_back_for`` writes it to the deployment's row, so
     the opt-out stands on both sides whatever happens next). The answer's report keeps the count only;
   * both sides unsubscribed, differing in the unsubscribe's own fields only (an opt-out in default during the hold
     and one in the deployment after its undo, or a mail provider's one-click sent again): a note
     (``unsubscribed_both_sides``), nothing to write back; the delta's record of the row, which neither side holds
     now (and whose ``updated_at`` neither keeps), is left on the tally and offset in ``settle`` as a matched copy's
     is, so the row is never also read as gone from both sides;
   * default's project registry row differs only by a ``deleted_at`` that step 5's ``deleted-projects`` route
     recorded marking it: a note (``deleted_marked``);
   * no copy in default: ``removed_in_default`` when the delta recorded it (a removal the deployment still has),
     ``new_in_deployment`` when not (a row the deployment took alone after the delta);
   * anything else: ``changed`` (a write in default, a change the deployment alone took that is no removal, or a
     ``ttl`` past on one side only: their ``ttl`` differ).

   Both sides past their ``ttl`` is the sweep's, its record taken off once. A second copy in default naming the same
   source is ``new_in_default``. Only digests are held in memory: default's copy is read again where a rule needs it.

   A copy default holds whose source is gone refuses: ``gone_in_deployment`` when it is the delta's (an erasure or a
   hand delete that missed default), ``new_in_default`` when not; one past its ``ttl`` (and its source gone) is the
   sweep's. A recorded copy
   on neither side is a note (``gone_both_sides``: an erasure, a window or the sweep took both). The notes are the
   answer's ``erased_in_default``, by family and count; any refusal is ``rollback_rows_differ``, by table, family and
   kind, counts only. It never carries.

**The objects are not read back** (voc-lead's 15:05 of 12-15, reading 1): the verify read every byte under the same
freeze, the freeze refuses every other writer of default's objects, and an erasure's removal there is right to keep.

Read-only: nothing is written. Each part renews the hold before its paged reads (``lock_lost``). An AWS error in a part
(a ClientError or a BotoCoreError) is the comparison's ``error`` answer (its code and part), the rollback's own error,
never a refusal."""
from __future__ import annotations

import sys
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from datetime import UTC, datetime
from decimal import Decimal
from functools import partial
from pathlib import Path
from typing import Any, Final

sys.path.insert(0, str(Path(__file__).resolve().parent))   # this folder

import migrate_copy as m2  # this folder: M2's steps, their store
import migration_last_check as last_check  # this folder: step 7's members rule and walk
import migration_routes as routes  # this folder: step 5's deleted-projects mark
import migration_verify as verify  # this folder: the verify's default-side checks
from botocore.exceptions import BotoCoreError, ClientError

copier = m2.copier

#: A part of the comparison: default's id and the hold's renewal given, its answer (``status`` ready or not).
Part = Callable[[m2.Store, str, Callable[[], bool]], Mapping[str, Any]]

ROLLBACK_ROWS_DIFFER: Final = 'rollback_rows_differ'
#: A source the copy's own rules refuse, met by the rows part (step 7's ``last_check_row_refused`` in a rollback).
ROLLBACK_ROW_REFUSED: Final = 'rollback_row_refused'
#: An AWS error in a part (migrate_copy.py's M1 status): the run's own, never a refusal.
ERROR: Final = m2.m1.ERROR
#: The notes a part may answer beside ``ready``, kept in the comparison's answer.
NOTES: Final = ('members_removed_in_default', 'erased_in_default')
#: The rows' notes (the module docstring), in the order the answer lists them.
ROW_NOTES: Final = ('matched_in_default', 'gone_both_sides', 'unsubscribed_in_deployment', 'unsubscribed_in_default',
                     'unsubscribed_both_sides', 'deleted_marked')
#: The ready answer's list of the opt-outs made in default during the hold, for the rollback's write-back: each one's
#: deployment row's keys and the opt-out's ``unsubscribed_at`` and ``updated_at`` (never kept in the report).
UNSUBSCRIBED_BACK: Final = 'unsubscribed_back'

Entry = tuple[str, bytes]
SourceKey = tuple[str, tuple[str, ...]]


def _digest(digest_key: bytes, item: Mapping[str, Any]) -> bytes:
    return bytes.fromhex(copier.keyed_digest(digest_key, copier.canonical(item)))


def _key_of(table: str, family: str, source: Mapping[str, Any]) -> SourceKey:
    return family, tuple(str(source.get(name, '')) for name in copier.table_keys(table))


class _Rows:
    """One table's comparison: the delta's records, default's copies' digests by their source's key, the differences,
    the notes. Only digests are held; default's copy is read again (``read_copy``) where a rule needs its fields."""

    def __init__(self, store: m2.Store, ws: str, table: str, digest_key: bytes, at: str,
                 tally: Counter[Entry]) -> None:
        self.store, self.ws, self.table, self.digest_key, self.at, self.tally = store, ws, table, digest_key, at, tally
        self.held: dict[SourceKey, bytes] = {}
        #: Default's copies past their ``ttl``, by their source's key: the sweep's, their record taken off once.
        self.swept: set[SourceKey] = set()
        self.differences: Counter[tuple[str, str, str]] = Counter()
        self.notes: dict[str, Counter[str]] = {name: Counter() for name in ROW_NOTES}
        #: The opt-outs made in default during the hold, to write back (``UNSUBSCRIBED_BACK``).
        self.back: list[dict[str, str]] = []
        #: The digests step 5's ``deleted-projects`` route recorded (read once, when a registry row needs them).
        self._marks: frozenset[bytes] | None = None

    def take(self, entry: Entry) -> bool:
        """One recorded copy taken off the tally: False when none is left."""
        if self.tally[entry] <= 0:
            return False
        self.tally[entry] -= 1
        return True

    def read_default(self, renew: Callable[[], bool]) -> None:
        """Default's copies of the table, a Scan page at a time, the hold renewed before each: one past its ``ttl`` is
        the sweep's (left out, its record taken off, as the verify takes it off both sides); a second copy naming the
        same source is one no source makes (``new_in_default``)."""
        cursor: Mapping[str, Any] | None = None
        while True:
            _renewed(renew)
            items, cursor = self.store.scan_default(self.table, self.ws, cursor)
            for item in items:
                family = m2.gone_family(self.table, item)
                if family is None:
                    continue
                key, digest = _key_of(self.table, family, item[copier.MIGRATED_FROM]), _digest(self.digest_key, item)
                if key in self.held or key in self.swept:
                    self.differences[(self.table, family, 'new_in_default')] += 1
                elif m2.ttl_passed(item, self.at):
                    self.swept.add(key)
                    self.take((family, digest))
                else:
                    self.held[key] = digest
            if cursor is None:
                return

    def judge(self, family: str, source: Mapping[str, Any], copied: Mapping[str, Any]) -> None:
        """One deployment source, made into its copy, against default's copy of it (the module docstring). Each
        side's ``ttl`` is judged first: both past it is the sweep's; one side alone past it is a difference."""
        now = _digest(self.digest_key, copied)
        key = _key_of(self.table, family, source)
        held = self.held.pop(key, None)
        expired, swept = m2.ttl_passed(copied, self.at), key in self.swept
        if expired and held is None:   # the sweep's on both sides (default's copy swept, or past it too)
            if not swept:
                self.take((family, now))
            return
        if swept or held is None:
            # default's copy past its ttl while the source is not (their ttl differ), or no copy at all
            gone = 'removed_in_default' if self.take((family, now)) else 'new_in_deployment'
            self.differences[(self.table, family, 'changed' if swept else gone)] += 1
            return
        if held == now:
            if not self.take((family, now)):
                self.notes['matched_in_default'][family] += 1
            return
        there = self.store.read_copy(self.table, copied)
        if there is not None and \
                last_check.removal_kind(self.table, family, there, copied) == last_check.UNSUBSCRIBE and \
                (self.take((family, held)) or self.take_carried(family, source, held)):
            # default's copy the delta's, or step 7's carry of an earlier unsubscribe (its record naming default's copy
            # and the delta's, taken off): only the unsubscribe's fields differ; any other copy is a write in default
            self.notes['unsubscribed_in_deployment'][family] += 1
        elif there is not None and \
                last_check.removal_kind(self.table, family, copied, there) == last_check.UNSUBSCRIBE and \
                self.take((family, now)):
            # the source the delta's copy, default's the same but for an opt-out made there (a stamped token's)
            self.notes['unsubscribed_in_default'][family] += 1
            self.back.append({**{name: str(source.get(name, '')) for name in copier.table_keys(self.table)},
                              'unsubscribed_at': str(there['unsubscribed_at']), 'updated_at': str(there['updated_at'])})
        elif there is not None and last_check.unsubscribed_both(self.table, family, there, copied):
            self.notes['unsubscribed_both_sides'][family] += 1
        elif there is not None and self.deleted_marked(there, now) and self.take((family, now)):
            self.notes['deleted_marked'][family] += 1
        else:
            self.differences[(self.table, family, 'changed')] += 1

    def take_carried(self, family: str, source: Mapping[str, Any], held: bytes) -> bool:
        """Whether default's copy ``held`` is step 7's carry of this source (its record: migration_last_check.py
        ``carry_key``, ``to`` the copy default holds) of a copy the delta recorded (its ``from``), which is taken off;
        False for any other copy: a write in default (step 7 judges a carry record so too)."""
        key = {name: str(source.get(name, '')) for name in copier.table_keys(self.table)}
        record = self.store.checkpoint(last_check.carry_key(self.ws, self.table, self.store.delta, self.digest_key, key))
        if record is None or str(record.get('to', '')) != held.hex():
            return False
        replaced = last_check.recorded_from(record)
        return replaced is not None and self.take((family, replaced))

    def deleted_marked(self, there: Mapping[str, Any], now: bytes) -> bool:
        """Whether default's copy is the source's copy but for step 5's ``deleted_at``: the row as marked among the
        digests step 5's ``deleted-projects`` route recorded (``routes.serving_record``, of a project registry row's
        keys and mark, so no other row's can be among them)."""
        if _digest(self.digest_key, {name: value for name, value in there.items()
                                     if name != routes.DELETED_AT}) != now:
            return False
        marked = routes.serving_digest(self.digest_key, there, routes.REGISTRY_ROUTING_FIELDS)
        return bytes.fromhex(marked) in self.marks()

    def marks(self) -> frozenset[bytes]:
        """Step 5's ``deleted-projects`` record: every page its closing record counts (none: no mark is step 5's)."""
        if self._marks is None:
            head = f'{routes.SERVING_SK_PREFIX}{routes.ROUTE_DELETED_PROJECTS}#'
            closing = self.store.checkpoint({'pk': f'WS#{self.ws}', 'sk': f'{head}{routes.END_SK}'}) or {}
            pages = closing.get('pages')
            found: set[bytes] = set()
            for page in range(int(pages) if isinstance(pages, int | Decimal) and not isinstance(pages, bool) else 0):
                record = self.store.checkpoint({'pk': f'WS#{self.ws}', 'sk': f'{head}{page:06d}'})
                if record is not None and 'digests' in record:
                    found.update(bytes.fromhex(digest) for digest in routes.unpacked_digests(record))
            self._marks = frozenset(found)
        return self._marks

    def settle(self) -> None:
        """Default's copies no source matched, and the recorded copies on neither side (the module docstring)."""
        for (family, _key), held in self.held.items():
            kind = 'gone_in_deployment' if self.take((family, held)) else 'new_in_default'
            self.differences[(self.table, family, kind)] += 1
        left: Counter[str] = Counter()
        for (family, _digested), count in self.tally.items():
            left[family] += max(count, 0)
        for family, count in left.items():
            # a matched copy's old digest, and one unsubscribed on both sides: their rows are there, not gone
            kept = self.notes['matched_in_default'][family] + self.notes['unsubscribed_both_sides'][family]
            both = count - min(count, kept)
            if both:
                self.notes['gone_both_sides'][family] += both


def _renewed(renew: Callable[[], bool]) -> None:
    if not renew():
        raise verify.LockLost


def _walk_sources(rows: _Rows, families: Sequence[str], renew: Callable[[], bool], transforms: Mapping[str, Any],
                  ) -> None:
    """The deployment's sources of the table, a Scan page at a time, the hold renewed before each, each judged."""
    cursor: Mapping[str, Any] | None = None
    while True:
        _renewed(renew)
        items, cursor = rows.store.scan_page(rows.table, cursor)
        sources = last_check.sources_of_page(rows.store, rows.ws, rows.table, items)
        for family, source, copied in m2.copies_on_page(sources, rows.table, families, rows.ws, transforms, rows.at):
            rows.judge(family, source, copied)
        if cursor is None:
            return


def _table(store: m2.Store, ws: str, table: str, names: Sequence[str], families: Sequence[str], digest_key: bytes,
           renew: Callable[[], bool], transforms: Mapping[str, Any], at: str) -> dict[str, Any] | _Rows:
    """One table's comparison, or a refusal (a step's delta walk not done, a row the rules refuse)."""
    tally: Counter[Entry] = Counter()
    for step in names:
        if not verify.recorded(store, ws, table, step, tally, renew):
            return {'status': verify.REFUSED, 'reason': verify.DELTA_NOT_DONE, 'table': table, 'step': step}
    rows = _Rows(store, ws, table, digest_key, at, tally)
    rows.read_default(renew)
    try:
        _walk_sources(rows, families, renew, transforms)
    except m2.REFUSALS as refused:
        return {'status': verify.REFUSED, 'reason': ROLLBACK_ROW_REFUSED, 'table': table,
                'family': str(getattr(refused, 'family', '')), 'refused': str(getattr(refused, 'reason', ''))}
    except copier.ItemNamesWorkspace:
        return {'status': verify.REFUSED, 'reason': ROLLBACK_ROW_REFUSED, 'table': table,
                'refused': 'names_workspace'}
    rows.settle()
    return rows


def _by_family(differences: Counter[tuple[str, str, str]]) -> list[dict[str, Any]]:
    """The differences by table, family and kind: counts only."""
    return [{'table': table, 'family': family, 'kind': kind, 'count': count}
            for (table, family, kind), count in sorted(differences.items())]


def rollback_rows(store: m2.Store, ws: str, renew: Callable[[], bool], *, at: str,
                  steps: Mapping[str, tuple[str, tuple[str, ...]]] = m2.COPY_STEPS) -> dict[str, Any]:
    """The module docstring's rows part for default ``ws``, in the delta pass ``store.delta``, at the run's time ``at``:
    its answer. Nothing is written."""
    if not store.delta:
        return {'status': verify.REFUSED, 'reason': verify.DELTA_ONLY}
    digest_key = store.migration_key(ws, False)
    if not digest_key:
        return {'status': verify.REFUSED, 'reason': verify.NO_MIGRATION_KEY}
    transforms = m2.copy_transforms(store, ws)
    differences: Counter[tuple[str, str, str]] = Counter()
    notes: dict[str, Counter[str]] = {name: Counter() for name in ROW_NOTES}
    back: list[dict[str, str]] = []
    try:
        tables = verify.steps_by_table(store, steps)
        for table, names in tables.items():
            families = [family for step in names for family in steps[step][1]]
            found = _table(store, ws, table, names, families, digest_key, renew, transforms, at)
            if isinstance(found, dict):
                return found
            differences.update(found.differences)
            for name in ROW_NOTES:
                notes[name].update(found.notes[name])
            back.extend({'table': table, **entry} for entry in found.back)
    except verify.LockLost:
        return {'status': verify.REFUSED, 'reason': verify.LOCK_LOST}
    if differences:
        return {'status': verify.REFUSED, 'reason': ROLLBACK_ROWS_DIFFER, 'differences': _by_family(differences)}
    erased = {name: dict(sorted(counts.items())) for name, counts in notes.items() if counts}
    return {'status': verify.READY, 'summary': {'tables_compared': len(tables)},
            **({'erased_in_default': erased} if erased else {}), **({UNSUBSCRIBED_BACK: back} if back else {})}


#: The participants' table (one-click unsubscribe writes a person there). The read after the undo judges every
#: copy step of it (migrate_copy.py ``COPY_STEPS``: the people, their engagement settings, the asks, the projects'
#: links), since default's copies of a table are read whole (``_Rows.read_default``): a step left out would leave
#: its copies unmatched (``new_in_default``).
PARTICIPANTS_TABLE: Final = 'voc-participants'


def participants_steps(steps: Mapping[str, tuple[str, tuple[str, ...]]] = m2.COPY_STEPS
                       ) -> dict[str, tuple[str, tuple[str, ...]]]:
    """Every copy step whose table is the participants'."""
    return {name: step for name, step in steps.items() if step[0] == PARTICIPANTS_TABLE}


def participants_again(held: m2.Store, holder: str, default: str, *, at: str) -> dict[str, Any]:
    """The rows part on the participants' table alone (every copy step of it), the hold renewed as ``holder``: M4's
    read after its undo (migrate_rollback.py's step 4), whose ``unsubscribed_back`` the rollback writes back. An AWS
    error is its ``error`` answer."""
    try:
        return rollback_rows(held, default, partial(held.renew_lock, holder), at=at, steps=participants_steps())
    except (ClientError, BotoCoreError) as error:
        return {'status': ERROR, 'error_code': str(m2.m1.s0.error_code(error)), 'compare_step': 'rows'}


def _now() -> str:
    return datetime.now(UTC).isoformat()


def parts(rows: Part) -> tuple[tuple[str, Part], ...]:
    """The comparison's parts, in order (the module docstring)."""
    return (('projects', verify.verify_projects), ('members', last_check.last_check_members),
            ('settings', verify.verify_settings), ('rows', rows))


def compare(held: m2.Store, holder: str, default: str, *, rows: Part | None = None,
            now: Callable[[], str] = _now) -> dict[str, Any]:
    """The module docstring's comparison of default ``default`` on the held store, the hold renewed as ``holder`` (the
    rows judged at ``now()``, read once): ready with each part's summary and notes, or the first part's refusal or
    error, named by ``compare_step``."""
    renew = partial(held.renew_lock, holder)
    summary: dict[str, Any] = {}
    notes: dict[str, Any] = {}
    for name, part in parts(rows if rows is not None else partial(rollback_rows, at=now())):
        try:
            answer = part(held, default, renew)
        except (ClientError, BotoCoreError) as error:   # an AWS error is the run's own (exit 2), named by its part
            return {'status': ERROR, 'error_code': str(m2.m1.s0.error_code(error)), 'compare_step': name}
        if answer.get('status') != verify.READY:
            return {**answer, 'compare_step': name}
        summary[name] = answer.get('summary', {})
        notes.update({note: answer[note] for note in (*NOTES, UNSUBSCRIBED_BACK) if note in answer})
    removed = notes.get('members_removed_in_default') or ()
    return {'status': verify.READY, 'summary': summary, **notes,
            **({'members_to_finish': len(removed)} if removed else {})}
