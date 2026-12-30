"""Ask personas to review a PR/FAQ or PRD (docs/document-review.md -> Persona review).

The work behind ``POST /projects/{id}/documents/{doc}/persona-review`` (an assist job of the
projects API, run by its 15-minute twin). At most ``MAX_REVIEW_PERSONAS`` of the project's
personas, ``PERSONA_CONCURRENCY`` at a time, ONE model call each on the ``documents`` surface
(``shared.converse``; the model comes from ``shared.model_config``). Each persona answers a
verdict and at most ``MAX_COMMENTS_PER_PERSONA`` comments, each quoting the document.

Who reviews (``reviewers``, since 7.104.00): the project's own personas; a project with none is
reviewed by the company persona library of the project's OWN scope (``shared.company_personas``:
the workspace's library for a workspace's project, the deployment's for the deployment's; never
another workspace's), at most ``MAX_REVIEW_PERSONAS`` of them, newest first, at the same cost.
The job's result says which (``persona_source``: ``project`` or ``company``); with neither, the
start is a 400 ``no_personas``.

Each reply is strict JSON, so it must fit ONE call (shared/converse.py's strict-JSON doctrine): the call asks for
``PERSONA_MAX_TOKENS`` (an answer of ``REVIEW_ANSWER_TOKENS`` plus the thinking headroom) with continuation off,
since a continued JSON reply comes back unparseable (8.00.00 live run: two of three personas lost at 2,000 tokens). A
persona whose review is not filed says why in the job's result (``reason``: ``call_failed``, ``cut_off``,
``unreadable``), and the log names the reply's shape (its length, its stop reason, whether it opens and closes an
object), never its text, which can quote the document.

The server keeps only quotes found VERBATIM (whitespace collapsed) in the document's plain text
(``shared.document_series.plain_text``) and files them as persona comment threads anchored by that
quote; the verdict becomes a persona's comment on the whole document. It never edits the
document, so it runs in every way of working with AI. A re-run on the same version files nothing
twice (same persona, version and quote).
"""
from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Final

from shared import document_comments as comments
from shared.company_personas import company_persona_items
from shared.concurrency import ordered_map
from shared.converse import converse_detailed, with_thinking_headroom
from shared.document_series import collapse, plain_text
from shared.exceptions import ValidationError
from shared.logging import logger
from shared.memory_store import parse_json_object
from shared.persona_context import persona_prompt_block
from shared.project_tables import iter_project_rows
from shared.prompt_budget import clipped_data_block, surface_prompt_budget
from shared.prompt_safety import DATA_NOTICE, data_block
from shared.ws_repo import WorkspaceScope

MAX_REVIEW_PERSONAS: Final = 6
PERSONA_CONCURRENCY: Final = 3
MAX_COMMENTS_PER_PERSONA: Final = 8
#: The room one persona's JSON answer needs: a verdict and up to 8 comments of up to 800 characters with their quotes
#: (about 10,000 characters, some 3,000 tokens), with margin.
REVIEW_ANSWER_TOKENS: Final = 4096
#: One call's ceiling: the answer plus an adaptive-thinking model's headroom (before 8.00.00: 2,000, which cut replies).
PERSONA_MAX_TOKENS: Final = with_thinking_headroom(REVIEW_ANSWER_TOKENS)
#: Why a persona's review was not filed (``reason`` on its result entry; the SPA says it in words).
REASON_CALL_FAILED: Final = 'call_failed'
REASON_CUT_OFF: Final = 'cut_off'
REASON_UNREADABLE: Final = 'unreadable'
#: Bedrock's stop reason when the answer reached the call's ceiling.
STOP_MAX_TOKENS: Final = 'max_tokens'
MIN_QUOTE_CHARS: Final = 8
MAX_QUOTE_CHARS: Final = comments.MAX_EXACT_CHARS
MAX_PERSONA_COMMENT_CHARS: Final = 800
MAX_VERDICT_CHARS: Final = 800
CONTEXT_CHARS: Final = 32
STANCES: Final = ('positive', 'mixed', 'negative')
SURFACE: Final = 'documents'
#: Who reviewed (the job result's ``persona_source``): the project's own personas, or its scope's company library.
SOURCE_PROJECT: Final = 'project'
SOURCE_COMPANY: Final = 'company'
#: The 400's code when there is nobody to ask: no persona in the project, none in its scope's company library.
NO_PERSONAS: Final = 'no_personas'

TYPE_LABELS: Final = {'prfaq': 'PR/FAQ (press release and FAQ)', 'prd': 'product requirements document (PRD)'}

_INSTRUCTIONS: Final = (
    'Review the document as yourself: your goals, frustrations and context. You review; you never '
    'rewrite the document or write replacement text. Answer with ONE JSON object only: '
    '{"stance": "positive"|"mixed"|"negative", "verdict": "your overall reaction in at most 3 sentences", '
    '"comments": [{"quote": "a short passage copied EXACTLY from the document", '
    '"comment": "what you think about that passage, as this customer"}]}. At most '
    f'{MAX_COMMENTS_PER_PERSONA} comments; quote 1 to 3 sentences each, character for character, '
    'without markdown symbols. ' + DATA_NOTICE
)


def validate_persona_ids(body: Mapping[str, Any]) -> list[str] | None:
    """``{persona_ids?: [≤6 ids]}``; None = the first personas of whoever reviews (``reviewers``)."""
    if set(body) - {'persona_ids'}:
        raise ValidationError('body must be {persona_ids?}')
    raw = body.get('persona_ids')
    if raw is None:
        return None
    if (not isinstance(raw, list) or not raw or len(raw) > MAX_REVIEW_PERSONAS
            or not all(isinstance(p, str) and 0 < len(p) <= 64 for p in raw)):
        raise ValidationError(f'persona_ids must be a list of 1 to {MAX_REVIEW_PERSONAS} persona ids')
    return list(dict.fromkeys(raw))


def project_personas(table: Any, project_id: str, *,
                     workspace: WorkspaceScope | None) -> list[dict[str, Any]]:
    """The project's personas (``workspace``'s project when given, shared/project_tables.py)."""
    rows = iter_project_rows(table, project_id, workspace=workspace, sort_prefix='PERSONA#', ConsistentRead=True)
    return [row for row in rows if isinstance(row.get('persona_id'), str)]


def pick_personas(personas: Sequence[dict[str, Any]], wanted: list[str] | None) -> list[dict[str, Any]]:
    if wanted is None:
        return list(personas[:MAX_REVIEW_PERSONAS])
    by_id = {p['persona_id']: p for p in personas}
    return [by_id[pid] for pid in wanted if pid in by_id]


@dataclass(frozen=True)
class Reviewers:
    """The personas a review asks (at most ``MAX_REVIEW_PERSONAS``) and where they come from (``SOURCE_*``)."""

    source: str
    personas: list[dict[str, Any]]
    #: How many personas the source holds (0: nobody to ask, the project and its company library both empty).
    available: int


def reviewers(table: Any, project_id: str, wanted: list[str] | None, *,
              workspace: WorkspaceScope | None) -> Reviewers:
    """Who reviews: the project's own personas when it has any (``wanted`` picks among them); else the company
    library of the project's own scope, ``workspace``'s (the deployment's when None), newest first, ``wanted``
    picking among those. Never another scope's library: the reads are ``workspace``'s partitions only."""
    own = project_personas(table, project_id, workspace=workspace)
    if own:
        return Reviewers(SOURCE_PROJECT, pick_personas(own, wanted), len(own))
    company = [row for row in company_persona_items(table, workspace=workspace)
               if isinstance(row.get('persona_id'), str)]
    return Reviewers(SOURCE_COMPANY, pick_personas(company, wanted), len(company))


def require_reviewers(chosen: Reviewers) -> None:
    """A 400 unless ``chosen`` asks someone: ``no_personas`` when neither the project nor its company library has a
    persona, a plain one when ``persona_ids`` named none of them."""
    if chosen.personas:
        return
    if chosen.available == 0:
        raise ValidationError('This project has no personas to ask yet, and the company has none either. '
                              'Add personas on the Personas tab first', code=NO_PERSONAS)
    raise ValidationError('persona_ids names none of the personas who can review this document')


def system_prompt(persona: Mapping[str, Any], document_type: str) -> str:
    label = TYPE_LABELS.get(document_type, 'document')
    return (f'You are a synthetic customer persona asked to review a {label}. Stay in character.\n\n'
            f'{data_block("reference", persona_prompt_block(dict(persona)))}\n\n{_INSTRUCTIONS}')


def locate_quote(quote: object, text: str) -> dict[str, str] | None:
    """The text-quote anchor of ``quote`` in ``text`` (both collapsed), or None when not verbatim."""
    if not isinstance(quote, str):
        return None
    exact = collapse(quote).strip('"\u201c\u201d ')
    if not MIN_QUOTE_CHARS <= len(exact) <= MAX_QUOTE_CHARS:
        return None
    start = text.find(exact)
    if start < 0:
        return None
    end = start + len(exact)
    return {'exact': exact, 'prefix': text[max(0, start - CONTEXT_CHARS):start],
            'suffix': text[end:end + CONTEXT_CHARS], 'heading': ''}


def parse_review(reply: str, text: str) -> dict[str, Any] | None:
    """``{stance, verdict, comments: [{anchor, text}], dropped}``; None for an unreadable reply."""
    answer = parse_json_object(reply)
    if not answer:
        return None
    stance = answer.get('stance') if answer.get('stance') in STANCES else 'mixed'
    verdict = answer.get('verdict')
    listed = answer.get('comments')
    raw_comments = listed if isinstance(listed, list) else []
    kept: list[dict[str, Any]] = []
    dropped = 0
    for entry in raw_comments[:MAX_COMMENTS_PER_PERSONA]:
        body = entry.get('comment') if isinstance(entry, Mapping) else None
        anchor = locate_quote(entry.get('quote'), text) if isinstance(entry, Mapping) else None
        if anchor is None or not isinstance(body, str) or not body.strip():
            dropped += 1
            continue
        kept.append({'anchor': anchor, 'text': body.strip()[:MAX_PERSONA_COMMENT_CHARS]})
    verdict_text = verdict.strip()[:MAX_VERDICT_CHARS] if isinstance(verdict, str) else ''
    return {'stance': stance, 'verdict': verdict_text, 'comments': kept, 'dropped': dropped}


@dataclass(frozen=True)
class PersonaReply:
    """One persona's model reply and why the model stopped ('max_tokens': cut off at the call's ceiling)."""

    text: str
    stop_reason: str = ''


#: A review's model call: ``(prompt, system) -> reply`` (a bare string reads as a reply with no stop reason).
Invoke = Callable[[str, str], str | PersonaReply]


def _default_invoke(prompt: str, system: str) -> PersonaReply:
    # Continuation off: a continued JSON reply does not parse (the strict-JSON doctrine, shared/converse.py).
    result = converse_detailed(prompt=prompt, system_prompt=system, max_tokens=PERSONA_MAX_TOKENS, temperature=None,
                               surface=SURFACE, step_name='document_persona_review', max_continuations=0)
    return PersonaReply(result.text, result.stop_reason)


def guarded_reply[T](call: Callable[[], T], failure: str) -> T | None:
    """One persona's model reply, or None when its call failed (logged by error type only): one persona failing never
    sinks the others (this review, and the Validate step's synthetic run, shared/validation_ai.py)."""
    try:
        return call()
    except Exception as exc:  # noqa: BLE001 - one persona failing must not sink the rest
        logger.warning(failure, extra={'error_type': type(exc).__name__})
        return None


def reply_shape(reply: PersonaReply) -> dict[str, Any]:
    """What the log may say of an unreadable reply: its length, its stop reason and whether it opens and closes a JSON
    object. Never its text: a reply quotes the document, which can hold personal data."""
    start, end = reply.text.find('{'), reply.text.rfind('}')
    return {'reply_chars': len(reply.text), 'stop_reason': reply.stop_reason or 'unknown',
            'opens_object': start >= 0, 'closes_object': start >= 0 and end > start}


def _unreadable_reason(reply: PersonaReply) -> str:
    return REASON_CUT_OFF if reply.stop_reason == STOP_MAX_TOKENS else REASON_UNREADABLE


@dataclass(frozen=True)
class Consulted:
    """One persona's parsed review, or why there is none (``reason``)."""

    review: dict[str, Any] | None
    reason: str | None = None


def _consult(persona: Mapping[str, Any], document_type: str, prompt: str, text: str,
             invoke: Invoke) -> Consulted:
    answered = guarded_reply(lambda: invoke(prompt, system_prompt(persona, document_type)), 'Persona review call failed')
    if answered is None:
        return Consulted(None, REASON_CALL_FAILED)
    reply = answered if isinstance(answered, PersonaReply) else PersonaReply(answered)
    review = parse_review(reply.text, text)
    if review is not None:
        return Consulted(review)
    reason = _unreadable_reason(reply)
    logger.warning('Persona review reply could not be read', extra={'reason': reason, **reply_shape(reply)})
    return Consulted(None, reason)


def _dedupe_key(persona_id: str, document_id: str, exact: str) -> tuple[str, str, str]:
    return persona_id, document_id, exact


def _existing_keys(threads: Sequence[Mapping[str, Any]]) -> set[tuple[str, str, str]]:
    keys: set[tuple[str, str, str]] = set()
    for thread in threads:
        author = thread.get('author')
        if not isinstance(author, Mapping) or author.get('kind') != comments.AUTHOR_PERSONA:
            continue
        anchor = thread.get('anchor')
        exact = anchor.get('exact', '') if isinstance(anchor, Mapping) else ''
        keys.add(_dedupe_key(str(author.get('persona_id')), str(thread.get('document_id')), str(exact)))
    return keys


def _file(table: Any, *, project_id: str, series_id: str, document: Mapping[str, Any], persona: Mapping[str, Any],
          review: Mapping[str, Any], seen: set[tuple[str, str, str]], workspace: WorkspaceScope | None,
          listed: list[bool]) -> int:
    author = comments.persona_author(str(persona['persona_id']), str(persona.get('name') or ''))
    document_id = str(document.get('document_id'))
    filed = 0
    entries: list[tuple[dict[str, str] | None, str, dict[str, Any]]] = [
        (entry['anchor'], entry['text'], {}) for entry in review['comments']
    ]
    if review['verdict']:
        entries.insert(0, (None, review['verdict'], {'verdict': review['stance']}))
    for anchor, text, extra in entries:
        key = _dedupe_key(author['persona_id'], document_id, anchor['exact'] if anchor else '')
        if key in seen:
            continue
        seen.add(key)
        # The series is listed by the review's first thread (``listed``, shared across the run's personas): a review
        # that files many threads of one series reads, and at most writes, its registry row once (7.48.00).
        comments.put_thread(table, comments.thread_item(
            project_id=project_id, series_id=series_id, document=document, author=author,
            text=text, anchor=anchor, extra=extra, workspace=workspace), workspace=workspace,
            series_listed=listed[0])
        listed[0] = True
        filed += 1
    return filed


def run_review(table: Any, *, project_id: str, series_id: str, document: Mapping[str, Any], document_type: str,
               personas: Sequence[Mapping[str, Any]], invoke: Invoke = _default_invoke,
               workspace: WorkspaceScope | None, source: str = SOURCE_PROJECT) -> dict[str, Any]:
    """Consult ``personas`` on ``document`` and file their comments; the job's ``result``, which names where the
    personas came from (``source``, ``reviewers``). The threads are read and filed in ``workspace``'s series
    partition when given (shared/document_comments.py, since 7.37.00), the deployment's otherwise (the persona
    review's assist runs in its job's workspace since 3h-S8 part 3)."""
    whole = plain_text(document.get('content'))
    if not whole:
        raise ValidationError('The document is empty; write something to review first')
    # (8.00.00) The document under review comes whole within the model's budget (it was cut at 60,000 characters);
    # one larger than the budget is cut, the note after its DATA block. Quotes are anchored in what was shown.
    prompt, text = clipped_data_block('document', 'document', whole,
                                      surface_prompt_budget(SURFACE, output_tokens=PERSONA_MAX_TOKENS))
    # each persona in a copy of this thread's context: its call reads the job's workspace picks and is counted to it
    reviews = ordered_map(lambda p: _consult(p, document_type, prompt, text, invoke), personas, PERSONA_CONCURRENCY)
    seen = _existing_keys(comments.list_threads(table, project_id, series_id, workspace=workspace))
    results = []
    listed = [False]
    for persona, consulted in zip(personas, reviews, strict=True):
        name = str(persona.get('name') or 'Persona')[:comments.MAX_NAME_CHARS]
        review = consulted.review
        if review is None:
            results.append({'persona_id': persona['persona_id'], 'name': name, 'ok': False, 'filed': 0, 'dropped': 0,
                            'reason': consulted.reason})
            continue
        filed = _file(table, project_id=project_id, series_id=series_id, document=document, persona=persona,
                      review=review, seen=seen, workspace=workspace, listed=listed)
        results.append({'persona_id': persona['persona_id'], 'name': name, 'ok': True, 'stance': review['stance'],
                        'filed': filed, 'dropped': review['dropped']})
    return {'document_id': document.get('document_id'), 'version': document.get('version'),
            'personas': results, 'filed': sum(r['filed'] for r in results), 'persona_source': source}
