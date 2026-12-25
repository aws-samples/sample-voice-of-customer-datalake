"""voc-retention: an erasure reaches the morning brief's copies of review text (8.00.00, W4a; TENETS.md D5 and D8;
docs/briefing.md "Erasure").

A brief card may quote reviews: a trending topic's ``facts.quotes`` (``[{feedback_id, text}]``, PII-redacted at build)
and its ``feedback_ids``; an idea or an urgent alert lists ``feedback_ids`` only. The model that wrote the brief's
words saw those quotes, so its ``title``, ``body``, the row's ``headline`` and ``summary`` and an action's ``prompt`` may
repeat them. Brief rows carry no ``ttl``, so an erased review's text would stay there. In every scope a lineage pass
walks (lineage.py ``_projects_step``, first, before the voice scratch and the projects), this module:

- finds the scope's brief rows by Query, never a Scan: the deployment's through its registry, ``BRIEFINDEX`` /
  ``{partition}`` (shared/briefing_store.py ``register_partition``, put by the worker before each write of cards), the
  org layers' partitions first (a reader's brief copies its group's org cards, so a build meanwhile copies a redacted
  one), then the readers'; a workspace's in its one ``WS#{ws}#BRIEF`` partition (its org rows sort before its readers');
  rows without ``cards`` (preferences, subscribers) are filtered out;
- looks every id a page's cards cite up in the scope's tombstones (lineage.py ``erased_ids``: the deployment's ``{id}``,
  a workspace's ``{ws}#{id}``);
- in a row that cites one (``redact``): the erased quotes leave ``facts.quotes`` and the erased ids leave
  ``feedback_ids``, the card is marked ``erased_evidence`` ``{count, job_id, mode, at}`` (lineage.py ``erased_mark``);
  a card that quoted an erased review gets its code title back (a trending topic's, else ``ERASED_TITLE``) and an empty
  body; any other field holding ``MIN_WORDS`` consecutive words of an erased quote is cleared the same way (an action
  whose prompt holds them is dropped). A paraphrase or a translation of a quote cannot be recognised: the quoting card's
  own words always go, the rest only when they repeat the quote's words;
- writes the row once, conditional on its ``cards`` as read (a build meanwhile: read again, at most ``MAX_ATTEMPTS``
  times, then ``BriefKeptChanging`` fails the job, named), and counts it (``BRIEFS_COUNTER``). A brief row is never
  deleted.

A workspace's pass reads and writes its own partition only, through the workspace layer (shared/ws_repo.py), which
refuses any other key. The deployment's rows written before 8.00.00 have no registry row: the migration's briefs step
lists them (scripts/workspaces/migration_briefs.py), and docs/briefing.md says how an operator reaches them.
"""
from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Final

from botocore.exceptions import ClientError

from shared import briefing_store as store
from shared.aws import is_conditional_check_failure
from shared.ingest_tables import table_view
from shared.logging import logger
from shared.project_walk import checked_key, query_page
# The rows a brief erasure changed (on the job and audit rows once above 0: runs.py ``optional_counts``).
from shared.retention import BRIEFS_COUNTER
from shared.ws_repo import WorkspaceScope

#: The registry rows one step lists, and the brief rows one step reads (each up to a day's cards).
INDEX_PAGE: Final = 100
PAGE_SIZE: Final = 25
#: Reads of one row before a build that keeps rewriting it fails the job.
MAX_ATTEMPTS: Final = 3
#: The words of an erased quote that, in a row of the model's words, count as a copy of it (a shorter quote: every
#: word); a quote of fewer than ``MIN_QUOTE_WORDS`` words is too common to look for beyond its own card.
MIN_WORDS: Final = 6
MIN_QUOTE_WORDS: Final = 3
#: The title of a card whose words were taken back and that has no code title to put back.
ERASED_TITLE: Final = 'Removed: it quoted an erased review'
#: briefing/providers.py ``KIND_TRENDING`` (LOCKSTEP, test_brief_erasure.py ``test_the_trending_kind``; not imported:
#: the worker's bundle carries no briefing/ tree).
TRENDING_KIND: Final = 'trending_topic'
MARK_FIELD: Final = 'erased_evidence'
#: The cursor's keys, inside a lineage pass's own: the partitions of the registry page still to read, where the first
#: one's next page starts, which registry prefix (0: org layers, 1: readers), where its listing resumes, whether it is
#: listed, and whether the scope is done.
PARTS: Final = 'brief_parts'
START: Final = 'brief_start'
PHASE: Final = 'brief_phase'
INDEX: Final = 'brief_index'
LISTED: Final = 'brief_listed'
DONE: Final = 'brief_done'
CURSOR_KEYS: Final = (PARTS, START, PHASE, INDEX, LISTED, DONE)
_PREFIXES: Final = (store.ORG_PK_PREFIX, store.BRIEF_PK_PREFIX)
_NAMES: Final = {'#bpk': 'pk', '#bsk': 'sk', '#bc': 'cards', '#bh': 'headline', '#bs': 'summary'}
_PROJECTION: Final = '#bpk, #bsk, #bc, #bh, #bs'
_WORD: Final = re.compile(r'\w+')

Erased = Callable[[Iterable[str]], set[str]]
Mark = Callable[[object, int], dict[str, Any]]


class BriefKeptChanging(RuntimeError):
    """A brief row changed every time the erasure read it: the job stops, named, before leaving a quote behind."""

    what_to_do = ('a morning brief kept being rebuilt while the erasure redacted it: an administrator runs the '
                  'erasure again (its marks are idempotent)')


# ── What changes in one row ────────────────────────────────────────────────────────────────────────────────────

def _words(text: object) -> str:
    return ' '.join(_WORD.findall(text.lower())) if isinstance(text, str) else ''


def holds_quote(text: object, quotes: Sequence[str]) -> bool:
    """Whether ``text`` repeats ``MIN_WORDS`` consecutive words of any of ``quotes`` (all of a shorter one's)."""
    padded = f' {_words(text)} '
    for quote in quotes:
        words = _words(quote).split()
        size = min(MIN_WORDS, len(words))
        if len(words) < MIN_QUOTE_WORDS:
            continue
        if any(f" {' '.join(words[n:n + size])} " in padded for n in range(len(words) - size + 1)):
            return True
    return False


def _cited(card: Mapping[str, Any]) -> list[str]:
    """Every id the card cites: its ``feedback_ids`` and its quotes'."""
    ids = [one for one in card.get('feedback_ids') or [] if isinstance(one, str)]
    return ids + [str(q['feedback_id']) for q in _quotes(card) if isinstance(q.get('feedback_id'), str)]


def _quotes(card: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    facts = card.get('facts')
    quotes = facts.get('quotes') if isinstance(facts, Mapping) else None
    return [q for q in quotes if isinstance(q, Mapping)] if isinstance(quotes, list) else []


def cited_ids(rows: Iterable[Mapping[str, Any]]) -> list[str]:
    """Every id the rows' cards cite, once each."""
    return list(dict.fromkeys(one for row in rows for card in _cards(row) for one in _cited(card)))


def _cards(row: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    cards = row.get('cards')
    return [card for card in cards if isinstance(card, Mapping)] if isinstance(cards, list) else []


def code_title(card: Mapping[str, Any]) -> str:
    """The card's code-written title, when it can be told from its facts (a trending topic's), else ``ERASED_TITLE``."""
    facts = card.get('facts')
    if card.get('kind') == TRENDING_KIND and isinstance(facts, Mapping) and isinstance(facts.get('category_label'), str):
        return store.trending_title(facts['category_label'], facts.get('current'))
    return ERASED_TITLE


def _erased_texts(row: Mapping[str, Any], erased: set[str]) -> list[str]:
    return [str(q['text']) for card in _cards(row) for q in _quotes(card)
            if q.get('feedback_id') in erased and isinstance(q.get('text'), str)]


def _without_erased(card: Mapping[str, Any], erased: set[str], hits: set[str], mark: Mark) -> dict[str, Any]:
    """The card without the erased ids and quotes, marked."""
    new = dict(card)
    new['feedback_ids'] = [one for one in card.get('feedback_ids') or [] if one not in erased]
    facts = card.get('facts')
    if isinstance(facts, Mapping) and isinstance(facts.get('quotes'), list):
        new['facts'] = {**facts, 'quotes': [q for q in facts['quotes']
                                            if not (isinstance(q, Mapping) and q.get('feedback_id') in erased)]}
    new[MARK_FIELD] = mark(card.get(MARK_FIELD), len(hits))
    return new


def _redact_card(card: Mapping[str, Any], erased: set[str], texts: Sequence[str], mark: Mark) -> dict[str, Any]:
    hits = erased.intersection(_cited(card))
    quoted = any(q.get('feedback_id') in erased for q in _quotes(card))
    new = _without_erased(card, erased, hits, mark) if hits else dict(card)
    if quoted or holds_quote(card.get('title'), texts) or holds_quote(card.get('body'), texts):
        new['title'], new['body'] = code_title(card), ''
    actions = card.get('actions')
    if isinstance(actions, list):
        new['actions'] = [a for a in actions if not (isinstance(a, Mapping) and holds_quote(a.get('prompt'), texts))]
    return new


@dataclass(frozen=True)
class Redaction:
    """A row's new fields (only those that change)."""

    fields: dict[str, Any]


def redact(row: Mapping[str, Any], erased: set[str], mark: Mark) -> Redaction | None:
    """The row's changed ``cards`` (and ``headline`` / ``summary``) once no erased review is cited or quoted in it, or
    None when it cites none (the module docstring)."""
    if not erased.intersection(cited_ids([row])):
        return None
    texts = _erased_texts(row, erased)
    raw = row['cards']
    cards = [_redact_card(card, erased, texts, mark) if isinstance(card, Mapping) else card for card in raw]
    fields: dict[str, Any] = {'cards': cards}
    for name in ('headline', 'summary'):
        if holds_quote(row.get(name), texts):
            fields[name] = ''
    return Redaction(fields)


# ── Writing it ─────────────────────────────────────────────────────────────────────────────────────────────────

def _update(view: Any, row: Mapping[str, Any], change: Redaction) -> bool:
    """One conditional write of ``change``; False when the row's cards changed since they were read."""
    names = {f'#w{n}': name for n, name in enumerate(change.fields)}
    values = {f':w{n}': value for n, value in enumerate(change.fields.values())}
    sets = ', '.join(f'#w{n} = :w{n}' for n in range(len(names)))
    try:
        view.update_item({'pk': row['pk'], 'sk': row['sk']}, UpdateExpression=f'SET {sets}',
                         ConditionExpression='#bc = :old',
                         ExpressionAttributeNames={**names, '#bc': 'cards'},
                         ExpressionAttributeValues={**values, ':old': row['cards']})
    except ClientError as error:
        if is_conditional_check_failure(error):
            return False
        raise
    return True


def _reread(view: Any, row: Mapping[str, Any]) -> dict[str, Any] | None:
    item = view.get_item({'pk': row['pk'], 'sk': row['sk']}, ProjectionExpression=_PROJECTION,
                         ExpressionAttributeNames=dict(_NAMES), ConsistentRead=True).get('Item')
    return dict(item) if isinstance(item, Mapping) and isinstance(item.get('cards'), list) else None


def redact_row(view: Any, run: dict[str, Any], row: Mapping[str, Any], hits: set[str], erased: Erased,
               mark: Mark) -> None:
    """Redact one row (``redact``) of the erased ids ``hits`` (its page's lookup), read again, and its ids looked up
    again, when a build changed it meanwhile; counted once written."""
    current: Mapping[str, Any] | None = row
    for _attempt in range(MAX_ATTEMPTS):
        if current is None:
            return
        change = redact(current, hits, mark)
        if change is None:
            return
        if _update(view, current, change):
            run[BRIEFS_COUNTER] = int(run.get(BRIEFS_COUNTER) or 0) + 1
            return
        logger.info('A brief changed while an erasure redacted it; reading it again')
        current = _reread(view, current)
        hits = erased(cited_ids([current])) if current is not None else set()
    raise BriefKeptChanging(f'a brief row changed {MAX_ATTEMPTS} times while it was being redacted')


# ── The walk ───────────────────────────────────────────────────────────────────────────────────────────────────

def _checked_parts(carried: object, scope: WorkspaceScope | None) -> list[str]:
    """The carried partitions, each a brief partition of the scope; ValueError otherwise."""
    if carried is None:
        return []
    if not isinstance(carried, list) or not all(isinstance(one, str) for one in carried):
        raise ValueError('carried brief partitions are not a list of keys')
    allowed = (lambda one: one == store.brief_partition(scope)) if scope is not None \
        else (lambda one: one.startswith(_PREFIXES))
    if not all(allowed(one) for one in carried):
        raise ValueError('a carried brief partition is not one of the scope')
    return list(carried)


def _phase(at: Mapping[str, Any]) -> int:
    phase = at.get(PHASE, 0)
    if isinstance(phase, bool) or phase not in (0, 1):
        raise ValueError('a carried brief phase is not one')
    return int(phase)


def _done(at: Mapping[str, Any]) -> dict[str, Any]:
    return {**{name: value for name, value in at.items() if name not in CURSOR_KEYS}, DONE: True}


def _index_step(aggregates_table: Any, at: Mapping[str, Any], phase: int) -> dict[str, Any]:
    """One page of the registry's rows of the phase's prefix: the partitions to read next."""
    prefix = _PREFIXES[phase]
    rows, following = query_page(
        table_view(None, aggregates_table), store.INDEX_PK, checked_key(at.get(INDEX)), Limit=INDEX_PAGE,
        sort_condition='begins_with(#bsk, :bprefix)', ProjectionExpression='#bsk',
        ExpressionAttributeNames={'#bsk': 'sk'}, ExpressionAttributeValues={':bprefix': prefix})
    parts = [str(row['sk']) for row in rows if isinstance(row.get('sk'), str) and row['sk'].startswith(prefix)]
    return {**at, PARTS: parts, START: None, INDEX: following, LISTED: following is None}


def _partition_step(aggregates_table: Any, run: dict[str, Any], scope: WorkspaceScope | None, at: Mapping[str, Any],
                    parts: list[str], erased: Erased, mark: Mark) -> dict[str, Any]:
    """One page of the first partition's brief rows (those holding cards), each redacted when it cites an erased id."""
    view = table_view(scope, aggregates_table)
    rows, following = query_page(view, parts[0], checked_key(at.get(START)), Limit=PAGE_SIZE,
                                 FilterExpression='attribute_exists(#bc)', ProjectionExpression=_PROJECTION,
                                 ExpressionAttributeNames=dict(_NAMES))
    hits = erased(cited_ids(rows))
    for row in rows:
        mine = hits.intersection(cited_ids([row]))
        if mine:
            redact_row(view, run, row, mine, erased, mark)
    return {**at, START: following} if following else {**at, PARTS: parts[1:], START: None}


def step(aggregates_table: Any, run: dict[str, Any], scope: WorkspaceScope | None, at: Mapping[str, Any],
         erased: Erased, mark: Mark) -> dict[str, Any]:
    """One step of the scope's briefs from ``at`` (a lineage pass's cursor): a page of brief rows and their redactions,
    or the deployment's registry read until it names partitions (at most one page of each prefix); the cursor after
    it, ``DONE`` once the scope's briefs are (the deployment's with an empty registry in this one step)."""
    here = dict(at)
    for _move in range(len(_PREFIXES) * 2 + 1):
        parts = _checked_parts(here.get(PARTS), scope)
        if parts:
            return _partition_step(aggregates_table, run, scope, here, parts, erased, mark)
        if scope is not None:
            if here.get(LISTED):
                return _done(here)
            here = {**here, PARTS: [store.brief_partition(scope)], LISTED: True}
            continue
        phase = _phase(here)
        if not here.get(LISTED):
            here = _index_step(aggregates_table, here, phase)
            if here[PARTS] or not here[LISTED]:
                return here
        elif phase == 0:
            here = {**here, PHASE: 1, INDEX: None, LISTED: False}
        else:
            return _done(here)
    raise RuntimeError('the briefs step did not settle')
