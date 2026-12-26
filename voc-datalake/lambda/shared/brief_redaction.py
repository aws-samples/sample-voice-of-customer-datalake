"""Taking an erased review out of a morning-brief row (8.00.00, W7b; docs/briefing.md "Erasure"; TENETS.md D5).

The words of a brief come from the model, which saw the reviews' quotes (briefing/writer.py), so any of them may
repeat, reword or translate one. When a row cites an erased review (``redact``):

- the erased quotes leave ``facts.quotes`` and the erased ids leave ``feedback_ids``; each card that cited one is
  marked ``erased_evidence`` ``{count, job_id, mode, at}``;
- ALL of the row's model-written text goes, whatever card cited the review: every card's title goes back to the
  code's (``code_title``; a card stored before 8.00.00 has none: a trending topic's is rebuilt from its facts, any other
  shows ``NEUTRAL_TITLE``) and its body is emptied; a card whose every word was the model's (an idea, a personal note
  and its prompt: shared/brief_cards.py ``MODEL_ONLY_KINDS``) is dropped; the ``headline`` and ``summary`` are emptied;
- the row itself is marked ``erased_evidence``, so the next build writes it again from what is left (the org layer is
  not reused, a Refresh is not "up to date": briefing/build.py, shared/briefing_store.py ``is_up_to_date``).

The reader's card states stay; the row is never deleted. The write is conditional on the ``cards`` as read: a build
that rewrote the row meanwhile is read again, ``MAX_ATTEMPTS`` times, then ``BriefKeptChanging``.

``settle`` is what every writer of index rows runs right after its write (shared/briefing_citations.py): an erasure
that marked one of the row's reviews while the row was being built is applied to it by its writer.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from datetime import datetime
from typing import Any, Final

from botocore.exceptions import ClientError

from shared import briefing_citations as citations
from shared import briefing_store as store
from shared.aws import is_conditional_check_failure
from shared.brief_cards import CODE_TITLE_FIELD, MODEL_ONLY_KINDS, TRENDING_KIND
from shared.ingest_tables import table_view
from shared.timestamps import now_iso
from shared.ws_repo import WorkspaceScope

MARK_FIELD: Final = store.ERASED_FIELD
#: The title of a card whose code title cannot be told (a card stored before 8.00.00 that is not a trending topic).
NEUTRAL_TITLE: Final = 'Brief text removed after an erasure'
#: Reads of one row before a build that keeps rewriting it fails the caller.
MAX_ATTEMPTS: Final = 3
_NAMES: Final = {'#bpk': 'pk', '#bsk': 'sk', '#bc': 'cards', '#bh': 'headline', '#bs': 'summary',
                 '#bg': citations.GENERATED_AT, '#bm': MARK_FIELD}
_PROJECTION: Final = '#bpk, #bsk, #bc, #bh, #bs, #bg, #bm'

Mark = Callable[[object, int], dict[str, Any]]


class BriefKeptChanging(RuntimeError):
    """A brief row changed every time it was read for its redaction: the caller stops, named, before leaving a quote
    behind."""

    what_to_do = ('a morning brief kept being rebuilt while the erasure redacted it: an administrator runs the '
                  'erasure again (its marks are idempotent)')


def code_title(card: Mapping[str, Any]) -> str:
    """The card's code-written title: the one it stored, else (a card from before 8.00.00) a trending topic's from its
    facts, else ``NEUTRAL_TITLE``."""
    stored = card.get(CODE_TITLE_FIELD)
    if isinstance(stored, str) and stored:
        return stored
    facts = card.get('facts')
    if card.get('kind') == TRENDING_KIND and isinstance(facts, Mapping) and isinstance(facts.get('category_label'), str):
        return store.trending_title(facts['category_label'], facts.get('current'))
    return NEUTRAL_TITLE


def _without_erased(card: Mapping[str, Any], erased: set[str], hits: int, mark: Mark) -> dict[str, Any]:
    """The card without the erased ids and quotes, marked."""
    new = dict(card)
    new['feedback_ids'] = [one for one in card.get('feedback_ids') or [] if one not in erased]
    facts = card.get('facts')
    if isinstance(facts, Mapping) and isinstance(facts.get('quotes'), list):
        new['facts'] = {**facts, 'quotes': [q for q in facts['quotes']
                                            if not (isinstance(q, Mapping) and q.get('feedback_id') in erased)]}
    new[MARK_FIELD] = mark(card.get(MARK_FIELD), hits)
    return new


def _code_card(card: Mapping[str, Any], erased: set[str], mark: Mark) -> dict[str, Any]:
    hits = len(erased.intersection(citations.card_cited(card)))
    new = _without_erased(card, erased, hits, mark) if hits else dict(card)
    new['title'], new['body'] = code_title(card), ''
    return new


def redact(row: Mapping[str, Any], erased: set[str], mark: Mark) -> dict[str, Any] | None:
    """The row's changed fields once no erased review is cited in it and none of the model's words are left (the
    module docstring), or None when it cites none of ``erased``."""
    hits = erased.intersection(citations.cited_ids(citations.row_cards(row)))
    if not hits:
        return None
    cards: list[Any] = []
    for card in row['cards']:
        if not isinstance(card, Mapping):
            cards.append(card)  # not a card: left as it is
        elif card.get('kind') not in MODEL_ONLY_KINDS:  # a model-only card has no words of the code's to keep
            cards.append(_code_card(card, erased, mark))
    return {'cards': cards, 'headline': '', 'summary': '', MARK_FIELD: mark(row.get(MARK_FIELD), len(hits))}


def _update(view: Any, row: Mapping[str, Any], fields: Mapping[str, Any]) -> bool:
    """One conditional write of ``fields``; False when the row's cards changed since they were read."""
    names = {f'#w{n}': name for n, name in enumerate(fields)}
    values = {f':w{n}': value for n, value in enumerate(fields.values())}
    sets = ', '.join(f'#w{n} = :w{n}' for n in range(len(names)))
    try:
        view.update_item({'pk': row['pk'], 'sk': row['sk']}, UpdateExpression=f'SET {sets}',
                         ConditionExpression='#bc = :old', ExpressionAttributeNames={**names, '#bc': 'cards'},
                         ExpressionAttributeValues={**values, ':old': row['cards']})
    except ClientError as error:
        if is_conditional_check_failure(error):
            return False
        raise
    return True


def read_row(table: Any, key: Mapping[str, Any], *, workspace: WorkspaceScope | None) -> dict[str, Any] | None:
    """The brief row at ``key`` (strongly consistent, the fields a redaction reads), None when it holds no cards."""
    item = table_view(workspace, table).get_item({'pk': key['pk'], 'sk': key['sk']}, ProjectionExpression=_PROJECTION,
                                                 ExpressionAttributeNames=dict(_NAMES), ConsistentRead=True).get('Item')
    return dict(item) if isinstance(item, Mapping) and isinstance(item.get('cards'), list) else None


def redact_row(table: Any, key: Mapping[str, Any], erased: set[str], mark: Mark, *,
               workspace: WorkspaceScope | None) -> bool:
    """Redact the row at ``key`` of ``erased`` (read strongly consistent, again when a build changed it meanwhile);
    True when it was written, False when it cites none of them (or holds no cards)."""
    view = table_view(workspace, table)
    for _attempt in range(MAX_ATTEMPTS):
        row = read_row(table, key, workspace=workspace)
        fields = redact(row, erased, mark) if row is not None else None
        if row is None or fields is None:
            return False
        if _update(view, row, fields):
            return True
    raise BriefKeptChanging(f'a brief row changed {MAX_ATTEMPTS} times while it was being redacted')


def sentinel_mark(sentinel: Mapping[str, Any]) -> Mark:
    """The ``erased_evidence`` an erasure's mark (shared/briefing_citations.py ``put_erased``) gives: its job and
    mode, the count adding up."""
    def mark(previous: object, removed: int) -> dict[str, Any]:
        before = previous.get('count') if isinstance(previous, Mapping) else 0
        named = {name: sentinel[name] for name in citations.MARK_FIELDS if isinstance(sentinel.get(name), str)}
        return {'count': int(before or 0) + removed, **named, 'at': now_iso()}
    return mark


def settle(table: Any, key: Mapping[str, Any], ids: Sequence[str], now: datetime, *,
           workspace: WorkspaceScope | None) -> int:
    """After a write of the row at ``key`` citing ``ids`` (and their index rows): of ``ids``, those an erasure marked
    meanwhile are taken out of the row and their index rows deleted. The ids it took out (0: none was marked)."""
    marked = citations.erased_marks(table, ids, now, workspace=workspace)
    for feedback_id, sentinel in marked.items():
        redact_row(table, key, {feedback_id}, sentinel_mark(sentinel), workspace=workspace)
    citations.drop_all(table, (citations.citation_key(one, key, workspace) for one in marked), workspace=workspace)
    return len(marked)
