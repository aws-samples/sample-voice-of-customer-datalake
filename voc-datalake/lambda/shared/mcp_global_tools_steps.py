"""The global MCP server's methodology, review, Radar and feedback-edit tools (tenet 4; docs/mcp.md → Tools).

Each tool calls ONE existing route as the token's minter, like every tool in
``shared/mcp_global_tools.py`` (never admin, capped at editor). Nothing here
decides a rule: the route does, so the methodology block, the way-of-working
check on PR/FAQ / PRD writing (``shared/ai_writing.py``: an MCP token is an
autonomous caller) and the project and category access answer exactly as they
do for the web app.

* ``projects_generate`` starts one methodology step (personas, research, PR/FAQ,
  PRD, prototype, and the Validate step's plan or report since 7.68.00) and answers
  the job id with the route's ``methodology`` block; MCP has no push, so
  ``projects_get_job`` reads the job until it ends.
* ``documents_revise_from_comments`` starts "Revise from comments" on a PR/FAQ or
  PRD (an assist job, read with ``projects_get_job``), and
  ``documents_mark_comments_addressed`` marks or clears its threads
  (docs/document-review.md). Before 6.10.00 both were ``generate`` with
  ``step: revise``; ``legacy_revise`` maps such a call to them.
* ``documents_get_prototype_outline`` reads a prototype version's screens, headings and visible text
  (no code, no pins), so a client can name what to change.
* ``documents_draft_prototype_revision``, ``documents_get_prototype_draft``,
  ``documents_apply_prototype_draft`` and ``documents_discard_prototype_draft``: a
  prototype draft from an instruction, read, applied as the next version, or discarded
  (docs/prototype-builder.md, part 2). The draft's signed preview URL never leaves: a
  token holder reads the summary only.
* ``documents_update_prototype_pin`` (8.00.00) replies to, resolves or reopens one tester pin (the pin routes the
  prototype page uses; its answer is the pin's status, never a tester's text).
* ``projects_generate`` with ``step: persona_evidence`` (8.00.00) is the persona card's Refresh evidence: the
  newest matching reviews appended to one persona's evidence, its text never rewritten (docs/project-workspace.md).
* ``radar_read`` reads other brands' reviews (docs/radar.md).
* ``feedback_edit`` corrects one review's category, or its dimensions and tags.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final

from shared.api import MAX_PERSONAS_PER_GENERATION
from shared.dimension_config import MAX_TAG_CHARS, MAX_TAGS
from shared.document_comments import MAX_ADDRESSED_THREADS
from shared.mcp_global_kit import (
    DOMAIN_FEEDBACK_EDIT,
    DOMAIN_PROJECTS,
    DOMAIN_RADAR,
    ID_SCHEMA,
    PROJECT_ID_SCHEMA,
    GlobalTool,
    InvalidToolArgument,
    RouteRequest,
    id_arg,
    int_arg,
    public,
    require_project,
    schema,
    stripped,
    text_arg,
)
from shared.methodology import STEPS, VALIDATION_DOCUMENT_TYPES
from shared.prototype_drafts import MAX_INSTRUCTION_CHARS
from shared.prototype_pins import MAX_BATCH_PINS, MAX_REPLY_CHARS
from shared.prototype_walkthrough import MAX_STEPS as MAX_WALKTHROUGH_STEPS

MAX_BRIEF_CHARS: Final = 4000
MAX_TITLE_CHARS: Final = 200
MAX_RADAR_DAYS: Final = 365
DEFAULT_RADAR_DAYS: Final = 90
MAX_RADAR_LIMIT: Final = 50
DEFAULT_RADAR_LIMIT: Final = 20
MAX_LABEL_CHARS: Final = 128
_JOB_FIELDS: Final = ('job_id', 'status', 'progress', 'current_step', 'job_type', 'created_at', 'updated_at',
                      'completed_at', 'error', 'error_code', 'result')
_START_FIELDS: Final = ('job_id', 'status', 'message', 'methodology')
_REVISE_FIELDS: Final = ('job_id', 'status', 'message')
TOOL_REVISE: Final = 'documents_revise_from_comments'
TOOL_MARK_ADDRESSED: Final = 'documents_mark_comments_addressed'
#: The step the old ``generate`` tool took for "Revise from comments" (accepted through 6.10.00).
LEGACY_REVISE_STEP: Final = 'revise'
#: What ``projects_generate`` starts: every methodology step's artifact but Validate's own, which is two documents
#: (7.68.00, shared/project_validation_routes.py): its plan and its report.
VALIDATION_STEPS: Final = VALIDATION_DOCUMENT_TYPES
#: The persona card's Refresh evidence (8.00.00): one persona's newest matching reviews appended to its evidence, no
#: job (POST …/personas/{persona_id}/evidence/refresh), folded in to keep tools/list small.
EVIDENCE_STEP: Final = 'persona_evidence'
GENERATE_STEPS: Final = (*(step for step in STEPS if step != 'validation'), *VALIDATION_STEPS, EVIDENCE_STEP)
_EVIDENCE_FIELDS: Final = ('persona_id', 'added', 'evidence_refreshed_at')
#: `documents_update_prototype_pin`'s actions, each its own route.
PIN_ACTIONS: Final = ('reply', 'resolve', 'reopen')
_PIN_FIELDS: Final = ('pin_id', 'status', 'addressed_by')


def _step_request(step: str, project: str, title: str | None, brief: str | None,
                  args: Mapping[str, Any]) -> RouteRequest:
    """The route and body of one methodology step (each spelled out: the CDK spec checks every path is wired)."""
    if step == 'personas':
        count = int_arg(args, 'count', default=3, low=1, high=MAX_PERSONAS_PER_GENERATION)
        # Additive: a headless call never replaces the project's personas.
        body = {'persona_count': count, 'keep_existing_personas': True}
        return RouteRequest(DOMAIN_PROJECTS, 'POST', f'/projects/{project}/personas/generate', body=body)
    if step == 'research':
        body = {key: value for key, value in (('question', brief), ('title', title)) if value}
        return RouteRequest(DOMAIN_PROJECTS, 'POST', f'/projects/{project}/research', body=body)
    if step == 'prototype':
        return RouteRequest(DOMAIN_PROJECTS, 'POST', f'/projects/{project}/build-prototype',
                            body={'title': title} if title else {})
    if step == 'validation_plan':
        return RouteRequest(DOMAIN_PROJECTS, 'POST', f'/projects/{project}/validation/plan', body={})
    if step == 'validation_report':
        return RouteRequest(DOMAIN_PROJECTS, 'POST', f'/projects/{project}/validation/report', body={})
    if step == EVIDENCE_STEP:
        persona = id_arg(args, 'persona_id')
        return RouteRequest(DOMAIN_PROJECTS, 'POST', f'/projects/{project}/personas/{persona}/evidence/refresh', body={})
    body = {'doc_type': step, **({'title': title} if title else {}), **({'feature_idea': brief} if brief else {})}
    return RouteRequest(DOMAIN_PROJECTS, 'POST', f'/projects/{project}/document', body=body)


def _generate(args: Mapping[str, Any], project: str | None) -> RouteRequest:
    step = args.get('step')
    if step not in GENERATE_STEPS:
        raise InvalidToolArgument(f'step must be one of: {", ".join(GENERATE_STEPS)}')
    title = text_arg(args, 'title', max_length=MAX_TITLE_CHARS)
    brief = text_arg(args, 'brief', max_length=MAX_BRIEF_CHARS)
    return _step_request(str(step), require_project(project), title, brief, args)


def _passed_threads(args: Mapping[str, Any]) -> dict[str, Any]:
    """``thread_ids`` as given: the route checks them, and its 400 is the tool's error."""
    return {} if args.get('thread_ids') is None else {'thread_ids': args['thread_ids']}


def _revise(args: Mapping[str, Any], project: str | None) -> RouteRequest:
    """Start a pass (POST …/revise-from-comments).

    The route decides the pass's outcome: an MCP token is an autonomous caller, so it gets
    recommendations unless its minter (and the project's owner) work AI-driven, when the server
    applies the revision as a new version and marks the threads itself.
    """
    d = id_arg(args, 'document_id')
    p = require_project(project)
    return RouteRequest(DOMAIN_PROJECTS, 'POST', f'/projects/{p}/documents/{d}/revise-from-comments',
                        body=_passed_threads(args))


def _mark_addressed(args: Mapping[str, Any], project: str | None) -> RouteRequest:
    """Mark (``addressed`` true, the default) or clear (false) the threads by the version ``document_id``
    names (POST …/comments/addressed); ``addressed`` goes to the route as given, like ``thread_ids``."""
    d = id_arg(args, 'document_id')
    p = require_project(project)
    body = {**_passed_threads(args), 'addressed': args.get('addressed', True)}
    return RouteRequest(DOMAIN_PROJECTS, 'POST', f'/projects/{p}/documents/{d}/comments/addressed', body=body)


def legacy_revise(args: Mapping[str, Any]) -> tuple[str, dict[str, Any]]:
    """The tool and arguments an old ``generate`` call with ``step: revise`` now is.

    Without ``mark_addressed``: a pass (``documents_revise_from_comments``); with it, the threads marked
    (true) or cleared (false) (``documents_mark_comments_addressed`` with ``addressed``).
    """
    kept = {key: value for key, value in args.items() if key not in ('step', 'mark_addressed')}
    if args.get('mark_addressed') is None:
        return TOOL_REVISE, kept
    return TOOL_MARK_ADDRESSED, {**kept, 'addressed': args['mark_addressed']}


def _started(payload: object, args: Mapping[str, Any]) -> object:
    """The start answer: the step, the job and the route's methodology block (absent for personas); a refresh's
    count and time instead (its stored entries name who refreshed by Cognito subject: never answered here)."""
    answer = payload if isinstance(payload, Mapping) else {}
    fields = _EVIDENCE_FIELDS if args.get('step') == EVIDENCE_STEP else _START_FIELDS
    return {'step': args.get('step'), **{key: answer[key] for key in fields if key in answer}}


def _update_pin(args: Mapping[str, Any], project: str | None) -> RouteRequest:
    """Reply to (``text``), resolve or reopen pin ``pin_id`` of prototype ``document_id``: the route checks the pin is
    the prototype's and may move, and screens the reply's text; its 400 or 409 is the tool's error."""
    action = args.get('action')
    if action not in PIN_ACTIONS:
        raise InvalidToolArgument(f'action must be one of: {", ".join(PIN_ACTIONS)}')
    text = text_arg(args, 'text', max_length=MAX_REPLY_CHARS, required=action == 'reply')
    if text is not None and action != 'reply':
        raise InvalidToolArgument('text goes with action reply only')
    p, d, pin = require_project(project), id_arg(args, 'document_id'), id_arg(args, 'pin_id')
    if action == 'reply':
        return RouteRequest(DOMAIN_PROJECTS, 'POST', f'/projects/{p}/prototypes/{d}/pins/{pin}/replies',
                            body={'text': text})
    if action == 'resolve':
        return RouteRequest(DOMAIN_PROJECTS, 'POST', f'/projects/{p}/prototypes/{d}/pins/{pin}/resolve', body={})
    return RouteRequest(DOMAIN_PROJECTS, 'POST', f'/projects/{p}/prototypes/{d}/pins/{pin}/reopen', body={})


def _pin_updated(payload: object, _args: Mapping[str, Any]) -> dict:
    """The pin's id, status and addressing revision with its reply count: never a tester's comment or reply text
    (a pin may be flagged, so its text stays out of a model's context as documents_list_prototype_feedback keeps it)."""
    answer = payload if isinstance(payload, Mapping) else {}
    pin = answer.get('pin') if isinstance(answer.get('pin'), Mapping) else {}
    replies = pin.get('replies')
    return {'success': answer.get('success'),
            'pin': {**{key: pin.get(key) for key in _PIN_FIELDS},
                    'replies': len(replies) if isinstance(replies, list) else 0}}


def _revise_started(payload: object, _args: Mapping[str, Any]) -> dict:
    """The pass's job: read its result with ``projects_get_job``."""
    answer = payload if isinstance(payload, Mapping) else {}
    return {key: answer[key] for key in _REVISE_FIELDS if key in answer}


def _start_draft(args: Mapping[str, Any], project: str | None) -> RouteRequest:
    """Start a draft (POST …/drafts): the route drafts on the newest version of ``document_id``'s series.

    Exactly one of ``instruction`` (words) and ``pin_ids`` (tester pins to incorporate, ids only: the route
    reads the pins, refuses another series' and withholds flagged ones); the ids reach the route as given.
    """
    if (args.get('instruction') is None) == (args.get('pin_ids') is None):
        raise InvalidToolArgument('give either instruction or pin_ids')
    if args.get('pin_ids') is not None:
        body: dict[str, Any] = {'pin_ids': args['pin_ids']}
    else:
        body = {'instruction': text_arg(args, 'instruction', max_length=MAX_INSTRUCTION_CHARS, required=True)}
    p = require_project(project)
    d = id_arg(args, 'document_id')
    return RouteRequest(DOMAIN_PROJECTS, 'POST', f'/projects/{p}/prototypes/{d}/drafts', body=body)


def _get_outline(args: Mapping[str, Any], project: str | None) -> RouteRequest:
    p = require_project(project)
    d = id_arg(args, 'document_id')
    return RouteRequest(DOMAIN_PROJECTS, 'GET', f'/projects/{p}/prototypes/{d}/outline')


def _get_walkthrough(args: Mapping[str, Any], project: str | None) -> RouteRequest:
    p = require_project(project)
    d = id_arg(args, 'document_id')
    return RouteRequest(DOMAIN_PROJECTS, 'GET', f'/projects/{p}/prototypes/{d}/walkthrough')


def _set_walkthrough(args: Mapping[str, Any], project: str | None) -> RouteRequest:
    """The steps reach the route as given: its 400 (naming the step and the field) is the tool's error."""
    if not isinstance(args.get('steps'), list):
        raise InvalidToolArgument('steps must be a list (an empty one removes the walkthrough)')
    body: dict[str, Any] = {'steps': args['steps']}
    if args.get('edit_id') is not None:
        body['edit_id'] = id_arg(args, 'edit_id')
    p = require_project(project)
    d = id_arg(args, 'document_id')
    return RouteRequest(DOMAIN_PROJECTS, 'PUT', f'/projects/{p}/prototypes/{d}/walkthrough', body=body)


def _draft_walkthrough(args: Mapping[str, Any], project: str | None) -> RouteRequest:
    p = require_project(project)
    d = id_arg(args, 'document_id')
    return RouteRequest(DOMAIN_PROJECTS, 'POST', f'/projects/{p}/prototypes/{d}/walkthrough/draft', body={})


def _draft_ids(args: Mapping[str, Any], project: str | None) -> tuple[str, str, str]:
    """A draft route's ids: the project checked, then the document and the draft as given. Each route writes its own
    path literally, so lib/stacks/api-stack-mcp-global.test.ts reads every route this module builds."""
    return require_project(project), id_arg(args, 'document_id'), id_arg(args, 'draft_id')


def _get_draft(args: Mapping[str, Any], project: str | None) -> RouteRequest:
    p, d, draft = _draft_ids(args, project)
    return RouteRequest(DOMAIN_PROJECTS, 'GET', f'/projects/{p}/prototypes/{d}/drafts/{draft}')


def _apply_draft(args: Mapping[str, Any], project: str | None) -> RouteRequest:
    p, d, draft = _draft_ids(args, project)
    return RouteRequest(DOMAIN_PROJECTS, 'POST', f'/projects/{p}/prototypes/{d}/drafts/{draft}/apply', body={})


def _discard_draft(args: Mapping[str, Any], project: str | None) -> RouteRequest:
    """Discard (DELETE …/drafts/{draft_id}): the draft's job deleted, and only a draft job of that prototype's series."""
    p, d, draft = _draft_ids(args, project)
    return RouteRequest(DOMAIN_PROJECTS, 'DELETE', f'/projects/{p}/prototypes/{d}/drafts/{draft}')


def _applied(payload: object, _args: Mapping[str, Any]) -> dict:
    """The new version, without its storage keys or its signed prototype URL, and a feedback draft's
    ``incorporation`` (the pins marked, replied to, not written)."""
    answer = payload if isinstance(payload, Mapping) else {}
    shaped = {'success': answer.get('success'), 'document': public(answer.get('document'))}
    if isinstance(answer.get('incorporation'), Mapping):
        shaped['incorporation'] = stripped(answer['incorporation'], {})
    return shaped


def _get_job(args: Mapping[str, Any], project: str | None) -> RouteRequest:
    job_id = id_arg(args, 'job_id')
    return RouteRequest(DOMAIN_PROJECTS, 'GET', f'/projects/{require_project(project)}/jobs/{job_id}')


def _job(payload: object, _args: Mapping[str, Any]) -> dict:
    """The job without who started it (a Cognito subject)."""
    answer = payload if isinstance(payload, Mapping) else {}
    return {key: answer[key] for key in _JOB_FIELDS if key in answer}


def _read_radar(args: Mapping[str, Any], _project: str | None) -> RouteRequest:
    if args.get('brand') in (None, ''):
        return RouteRequest(DOMAIN_RADAR, 'GET', '/radar')
    query = {'days': int_arg(args, 'days', default=DEFAULT_RADAR_DAYS, low=1, high=MAX_RADAR_DAYS),
             'limit': int_arg(args, 'limit', default=DEFAULT_RADAR_LIMIT, low=1, high=MAX_RADAR_LIMIT)}
    return RouteRequest(DOMAIN_RADAR, 'GET', f"/radar/brands/{id_arg(args, 'brand')}/reviews", query=query)


def _radar(payload: object, args: Mapping[str, Any]) -> object:
    """The overview without the scan settings but whether an Exa key is set (``settings.exa_configured``: the
    owner's (a) of 2026-12-08, 7.488.00; the key itself is set through REST and the settings page only), or a brand's
    reviews page."""
    if args.get('brand') in (None, '') and isinstance(payload, Mapping):
        overview = {key: value for key, value in payload.items() if key != 'settings'}
        settings = payload.get('settings')
        if isinstance(settings, Mapping) and isinstance(settings.get('exa_configured'), bool):
            overview['settings'] = {'exa_configured': settings['exa_configured']}
        return stripped(overview, args)
    return stripped(payload, args)


def _dimension_changes(args: Mapping[str, Any]) -> dict[str, Any]:
    body: dict[str, Any] = {}
    dimensions = args.get('dimensions')
    if dimensions is not None:
        if not isinstance(dimensions, Mapping) or not all(
                v is None or (isinstance(v, str) and len(v) <= MAX_LABEL_CHARS) for v in dimensions.values()):
            raise InvalidToolArgument('dimensions must map a dimension key to a value string or null')
        body['dimensions'] = dict(dimensions)
    tags = args.get('tags')
    if tags is not None:
        if not isinstance(tags, list) or len(tags) > MAX_TAGS or not all(
                isinstance(t, str) and len(t) <= MAX_TAG_CHARS for t in tags):
            raise InvalidToolArgument(f'tags must be at most {MAX_TAGS} strings of at most {MAX_TAG_CHARS} characters')
        body['tags'] = list(tags)
    return body


def _edit_feedback(args: Mapping[str, Any], _project: str | None) -> RouteRequest:
    feedback_id = id_arg(args, 'feedback_id')
    category = text_arg(args, 'category', max_length=MAX_LABEL_CHARS)
    changes = _dimension_changes(args)
    if bool(category) == bool(changes):
        raise InvalidToolArgument('give either category (with an optional subcategory) or dimensions / tags')
    if category:
        subcategory = text_arg(args, 'subcategory', max_length=MAX_LABEL_CHARS)
        body = {'category': category, **({'subcategory': subcategory} if subcategory else {})}
        return RouteRequest(DOMAIN_FEEDBACK_EDIT, 'PUT', f'/feedback/{feedback_id}/category', body=body)
    return RouteRequest(DOMAIN_FEEDBACK_EDIT, 'PUT', f'/feedback/{feedback_id}/dimensions', body=changes)


_TEXT = {'type': 'string', 'maxLength': MAX_LABEL_CHARS}
_THREAD_IDS = {'type': 'array', 'items': {'type': 'string'}, 'minItems': 1, 'maxItems': MAX_ADDRESSED_THREADS}

STEP_TOOLS: Final[tuple[GlobalTool, ...]] = (
    GlobalTool(
        'projects_generate', 'Start a methodology step',
        'Start a methodology step: `step` personas (adds `count`, never replaces), research (`brief` = the '
        'question), prfaq or prd (`brief` = the idea; the user and the project owner must work AI-driven), '
        'prototype (from the newest PRD or PR/FAQ), validation_plan or validation_report: a job_id for '
        'projects_get_job and a `methodology` block (tell the user its skipped steps and warnings); '
        "persona_evidence: add `persona_id`'s newest matching reviews to its evidence.",
        schema({'project_id': PROJECT_ID_SCHEMA, 'step': {'type': 'string', 'enum': list(GENERATE_STEPS)},
                'title': {'type': 'string', 'maxLength': MAX_TITLE_CHARS},
                'brief': {'type': 'string', 'maxLength': MAX_BRIEF_CHARS},
                'count': {'type': 'integer', 'minimum': 1, 'maximum': MAX_PERSONAS_PER_GENERATION},
                'persona_id': ID_SCHEMA}, ('step',)),
        _generate, _started, write=True, project_scoped=True),
    GlobalTool(
        'projects_get_job', 'Get a project job',
        'A project job by `job_id` (from projects_generate, documents_revise_from_comments or a draft tool): '
        'status, progress, result. Poll until completed (the document with its methodology block, or the revision '
        'outcome) or failed.',
        schema({'project_id': PROJECT_ID_SCHEMA, 'job_id': ID_SCHEMA}, ('job_id',)),
        _get_job, _job, project_scoped=True),
    GlobalTool(
        'documents_revise_from_comments', 'Revise from comments',
        '"Revise from comments" on PR/FAQ or PRD `document_id`: the AI reads the answered, unaddressed review '
        'threads (or `thread_ids`, up to 50) and the evidence. A job_id for projects_get_job: `recommendations` '
        '(nothing written), or `applied` (a new version, threads marked addressed) when the user and the project '
        'owner work AI-driven.',
        schema({'project_id': PROJECT_ID_SCHEMA, 'document_id': ID_SCHEMA, 'thread_ids': _THREAD_IDS},
               ('document_id',)),
        _revise, _revise_started, write=True, project_scoped=True),
    GlobalTool(
        'documents_mark_comments_addressed', 'Mark comments addressed',
        'Mark review threads `thread_ids` (1-50) of a PR/FAQ or PRD addressed by the version `document_id` that '
        'answers them; `addressed: false` clears the mark.',
        schema({'project_id': PROJECT_ID_SCHEMA, 'document_id': ID_SCHEMA, 'thread_ids': _THREAD_IDS,
                'addressed': {'type': 'boolean', 'default': True}}, ('document_id', 'thread_ids')),
        _mark_addressed, stripped, write=True, project_scoped=True),
    GlobalTool(
        'documents_get_prototype_outline', 'Get a prototype outline',
        "A prototype version's outline: screens (routes), headings and visible text (no code, no pins; capped: "
        '`truncated`), to name what to change.',
        schema({'project_id': PROJECT_ID_SCHEMA, 'document_id': ID_SCHEMA}, ('document_id',)),
        _get_outline, stripped, project_scoped=True),
    GlobalTool(
        'documents_get_prototype_walkthrough', 'Get a prototype walkthrough',
        "A prototype version's guided walkthrough: steps (title, body, selector or anchor), [] when none.",
        schema({'project_id': PROJECT_ID_SCHEMA, 'document_id': ID_SCHEMA}, ('document_id',)),
        _get_walkthrough, stripped, project_scoped=True),
    GlobalTool(
        'documents_set_prototype_walkthrough', 'Set a prototype walkthrough',
        "Save a prototype's walkthrough as the next version of `document_id` (the newest): `steps` (up to 10: "
        '`title` ≤ 80 characters, plain-text `body` ≤ 280, a `selector` or an `anchor` {route, bbox}; [] removes '
        'them). `edit_id` makes a retry the same version.',
        schema({'project_id': PROJECT_ID_SCHEMA, 'document_id': ID_SCHEMA,
                'steps': {'type': 'array', 'maxItems': MAX_WALKTHROUGH_STEPS, 'items': {'type': 'object'}},
                'edit_id': ID_SCHEMA}, ('document_id', 'steps')),
        _set_walkthrough, _applied, write=True, project_scoped=True),
    GlobalTool(
        'documents_draft_prototype_walkthrough', 'Draft a prototype walkthrough',
        "AI walkthrough steps from a prototype's screens and PRD / PR/FAQ, nothing saved: a job_id whose result "
        '(projects_get_job) is `steps` for documents_set_prototype_walkthrough.',
        schema({'project_id': PROJECT_ID_SCHEMA, 'document_id': ID_SCHEMA}, ('document_id',)),
        _draft_walkthrough, _revise_started, write=True, project_scoped=True),
    GlobalTool(
        'documents_draft_prototype_revision', 'Draft a prototype revision',
        'Ask the AI to change prototype `document_id`: `instruction` or `pin_ids` (up to 50, from '
        'documents_list_prototype_feedback). Drafted on the newest version, nothing saved: a job_id whose result '
        '(projects_get_job) is the `draft_id`.',
        schema({'project_id': PROJECT_ID_SCHEMA, 'document_id': ID_SCHEMA,
                'instruction': {'type': 'string', 'maxLength': MAX_INSTRUCTION_CHARS},
                'pin_ids': {'type': 'array', 'items': ID_SCHEMA, 'minItems': 1, 'maxItems': MAX_BATCH_PINS}},
               ('document_id',)),
        _start_draft, _revise_started, write=True, project_scoped=True),
    GlobalTool(
        'documents_get_prototype_draft', 'Get a prototype draft',
        "A prototype draft: instruction, the AI's summary, `base_version`; from pins (`kind` feedback) also "
        '`outcomes` per pin (done / not_done, a note), `withheld` and `ignored` pin ids. No preview (the prototype '
        'page shows it).',
        schema({'project_id': PROJECT_ID_SCHEMA, 'document_id': ID_SCHEMA, 'draft_id': ID_SCHEMA},
               ('document_id', 'draft_id')),
        _get_draft, stripped, project_scoped=True),
    GlobalTool(
        'documents_apply_prototype_draft', 'Apply a prototype draft',
        'Save a prototype draft as the next version (earlier kept; applying again gives the same). A draft from '
        'pins also marks its done pins addressed and replies to the others (`incorporation`). Refused if a version '
        'was saved since: draft again.',
        schema({'project_id': PROJECT_ID_SCHEMA, 'document_id': ID_SCHEMA, 'draft_id': ID_SCHEMA},
               ('document_id', 'draft_id')),
        _apply_draft, _applied, write=True, project_scoped=True),
    GlobalTool(
        'documents_discard_prototype_draft', 'Discard a prototype draft',
        'Discard a prototype draft (`document_id`, `draft_id`) for everyone; saved versions untouched.',
        schema({'project_id': PROJECT_ID_SCHEMA, 'document_id': ID_SCHEMA, 'draft_id': ID_SCHEMA},
               ('document_id', 'draft_id')),
        _discard_draft, stripped, write=True, project_scoped=True),
    GlobalTool(
        'documents_update_prototype_pin', 'Answer a prototype pin',
        '`action` reply (`text`), resolve or reopen tester pin `pin_id` (from documents_list_prototype_feedback) '
        'on prototype `document_id`. Answers its status.',
        schema({'project_id': PROJECT_ID_SCHEMA, 'document_id': ID_SCHEMA, 'pin_id': ID_SCHEMA,
                'action': {'type': 'string', 'enum': list(PIN_ACTIONS)},
                'text': {'type': 'string', 'maxLength': MAX_REPLY_CHARS}}, ('document_id', 'pin_id', 'action')),
        _update_pin, _pin_updated, write=True, project_scoped=True),
    GlobalTool(
        'radar_read', 'Read Radar',
        "Radar: other brands' (competitors') public reviews, apart from your customer feedback (never count, chart "
        'or cite them as your customers). No `brand`: tracked brands and totals; a `brand` key: its reviews (`days` '
        'default 90, `limit` ≤ 50).',
        schema({'brand': ID_SCHEMA, 'days': {'type': 'integer', 'minimum': 1, 'maximum': MAX_RADAR_DAYS},
                'limit': {'type': 'integer', 'minimum': 1, 'maximum': MAX_RADAR_LIMIT}}),
        _read_radar, _radar),
    GlobalTool(
        'feedback_edit', 'Correct a feedback item',
        'Correct feedback item `feedback_id`: its `category` (+ optional `subcategory`, from '
        'feedback_list_categories), or its `dimensions` (key to value, null clears) and `tags`; not both.',
        schema({'feedback_id': ID_SCHEMA, 'category': _TEXT, 'subcategory': _TEXT,
                'dimensions': {'type': 'object', 'additionalProperties': {'type': ['string', 'null']}},
                'tags': {'type': 'array', 'maxItems': MAX_TAGS, 'items': {'type': 'string'}}}, ('feedback_id',)),
        _edit_feedback, stripped, write=True),
)
