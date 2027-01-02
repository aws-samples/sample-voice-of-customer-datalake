"""The methodology check (TENETS.md tenet 2): which upstream steps a generation skips.

The platform teaches one path: customer evidence → personas → PR/FAQ → PRD →
prototype → review, the last step labelled **Validate** (7.68.00,
shared/project_validation.py). Nothing refuses a step done out of order (the steps
are the same in every way of working, and a document without its upstream still
has value), but
no client may skip a step SILENTLY. This module is the one place that says, for a
project and a requested step, which upstream steps and evidence are missing or not
used. Every route that starts a step returns its answer as ``methodology``, the
generator stores the final one on the produced document, and ``GET /projects/{id}``
carries the per-step overview the SPA's Overview cards render
(docs/project-workspace.md → Methodology).

Shape of one assessment (every key always present, lists may be empty)::

    {'step': 'prd',
     'skipped': [{'step': 'prfaq', 'reason': 'missing' | 'not_selected'}],
     'warnings': [{'code': ..., 'message': ..., **details}],
     'evidence': <int> | None}

``evidence`` is the number of customer-feedback items that reached the prompt
(None before the job ran; 0 for a hand-written document). ``warnings`` messages are
English for headless clients; the SPA renders them by ``code``.
"""
from __future__ import annotations

from collections.abc import Collection, Iterable, Mapping
from decimal import Decimal
from typing import Any, Final

#: The methodology steps that produce an artifact, in order. ``validation`` is tenet 2's "review" (7.68.00).
STEPS: Final = ('personas', 'research', 'prfaq', 'prd', 'prototype', 'validation')

#: The Validate step's document types (7.68.00; written by shared/validation_documents.py): its plan, its report (the
#: one a decision should rest on, ``overview``'s ``skipped``) and a synthetic run. Their one home.
VALIDATION_PLAN_TYPE: Final = 'validation_plan'
VALIDATION_REPORT_TYPE: Final = 'validation_report'
VALIDATION_RUN_TYPE: Final = 'validation_run'
#: The ones that count as the step's output (a ``DOC#`` row each, told apart by ``document_type``). A synthetic run
#: never does: personas are no testers.
VALIDATION_DOCUMENT_TYPES: Final = (VALIDATION_PLAN_TYPE, VALIDATION_REPORT_TYPE)

#: The upstream steps each step should read, in methodology order. ``feedback`` is
#: the customer evidence itself; research is an optional extra (no step requires it).
UPSTREAM: Final[Mapping[str, tuple[str, ...]]] = {
    'personas': (),
    'research': ('personas',),
    'prfaq': ('feedback', 'personas'),
    'prd': ('feedback', 'personas', 'prfaq'),
    'prototype': ('prd', 'prfaq'),
    # The prototype to test, and the PRD whose Success Metrics are the criteria.
    'validation': ('prototype', 'prd'),
}

#: The project-partition sort-key prefix of each artifact-producing upstream step.
_STEP_PREFIX: Final[Mapping[str, str]] = {
    'personas': 'PERSONA#',
    'research': 'RESEARCH#',
    'prfaq': 'PRFAQ#',
    'prd': 'PRD#',
    'prototype': 'PROTOTYPE#',
}

#: Every artifact prefix the steps read; with the reference documents' (``DOC#`` the Validate step's rows too) they
#: are all the routes' methodology read takes (api/projects_handler.py ``_methodology_items``).
ARTIFACT_PREFIXES: Final = tuple(_STEP_PREFIX.values())

REASON_MISSING: Final = 'missing'
REASON_NOT_SELECTED: Final = 'not_selected'

_STEP_LABEL: Final[Mapping[str, str]] = {
    'feedback': 'customer feedback',
    'personas': 'personas',
    'research': 'research',
    'prfaq': 'a PR/FAQ',
    'prd': 'a PRD',
    'prototype': 'a prototype',
    'validation': 'a validation',
}

#: Warning codes (the SPA keys its copy on these).
W_MISSING_UPSTREAM: Final = 'missing_upstream'
W_NOT_SELECTED: Final = 'upstream_not_selected'
W_NO_EVIDENCE: Final = 'no_evidence'
W_DOCUMENTS_SKIPPED: Final = 'reference_documents_skipped'
W_NO_SOURCE: Final = 'no_source_document'
#: (8.00.00) The personas a step reads include some not based on customer feedback (imported, or copied from one):
#: kept and marked, never refused (shared/persona_evidence_marker.py), and said on what reads them.
W_PERSONAS_WITHOUT_EVIDENCE: Final = 'personas_without_evidence'
#: (8.00.00) A document made before 6.04.00, which recorded no block: the one-off backfill's (legacy_block).
W_LEGACY: Final = 'legacy_document'
#: At most this many persona ids a warning names.
MAX_WARNING_IDS: Final = 20


def _ids_with_prefix(items: Iterable[Mapping[str, Any]], prefix: str) -> list[str]:
    """The ``document_id`` / ``persona_id`` (else the sk suffix) of every item under ``prefix``."""
    ids: list[str] = []
    for item in items:
        sk = str(item.get('sk', ''))
        if sk.startswith(prefix):
            ids.append(str(item.get('document_id') or item.get('persona_id') or sk[len(prefix):]))
    return ids


def _ids_of_types(items: Iterable[Mapping[str, Any]], document_types: tuple[str, ...]) -> list[str]:
    """The ``document_id`` of every ``DOC#`` row whose ``document_type`` is one of ``document_types``."""
    return [str(item.get('document_id')) for item in items
            if str(item.get('sk', '')).startswith('DOC#') and item.get('document_type') in document_types]


def present_steps(project_items: Iterable[Mapping[str, Any]]) -> dict[str, list[str]]:
    """Per artifact step, the ids of the artifacts the project holds (the Validate step's: its plans and reports)."""
    items = list(project_items)
    present = {step: _ids_with_prefix(items, prefix) for step, prefix in _STEP_PREFIX.items()}
    present['validation'] = _ids_of_types(items, VALIDATION_DOCUMENT_TYPES)
    return present


def _unbacked_personas(items: Iterable[Mapping[str, Any]], read_ids: Collection[str] | None) -> list[str]:
    """The ids of the personas whose evidence marker counts no review (an import, a copy of one), of those the step
    reads (``read_ids``; None: every persona)."""
    prefix = _STEP_PREFIX['personas']
    ids: list[str] = []
    for item in items:
        marker = item.get('evidence')
        count = marker.get('count') if isinstance(marker, Mapping) else None
        # A stored marker's count reads back as a Decimal (boto3's resource tables), a built one as an int.
        unbacked = isinstance(count, int | Decimal) and not isinstance(count, bool) and count == 0
        sk = str(item.get('sk', ''))
        persona_id = str(item.get('persona_id') or sk[len(prefix):])
        if unbacked and sk.startswith(prefix) and (read_ids is None or persona_id in read_ids):
            ids.append(persona_id)
    return ids


def unbacked_personas_warning(persona_ids: list[str]) -> dict[str, Any]:
    """The warning for a step that reads personas some of which carry no customer evidence (8.00.00, G176)."""
    return {
        'code': W_PERSONAS_WITHOUT_EVIDENCE, 'step': 'personas',
        'message': f'{len(persona_ids)} of the personas it reads are not based on customer feedback (imported, or '
                   'copied from one): they add no evidence.',
        'persona_ids': persona_ids[:MAX_WARNING_IDS],
        'count': len(persona_ids),
    }


def _skip_warning(step: str, upstream: str, reason: str) -> dict[str, str]:
    lead = f'This {_STEP_LABEL[step].removeprefix("a ")} is made without {_STEP_LABEL[upstream]}'
    if reason == REASON_MISSING:
        return {'code': W_MISSING_UPSTREAM, 'step': upstream, 'message': f'{lead}: the project has none yet.'}
    return {'code': W_NOT_SELECTED, 'step': upstream, 'message': f'{lead}: it was not selected.'}


def build(step: str, skipped: list[dict[str, str]], *, evidence: int | None = None,
          extra_warnings: Iterable[dict[str, Any]] = ()) -> dict[str, Any]:
    """An assessment from its parts: one warning per skipped step, then ``extra_warnings``."""
    warnings: list[dict[str, Any]] = [_skip_warning(step, s['step'], s['reason']) for s in skipped]
    warnings.extend(extra_warnings)
    if evidence == 0 and not any(w.get('code') == W_NO_EVIDENCE for w in warnings):
        warnings.append({'code': W_NO_EVIDENCE,
                         'message': 'No customer feedback reached this document: it cites no evidence.'})
    return {'step': step, 'skipped': skipped, 'warnings': warnings, 'evidence': evidence}


def assess(step: str, project_items: Iterable[Mapping[str, Any]], *,
           used: Mapping[str, bool] | None = None, evidence: int | None = None,
           extra_warnings: Iterable[dict[str, Any]] = (),
           read_persona_ids: Collection[str] | None = None) -> dict[str, Any]:
    """The methodology assessment of ``step`` for a project.

    ``used`` says, per upstream step, whether the request reads it (absent = it would
    read it when present). An upstream step the project lacks is ``missing``; one it
    has but the request does not read is ``not_selected``. ``feedback`` is never
    ``missing`` here (whether feedback matches is only known once the job read it):
    its gap is reported through ``evidence == 0``. ``read_persona_ids`` names the personas the request reads (None:
    every one the project holds); the ones among them with no evidence behind them are a warning (8.00.00).
    """
    if step not in UPSTREAM:
        raise ValueError(f'unknown methodology step: {step}')
    items = list(project_items)
    present = present_steps(items)
    used = used or {}
    skipped: list[dict[str, str]] = []
    for upstream in UPSTREAM[step]:
        exists = upstream == 'feedback' or bool(present.get(upstream))
        if not exists:
            skipped.append({'step': upstream, 'reason': REASON_MISSING})
        elif used.get(upstream, True) is False:
            skipped.append({'step': upstream, 'reason': REASON_NOT_SELECTED})
    warnings = list(extra_warnings)
    if 'personas' in UPSTREAM[step] and present.get('personas') and used.get('personas', True) is not False:
        unbacked = _unbacked_personas(items, read_persona_ids)
        if unbacked:
            warnings.append(unbacked_personas_warning(unbacked))
    return build(step, skipped, evidence=evidence, extra_warnings=warnings)


def legacy_block(step: str) -> dict[str, Any]:
    """The block the one-off backfill stores on a document made before 6.04.00 (8.00.00, G175): marked ``legacy``,
    nothing skipped or counted, since nothing was recorded (``evidence`` None: unknown, never 0)."""
    return {
        'step': step, 'skipped': [], 'evidence': None, 'legacy': True,
        'warnings': [{'code': W_LEGACY, 'message': 'Made before 6.04.00: the steps it skipped and the evidence it '
                                                   'read were not recorded.'}],
    }


def human_document(step: str, evidence: int = 0) -> dict[str, Any]:
    """A hand-written PR/FAQ / PRD: ``evidence`` is the reviews its writer cited (8.00.00, ``cited_feedback_ids``);
    none is ``evidence: 0`` with the no-evidence warning, said on the artifact."""
    warnings = [] if evidence > 0 else [{'code': W_NO_EVIDENCE,
                                         'message': 'Written by hand: this document cites no customer feedback yet.'}]
    return {'step': step, 'skipped': [], 'warnings': warnings, 'evidence': evidence}


def documents_skipped_warning(skipped_ids: list[str], cap: int) -> dict[str, Any]:
    """The warning for reference documents the generator's cap left out (M7)."""
    return {
        'code': W_DOCUMENTS_SKIPPED,
        'message': f'Only the first {cap} reference documents are read; {len(skipped_ids)} were left out.',
        'document_ids': skipped_ids,
        'cap': cap,
    }


def overview(project_items: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    """Per methodology step, the upstream steps the project has not produced yet.

    ``GET /projects/{id}`` returns it as ``methodology``. ``prototype.blocked`` is the
    one hard refusal (no PRD and no PR/FAQ: ``POST /build-prototype`` answers 409).
    ``validation.skipped`` reports, never refuses (owner decision, 7.68.00): the project
    holds a decision and a prototype but no validation report, so a decision was made on
    a prototype nobody validated.
    """
    items = list(project_items)
    present = present_steps(items)
    steps: dict[str, Any] = {}
    for step in STEPS:
        missing = [u for u in UPSTREAM[step] if u != 'feedback' and not present.get(u)]
        steps[step] = {'missing': missing, 'count': len(present.get(step, []))}
    steps['prototype']['blocked'] = not present['prd'] and not present['prfaq']
    steps['validation']['skipped'] = validation_skipped(items, present)
    return {'order': list(STEPS), 'steps': steps}


def validation_skipped(project_items: Iterable[Mapping[str, Any]],
                       present: Mapping[str, list[str]] | None = None) -> bool:
    """True when a decision was made on a prototype with no validation report (reported, never refused)."""
    items = list(project_items)
    found = present if present is not None else present_steps(items)
    decided = bool(_ids_of_types(items, ('decision',)))
    return decided and bool(found['prototype']) and not _ids_of_types(items, (VALIDATION_REPORT_TYPE,))


def data_source_use(data_sources: Mapping[str, Any], selected_document_ids: list[str],
                    present: Mapping[str, list[str]]) -> dict[str, bool]:
    """What a PR/FAQ / PRD request reads, from its ``data_sources`` and document selection.

    ``data_sources.feedback`` defaults ON (absent = read feedback); personas and
    documents are read only when asked for, as the generator does. A PR/FAQ counts as
    used when documents are read and the selection is empty (all) or names one.
    """
    reads_documents = bool(data_sources.get('documents') or data_sources.get('research'))
    selected = set(selected_document_ids)
    prfaq_ids = set(present.get('prfaq', []))
    return {
        'feedback': data_sources.get('feedback', True) is not False,
        'personas': bool(data_sources.get('personas')),
        'prfaq': reads_documents and (not selected or bool(selected & prfaq_ids)),
    }


#: A PR/FAQ's or a PRD's refusal when the feedback is its only evidence and none is found: the route's (api/projects.py
#: ``ensure_document_feedback``) and the document job's, when nothing at all reached its prompts.
DOCUMENT_NO_FEEDBACK_MESSAGE: Final = (
    'No feedback data found for the given filters: import reviews first, or ground the document in personas or '
    'documents too'
)


def data_sources_with_defaults(data_sources: object) -> dict[str, Any]:
    """A PR/FAQ / PRD request's ``data_sources`` with ``feedback`` ON when absent (M1).

    An explicit ``feedback: false`` is honoured (the gap is then reported). A
    non-object value is read as ``{}`` (it used to fail inside the job).
    """
    sources = dict(data_sources) if isinstance(data_sources, Mapping) else {}
    sources.setdefault('feedback', True)
    return sources


def for_document_request(doc_type: str, project_items: Iterable[Mapping[str, Any]],
                         doc_config: Mapping[str, Any]) -> dict[str, Any]:
    """The forecast assessment of a PR/FAQ / PRD request, before its job reads anything."""
    items = list(project_items)
    data_sources = doc_config.get('data_sources')
    selected = doc_config.get('selected_document_ids')
    use = data_source_use(
        data_sources if isinstance(data_sources, Mapping) else {},
        [str(i) for i in selected] if isinstance(selected, list) else [],
        present_steps(items),
    )
    # The generator reads the selected personas, or every one when none is selected (its ``_persona_context``).
    personas = doc_config.get('selected_persona_ids')
    read = {str(i) for i in personas} if isinstance(personas, list) and personas else None
    return assess(doc_type, items, used=use, read_persona_ids=read)


def for_prototype_request(project_items: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    """The assessment of a prototype build; ``skipped`` names a missing PRD or PR/FAQ.

    The caller refuses the build (409) when both are missing: ``is_blocked``.
    """
    items = list(project_items)
    present = present_steps(items)
    extra: list[dict[str, Any]] = []
    if not present['prd'] and not present['prfaq']:
        extra.append({'code': W_NO_SOURCE,
                      'message': 'No PRD or PR/FAQ found for this project. Generate at least one first.'})
    # The build reads the named document of each type, else the newest one: every
    # PRD / PR/FAQ the project holds is used, so only a missing one is skipped.
    return assess('prototype', items, extra_warnings=extra)


def is_blocked(assessment: Mapping[str, Any]) -> bool:
    """True when the assessment carries the one hard refusal (a prototype with no source)."""
    return any(w.get('code') == W_NO_SOURCE for w in assessment.get('warnings', []))


#: Bounds of a block copied into a journal (agent run events, plan step rows).
MAX_JOURNAL_ITEMS: Final = 10
MAX_JOURNAL_MESSAGE_CHARS: Final = 300
_JOURNAL_TEXT_CHARS: Final = 64


def _short(value: object) -> str | None:
    return value[:_JOURNAL_TEXT_CHARS] if isinstance(value, str) and value else None


def compact(block: object) -> dict[str, Any] | None:
    """A route's or job's ``methodology`` block, bounded for a journal; None when it is not one.

    Keeps ``step``, ``skipped`` (step + reason), ``warnings`` (code, message, step) and
    ``evidence``; drops anything else (ids a warning lists stay on the document).
    """
    if not isinstance(block, Mapping) or block.get('step') not in UPSTREAM:
        return None
    skipped = [{'step': _short(s.get('step')), 'reason': _short(s.get('reason'))}
               for s in block.get('skipped') or [] if isinstance(s, Mapping) and _short(s.get('step'))]
    warnings = []
    for warning in block.get('warnings') or []:
        if not isinstance(warning, Mapping) or not _short(warning.get('code')):
            continue
        message = warning.get('message')
        row = {'code': _short(warning.get('code')),
               'message': message[:MAX_JOURNAL_MESSAGE_CHARS] if isinstance(message, str) else ''}
        if _short(warning.get('step')):
            row['step'] = _short(warning.get('step'))
        warnings.append(row)
    evidence = block.get('evidence')
    return {
        'step': block['step'],
        'skipped': skipped[:MAX_JOURNAL_ITEMS],
        'warnings': warnings[:MAX_JOURNAL_ITEMS],
        'evidence': evidence if isinstance(evidence, int) and not isinstance(evidence, bool) else None,
    }


def journal_line(block: Mapping[str, Any]) -> str:
    """One plain sentence for a journal: what the step skipped and how much evidence it read."""
    label = _STEP_LABEL.get(str(block.get('step')), str(block.get('step'))).removeprefix('a ')
    skipped = [_STEP_LABEL.get(str(s.get('step')), str(s.get('step'))) for s in block.get('skipped') or []]
    parts = [f'skipped {", ".join(skipped)}' if skipped else 'no step skipped']
    evidence = block.get('evidence')
    if isinstance(evidence, int):
        parts.append(f'{evidence} evidence item(s)')
    warnings = len(block.get('warnings') or [])
    if warnings:
        parts.append(f'{warnings} warning(s)')
    return f'Methodology ({label}): {"; ".join(parts)}.'
