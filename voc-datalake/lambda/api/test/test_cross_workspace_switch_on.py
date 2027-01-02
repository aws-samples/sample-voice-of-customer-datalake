"""The cross-workspace suite with the projects seam ON, as a deployment born with ``-c workspacesNative=true`` serves
the routes cross_workspace_pending.py lists (the owner's workspace-bounds proof).

``-c workspacesNative=true`` sets ``PROJECTS_RESOLVE=true`` on every Lambda (lib/utils/workspaces-native.ts), which
turns shared/project_request_scope.py ``RESOLVE`` on: the projects API's middleware, its routers and the seam's other
callers then act in the workspace ``X-Workspace-Id`` names. test_cross_workspace_routes.py judges production as it is
today (the seam off: those routes act on the deployment, so they are behind the switch); this suite judges the same
routes with it on. Every route behind the switch is in exactly one table of cross_workspace_switch_on_tables.py:

* a route that resolves the workspace with the seam on gets its two-workspace case (``SWITCHED_CASES``) and the same
  generated checks as the seam-off suite: naming B answers the one 404, byte for byte a made-up workspace's, B's ids
  are refused as ids that exist nowhere, nothing changes, and the same requests work inside A and inside B. Until its
  case is written it is in ``CASES_TO_WRITE``, by slice, which only shrinks;
* ``NOT_YET_SWITCHED``: refused by name in a workspace (409 ``not_per_workspace_yet``), after resolving it;
* ``NOT_BUILT``: still the deployment's, not built for a workspace yet, each with the slice that moves it.

``BY_DESIGN_SWITCHED`` holds by-design routes (test_cross_workspace_routes.py ``BY_DESIGN``: routed by a row rather
than the header, or the users API's accounts) whose no-leak check runs with the seam on too. The reason tables' own
checks are test_cross_workspace_switch_on_reasons.py's.

Which routes resolve with the seam on is read, not listed: cross_workspace_closure.py's scan with the seam followed
(``SEAMS_OFF`` emptied), and a router the projects API includes takes its middleware's resolution, but for a path the
API resolves its own scope for (projects_handler.py ``_resolves_its_own_scope``).
"""
from __future__ import annotations

import ast
import importlib
import importlib.util
import re
import time
from collections.abc import Callable, Generator
from contextlib import contextmanager
from dataclasses import replace
from functools import cache, partial
from operator import attrgetter
from typing import Any
from unittest.mock import MagicMock, patch

import boto3
import cross_workspace_closure as closure
import pytest
from cross_workspace_switch_on_s3_worlds import FREE_ROW, LOGO, REFERENCE, S3_WORLDS, SETUP_REVISION, VOTE, VOTED_ROW
from cross_workspace_switch_on_tables import BY_DESIGN_SWITCHED, CASES_TO_WRITE, NOT_BUILT, NOT_YET_SWITCHED
from cross_workspace_switch_on_worlds import (
    AUDIT_SEED,
    BOTH,
    CITED_ELSEWHERE_REVIEW,
    PLACES,
    RAW_BUCKET,
    STEP,
    Place,
    _review,
    projects_world,
    voice_session,
)
from cross_workspace_worlds import ADA, ADA_MEMBER_ONLY, B_MARK, UNKNOWN, WS_A, WS_B, RouteCase, World
from engineering_cross_workspace import ENGINEERING_CASES
from moto import mock_aws
from moto_helpers import pk_sk_table
from test_cross_workspace_routes import (
    BY_DESIGN,
    INSTANCE_RESOLVER_FILES,
    WORKSPACE_SCOPED,
    _fixed_foreign,
    _foreign,
    _refused,
    _send,
    case_problems,
    check_b_ids_inside_b,
    check_inside_a,
    check_missing_header,
    check_no_cognito_call,
    check_one_id_from,
    check_other_workspace_header,
    check_other_workspace_ids,
    inventory,
    pending,
)
from test_route_admin_gates import API_DIR, SHARED_DIR

from shared import document_versions
from shared import prioritization_axes as axes_mod
from shared.deployment_freeze import WORKSPACE_REQUIRED_CODE
from shared.workspace import NOT_FOUND

#: Why a projects request without the header answers 409: with the switch on a project lives in a workspace, so a
#: request naming none is refused (``workspace_required``, 3h-S12a-2a), never served the deployment's rows; check 3
#: expects exactly that refusal and no row of any place changed.
_WORKSPACE_REQUIRED = ("the switch on: a projects request naming no workspace is refused 409 workspace_required "
                       "(3h-S12a-2a), never the deployment's rows")
_SIDES = ('A', 'B', UNKNOWN)
Getter = Callable[[Place], str]


@pytest.fixture(autouse=True)
def _lease_clock_held(monkeypatch: pytest.MonkeyPatch) -> None:
    """(7.613.00, the flaky-test item) Each case runs whole routes on moto, and on a starved worker one step can
    outlast the document versions' 5 s migration lease on the wall clock: the case then read "lease was lost" (13 of
    the grid's cases at load 212). The lease's clock is held at the case's start (shared/document_versions.py
    ``_LEASE_CLOCK``), so no lease a case takes runs out under it; the lease's expiry has its own tests, and a case
    that needs a lease to run out does not belong in this file."""
    held = time.time()
    monkeypatch.setattr(document_versions, '_LEASE_CLOCK', lambda: held)


def test_the_grid_holds_the_document_versions_lease_clock() -> None:
    clock = document_versions._LEASE_CLOCK
    assert clock is not None
    first = clock()
    time.sleep(0.01)
    assert clock() == first  # held, not moving


def _project(place: Place) -> str:
    return place.project


def _child(kind: str, n: int = 1) -> Getter:
    return lambda place: place.child(kind, n)


def _projects(ids: dict[str, Getter] | None = None, **fields: Any) -> RouteCase:
    """A case of a route under the projects API's middleware (projects_handler.py's and its routers'):
    each id read from each place (A's, B's, an unknown one's, and the deployment's,
    which check 2 also sends inside A), and without the header the switch's 409, exactly."""
    sides = {side: {name: get(PLACES[side]) for name, get in ids.items()} for side in _SIDES} if ids else {}
    deployment = {name: get(PLACES['deployment']) for name, get in ids.items()} if ids else None
    return RouteCase(ids=sides, deployment_ids=deployment, without_a_workspace=_WORKSPACE_REQUIRED,
                     status_without_a_workspace=409,
                     refusal_without_a_workspace='shared.project_request_scope.WORKSPACE_REQUIRED',
                     refusal_code_without_a_workspace=WORKSPACE_REQUIRED_CODE, **fields)


#: Why a request of S3's routes without the header keeps the deployment's rows: the seam answers the deployment for a
#: request naming no workspace (shared/project_request_scope.py ``project_scope``); only the projects API refuses it.
_AS_THE_DEPLOYMENT = ("the deployment's own rows, as the seam answers a request naming no workspace "
                      '(shared/project_request_scope.py project_scope)')
#: S3's admins' routes: without the header the deployment's ``admins`` group's (check 3 expects 403 for anyone else).
_ADMINS: dict[str, Any] = {'deployment_admins_without_a_workspace': True}
_CAPS = {'daily_cap': 40, 'sender_daily_cap': 4, 'daily_model_calls': 90}


def _seam(ids: dict[str, Getter] | None = None, **fields: Any) -> RouteCase:
    """A case of an S3 route on the projects seam outside the projects API (settings, ballots, engineering): each id
    read from each place, the deployment's too, and without the header the deployment's own rows (check 3 then also
    proves A's ids are answered there exactly as unknown ones)."""
    sides = {side: {name: get(PLACES[side]) for name, get in ids.items()} for side in _SIDES} if ids else {}
    deployment = {name: get(PLACES['deployment']) for name, get in ids.items()} if ids else None
    return RouteCase(ids=sides, deployment_ids=deployment, without_a_workspace=_AS_THE_DEPLOYMENT, **fields)


_P: dict[str, Getter] = {'project_id': _project}
_MEMBER = {**_P, 'member_sub': attrgetter('member')}
_NEW_MEMBER = {**_P, 'new_member': attrgetter('newcomer')}
_NEW_OWNER = {**_P, 'new_owner': attrgetter('member')}
_PERSONA = {**_P, 'persona_id': _child('pe')}
_DOCUMENT = {**_P, 'document_id': _child('d')}
#: A duplicate's source document and its target, the place's second project.
_DUPLICATE = {**_DOCUMENT, 'target_project_id': attrgetter('second')}
_PRFAQ = {**_P, 'document_id': _child('pr')}
_THREAD = {**_PRFAQ, 'thread_id': attrgetter('thread')}
_RESTORE = {**_P, 'document_id': _child('pr', 2), 'version_id': _child('pr')}
_DECISION_IDS = {**_P, 'document_id': _child('dec')}
_JOB = {**_P, 'job_id': _child('job')}
_SOURCE = {**_P, 'doc_id': _child('src')}
_ROW: dict[str, Getter] = {'row_id': _child('row')}
_ROW_PROJECT = {**_ROW, **_P, 'prd_id': _child('prd')}
_PROJECT_PRD = {**_P, 'prd_id': _child('prd')}
_MERGE = {**_DOCUMENT, 'prfaq_id': _child('pr')}
_PROTOTYPE = {**_P, 'document_id': attrgetter('prototype')}
_PIN = {**_PROTOTYPE, 'pin_id': attrgetter('pin')}
_RESOLVED_PIN = {**_PROTOTYPE, 'pin_id': attrgetter('resolved')}
_ADDRESSED_PIN = {**_PROTOTYPE, 'pin_id': attrgetter('addressed')}
_DRAFT = {**_PROTOTYPE, 'draft_id': _child('draft')}
_COMMENT = {**_PRFAQ, 'comment_id': attrgetter('thread')}
#: S3's ids: a design reference of the place's, its board rows with and without an open vote, the vote.
_REFERENCE: dict[str, Getter] = {'ref_id': lambda place: REFERENCE[place.side]}
_FREE_ROW: dict[str, Getter] = {'row_id': _child('row', FREE_ROW)}
_VOTED_ROW: dict[str, Getter] = {'row_id': _child('row', VOTED_ROW)}
_VOTE: dict[str, Getter] = {'session_id': lambda place: VOTE[place.side]}
_PROPOSAL = {**_P, 'proposal_id': attrgetter('proposal')}
#: A persona of the place's company library, and a job of the library.
_LIBRARY_PERSONA: dict[str, Getter] = {'persona_id': _child('cp')}
_LIBRARY_JOB: dict[str, Getter] = {'job_id': _child('job', 2)}
#: The place's voice sessions: with its persona, and its product interview.
_PERSONA_SESSION = {**_PERSONA, 'session_id': lambda place: voice_session(place, 'persona')}
_PRODUCT_SESSION = {**_P, 'session_id': lambda place: voice_session(place, 'product')}
#: What a voice session's start writes that is no workspace's (shared/voice_sessions.py): its count rows (the
#: deployment's month, one runtime and one bill; a person's sessions today and this minute). The relay's scratch,
#: A's evidence, is A's own since 7.587.00 (``ws/{A}/scratch/voice/``; the ends write only the live set and A's row).
_VOICE_COUNTS = {('VOICEUSE#DEPLOYMENT#', 'USAGE'): "the deployment's month of voice: one runtime, one bill",
                 ('VOICEDAY#', 'COUNT'): "a person's sessions today (the product writes the caller's own; the "
                                         "check sees only that it holds no other place's)",
                 ('VOICERATE#', 'COUNT'): "a person's sessions this minute (as the day's count)"}
#: The runtime's live streams: one set the whole deployment shares (its concurrency cap), holding every place's
#: session ids by design.
_VOICE_LIVE = {('VOICEUSE#LIVE', 'LIVE'): "the voice runtime's live streams: one set and one cap for every place"}
#: Routes that, inside a workspace too, are the deployment's ``admins`` group's: check 4 runs them for a caller in
#: that group, and every other caller is refused 403 there (below).
_DEPLOYMENT_ADMINS_ONLY = frozenset({('voice_session_routes.py', 'GET /projects/voice/usage')})

#: A delete's record: the deployment's audit partition holds every workspace delete's row, each naming its
#: workspace (shared/delete_audit.py ``delete_target``; test_a_delete_inside_a_names_a_in_its_audit_row below).
_AUDIT = {('AUDIT#delete', ''): "the deployment's audit partition: each workspace delete's row names its workspace"}
#: (8.00.00, G17) A person's Product tab reads and extracts of the day: one cap a person however many workspaces they
#: work in, each a count keyed by their sub alone (shared/product_sources.py ``person_counter_key``,
#: shared/product_proposals.py ``extract_counter_keys``), no workspace's data.
_PERSON_COUNTS = {('PRODUCTX#USER#', 'COUNT'): "a person's extracts today, one count across every place (G17)",
                  ('PRODUCTURL#USER#', 'COUNT'): "a person's link reads today, one count across every place (G17)",
                  ('PRODUCTFILE#USER#', 'COUNT'): "a person's file reads today, one count across every place (G17)"}
_SCORES = {'scores': {'{row_id}': {'impact': 4}}}
_SCORE_LITERALS = {'4': 'a score on the impact axis'}
#: The default setup saved as it is (each axis's words and weights), over a setup never saved (version 0).
_SETUP_LITERALS = {'0': 'the version of a setup never saved',
                   **{str(value): 'a word or weight of the default setup' for axis in axes_mod.DEFAULT_AXES
                      for value in axis.values()
                      if isinstance(value, str | int | float) and not isinstance(value, bool)}}
_ROLE = {'viewer': 'a role'}
_UPLOAD = {'filename': 'notes.md', 'content_type': 'text/markdown', 'size_bytes': 10}
_UPLOAD_LITERALS = {'notes.md': "the file's name", 'text/markdown': 'its type', '10': 'its size'}
_DECISION = {'title': 'Ship the importer', 'verdict': 'pursue', 'rationale': 'Most asked for this quarter'}
_DECISION_LITERALS = {'Ship the importer': "the decision's title", 'pursue': 'a verdict',
                      'Most asked for this quarter': 'its rationale'}
_GENERATE = {'doc_type': 'prd', 'title': 'Faster refunds', 'feature_idea': 'Refund in a day'}
_GENERATE_LITERALS = {'prd': 'a document type', 'Faster refunds': "the document's title",
                      'Refund in a day': 'its idea'}
_STEPS = {'steps': [STEP, {**STEP, 'title': 'Then pay'}], 'edit_id': 'save-1'}
_STEP_LITERALS = {**dict.fromkeys((*STEP.values(), 'Then pay'), 'a walkthrough step'), 'save-1': "the save's id"}
#: Why the card's task id is no one's: the card's own list, stored as sent (validated_tasks), never looked up.
_CARD_TASK = "the card's own task, stored as sent (its shape checked, never looked up): no one's row is read"
#: Why a start may hand an id on unread: its worker reads it in the place the payload names (A's: payload_names_a).
_TO_THE_WORKER = ("handed to the worker unread; the worker reads it in the payload's workspace, A's "
                  '(jobs/document_merger/test/test_merge_job_workspace.py)')
#: The worker a start hands its job to, carrying the request's place on as ``workspace_id`` (check 4).
_WORKER = {'ok_status': 202, 'payload_names_a': 'invoke'}
_MACHINE = {'payload_names_a': 'stepfunctions'}

#: The two-workspace cases with the seam on, by (file, "METHOD /path"): filled slice by slice (S1 to S3), each case
#: leaving ``CASES_TO_WRITE`` in the change that adds it. projects_handler.py's 73 (S1): 72 that act in the
#: header's workspace, and the retired whole-board save, which answers its 405 there (the middleware resolves first);
#: and the 50 routes of its nine routers (S2), but the three share reviewer routes, which are deployment-wide.
SWITCHED_CASES: dict[tuple[str, str], RouteCase] = {
    ('projects_handler.py', 'GET /projects'): _projects(no_ids="the caller's projects in the header's workspace"),
    ('projects_handler.py', 'POST /projects'): _projects(
        no_ids="a new project, in the header's workspace", body={'name': 'Mine'},
        literals={'Mine': "the new project's name"}),
    ('projects_handler.py', 'GET /projects/<project_id>'): _projects(_P),
    ('projects_handler.py', 'PUT /projects/<project_id>'): _projects(
        _P, body={'name': 'renamed'}, literals={'renamed': "the project's new name"}),
    ('projects_handler.py', 'DELETE /projects/<project_id>'): _projects(_P, outside_a=_AUDIT),
    ('projects_handler.py', 'PUT /projects/<project_id>/visibility'): _projects(
        _P, body={'visibility': 'public'}, literals={'public': 'a visibility'}),
    ('projects_handler.py', 'GET /projects/<project_id>/members'): _projects(_P),
    ('projects_handler.py', 'GET /projects/<project_id>/members/candidates'): _projects(
        _P, query={'q': 'fay'}, literals={'fay': "the start of every place's newcomer's name"}),
    ('projects_handler.py', 'POST /projects/<project_id>/owner'): _projects(_NEW_OWNER, body={'sub': '{new_owner}'}),
    ('projects_handler.py', 'POST /projects/<project_id>/members'): _projects(
        _NEW_MEMBER, body={'sub': '{new_member}', 'role': 'viewer'}, literals=_ROLE),
    ('projects_handler.py', 'PUT /projects/<project_id>/members/<member_sub>'): _projects(
        _MEMBER, body={'role': 'viewer'}, literals=_ROLE),
    ('projects_handler.py', 'DELETE /projects/<project_id>/members/<member_sub>'): _projects(_MEMBER),
    ('projects_handler.py', 'POST /projects/<project_id>/chat-context'): _projects(
        _DOCUMENT, body={'selected_document_ids': ['{document_id}']}),
    ('projects_handler.py', 'PUT /projects/<project_id>/personas/<persona_id>'): _projects(
        _PERSONA, body={'tagline': 'Edited'}, literals={'Edited': "the persona's new line"}),
    ('projects_handler.py', 'PUT /projects/<project_id>/personas/<persona_id>/protection'): _projects(
        _PERSONA, body={'protected': True}),
    ('projects_handler.py', 'POST /projects/<project_id>/personas/<persona_id>/notes'): _projects(
        _PERSONA, body={'text': 'A note'}, literals={'A note': "the note's text"}),
    ('projects_handler.py', 'DELETE /projects/<project_id>/personas/<persona_id>'): _projects(
        _PERSONA, outside_a=_AUDIT),
    ('projects_handler.py', 'POST /projects/<project_id>/documents'): _projects(
        _P, body={'title': 'New', 'content': 'x'}, literals={'New': "the document's title", 'x': 'its text'}),
    ('projects_handler.py', 'PUT /projects/<project_id>/documents/<document_id>'): _projects(
        _DOCUMENT, body={'content': 'edited'}, literals={'edited': "the document's new text"}),
    ('projects_handler.py', 'POST /projects/<project_id>/documents/<document_id>/quote-check'): _projects(
        _DOCUMENT, body={'content': 'checked'}, literals={'checked': "the text to check"}),
    ('projects_handler.py', 'POST /projects/<project_id>/documents/quote-check'): _projects(
        _P, body={'content': 'checked'}, literals={'checked': "the text to check"}),
    ('projects_handler.py', 'DELETE /projects/<project_id>/documents/<document_id>'): _projects(
        _DOCUMENT, outside_a=_AUDIT),
    ('projects_handler.py', 'GET /projects/<project_id>/documents/<document_id>/versions'): _projects(_PRFAQ),
    ('projects_handler.py', 'POST /projects/<project_id>/documents/<document_id>/versions/<version_id>/restore'):
        _projects(_RESTORE, body={}),
    ('projects_handler.py', 'POST /projects/<project_id>/documents/<document_id>/duplicate'): _projects(
        _DUPLICATE, body={'target_project_id': '{target_project_id}'}),
    ('projects_handler.py', 'GET /projects/prioritization'): _projects(no_ids="the header's workspace's board"),
    ('projects_handler.py', 'PUT /projects/prioritization'): _projects(
        no_ids='retired: inside a workspace it answers its 405 before it reads its body', ok_status=405,
        refusal='projects_handler.RETIRED_SCORES_PUT'),
    ('projects_handler.py', 'PATCH /projects/prioritization'): _projects(
        _ROW, body=_SCORES, literals=_SCORE_LITERALS),
    ('projects_handler.py', 'POST /projects/prioritization/rows'): _projects(_P, body={'project_id': '{project_id}'}),
    ('projects_handler.py', 'POST /projects/prioritization/rows/compose'): _projects(
        _PROJECT_PRD, body={'project_id': '{project_id}', 'document_ids': ['{prd_id}']}),
    ('projects_handler.py', 'PATCH /projects/prioritization/rows/<row_id>'): _projects(
        _ROW_PROJECT, body={'project_id': '{project_id}', 'document_ids': ['{prd_id}']}),
    ('projects_handler.py', 'PUT /projects/prioritization/rows/<row_id>/lineage-ack'): _projects(
        _ROW_PROJECT, body={'project_id': '{project_id}', 'document_ids': ['{prd_id}'], 'acknowledged': True}),
    ('projects_handler.py', 'DELETE /projects/prioritization/rows/<row_id>'): _projects(_ROW),
    ('projects_handler.py', 'GET /projects/prioritization/config'): _projects(
        no_ids="the header's workspace's setup"),
    ('projects_handler.py', 'PUT /projects/prioritization/config'): _projects(
        no_ids="the header's workspace's setup", body={'axes': axes_mod.default_axes(), 'base_version': 0},
        literals=_SETUP_LITERALS),
    ('projects_handler.py', 'GET /projects/<project_id>/jobs'): _projects(_P),
    ('projects_handler.py', 'GET /projects/<project_id>/jobs/<job_id>'): _projects(_JOB),
    ('projects_handler.py', 'DELETE /projects/<project_id>/jobs/<job_id>'): _projects(_JOB),
    ('projects_handler.py', 'GET /projects/<project_id>/product-context'): _projects(_P),
    ('projects_handler.py', 'PUT /projects/<project_id>/product-context'): _projects(
        _P, body={'one_liner': 'Bikes for towns'}, literals={'Bikes for towns': "the product's line"}),
    ('projects_handler.py', 'GET /projects/<project_id>/product-docs'): _projects(_P),
    ('projects_handler.py', 'POST /projects/<project_id>/product-docs/upload-url'): _projects(
        _P, body=_UPLOAD, literals=_UPLOAD_LITERALS),
    ('projects_handler.py', 'DELETE /projects/<project_id>/product-docs/<doc_id>'): _projects(
        _SOURCE, outside_a=_AUDIT),
    ('projects_handler.py', 'POST /projects/<project_id>/documents/suggest-brief'): _projects(_P, body={}, **_WORKER),
    ('projects_handler.py', 'POST /projects/<project_id>/prfaq-autofill'): _projects(_P, body={}, **_WORKER),
    ('projects_handler.py', 'POST /projects/<project_id>/research/suggest-questions'): _projects(
        _P, body={}, **_WORKER),
    ('projects_handler.py', 'POST /projects/<project_id>/documents/<document_id>/persona-review'): _projects(
        _PRFAQ, body={}, **_WORKER),
    ('projects_handler.py', 'POST /projects/<project_id>/documents/<document_id>/revise-from-comments'): _projects(
        _THREAD, body={'thread_ids': ['{thread_id}']}, **_WORKER),
    ('projects_handler.py', 'POST /projects/<project_id>/document'): _projects(
        _P, body=_GENERATE, literals=_GENERATE_LITERALS, **_MACHINE),
    ('projects_handler.py', 'POST /projects/<project_id>/product-report'): _projects(
        _P, body={}, payload_names_a='invoke'),
    ('projects_handler.py', 'POST /projects/<project_id>/decisions'): _projects(
        _P, body=_DECISION, literals=_DECISION_LITERALS),
    ('projects_handler.py', 'PUT /projects/<project_id>/decisions/<document_id>'): _projects(
        _DECISION_IDS, body={'verdict': 'reject'}, literals={'reject': 'a verdict'}),
    ('projects_handler.py', 'POST /projects/<project_id>/decisions/<document_id>/pursue'): _projects(
        _DECISION_IDS, body={}, ok_status=202, **_MACHINE),
    ('projects_handler.py', 'POST /projects/<project_id>/documents/merge'): _projects(
        _MERGE, body={'output_type': 'custom', 'title': 'Merged',
                      'selected_document_ids': ['{document_id}', '{prfaq_id}']},
        literals={'custom': 'a document type', 'Merged': "the merge's title"}, payload_names_a='invoke',
        forwarded_unchecked=dict.fromkeys(('document_id', 'prfaq_id'), _TO_THE_WORKER)),
    ('projects_handler.py', 'POST /projects/<project_id>/feedback-preview'): _projects(
        _P, body={'mode': 'exact', 'purpose': 'personas'},
        literals={'exact': "the preview's mode", 'personas': 'what it is for'}),
    ('projects_handler.py', 'POST /projects/<project_id>/personas/import'): _projects(
        _P, body={'input_type': 'text', 'content': 'Pat, a night-shift nurse who hates slow refunds'},
        literals={'text': 'the kind of input', 'Pat, a night-shift nurse who hates slow refunds': 'the pasted text'},
        payload_names_a='invoke'),
    ('projects_handler.py', 'POST /projects/<project_id>/personas/generate'): _projects(
        _P, body={'persona_count': 2}, literals={'2': 'how many personas'}, payload_names_a='invoke'),
    ('projects_handler.py', 'POST /projects/<project_id>/research'): _projects(
        _P, body={'question': 'Why do refunds take so long?'},
        literals={'Why do refunds take so long?': 'the question'}, **_MACHINE),
    ('projects_handler.py', 'POST /projects/<project_id>/personas/<persona_id>/regenerate-avatar'): _projects(
        _PERSONA, body={}, **_WORKER),
    ('projects_handler.py', 'GET /projects/<project_id>/prototypes/<document_id>/outline'): _projects(_PROTOTYPE),
    ('projects_handler.py', 'GET /projects/<project_id>/prototypes/<document_id>/walkthrough'): _projects(_PROTOTYPE),
    ('projects_handler.py', 'PUT /projects/<project_id>/prototypes/<document_id>/walkthrough'): _projects(
        _PROTOTYPE, body=_STEPS, literals=_STEP_LITERALS, ok_status=201),
    ('projects_handler.py', 'POST /projects/<project_id>/prototypes/<document_id>/walkthrough/draft'): _projects(
        _PROTOTYPE, body={}, **_WORKER),
    ('projects_handler.py', 'GET /projects/<project_id>/prototypes/<document_id>/pins'): _projects(_PROTOTYPE),
    ('projects_handler.py', 'GET /projects/<project_id>/prototypes/<document_id>/feedback'): _projects(_PROTOTYPE),
    ('projects_handler.py', 'POST /projects/<project_id>/prototypes/<document_id>/pins/<pin_id>/replies'): _projects(
        _PIN, body={'text': 'Thanks, we will look'}, literals={'Thanks, we will look': "the reply's text"}),
    ('projects_handler.py', 'POST /projects/<project_id>/prototypes/<document_id>/pins/<pin_id>/resolve'): _projects(
        _PIN, body={}),
    ('projects_handler.py', 'POST /projects/<project_id>/prototypes/<document_id>/pins/<pin_id>/reopen'): _projects(
        _RESOLVED_PIN, body={}),
    ('projects_handler.py', 'POST /projects/<project_id>/prototypes/<document_id>/pins/addressed'): _projects(
        {**_PIN, 'revision_id': attrgetter('prototype')},
        body={'pin_ids': ['{pin_id}'], 'revision_document_id': '{revision_id}'},
        forwarded_unchecked={'revision_id': "stored on A's pins as addressed_by and answered back as the string A "
                                            "sent (the feedback view, the assistant's tool, the export), never "
                                            "resolved to a document: no row of another place's is read"}),
    ('projects_handler.py', 'POST /projects/<project_id>/prototypes/<document_id>/pins/resolve'): _projects(
        _ADDRESSED_PIN, body={'pin_ids': ['{pin_id}']}),
    ('projects_handler.py', 'GET /projects/<project_id>/prototypes/<document_id>/drafts/<draft_id>'): _projects(_DRAFT),
    ('projects_handler.py', 'POST /projects/<project_id>/prototypes/<document_id>/drafts/<draft_id>/apply'): _projects(
        _DRAFT, body={}, ok_status=201),
    ('projects_handler.py', 'DELETE /projects/<project_id>/prototypes/<document_id>/drafts/<draft_id>'): _projects(
        _DRAFT),
    ('projects_handler.py', 'POST /projects/<project_id>/prototypes/<document_id>/drafts'): _projects(
        _PROTOTYPE, body={'instruction': 'Make the button blue'},
        literals={'Make the button blue': "the draft's instruction"}, payload_names_a='invoke'),
    ('projects_handler.py', 'POST /projects/<project_id>/build-prototype'): _projects(
        _P, body={}, payload_names_a='invoke'),
    # S2, shared/document_review_routes.py: a document's comment threads and its review share.
    ('document_review_routes.py', 'GET /projects/<project_id>/documents/<document_id>/comments'): _projects(_PRFAQ),
    ('document_review_routes.py', 'POST /projects/<project_id>/documents/<document_id>/comments'): _projects(
        _PRFAQ, body={'text': 'A new point'}, literals={'A new point': "the thread's text"}),
    ('document_review_routes.py', 'POST /projects/<project_id>/documents/<document_id>/comments/<comment_id>/replies'): _projects(
        _COMMENT, body={'text': 'Agreed'}, literals={'Agreed': "the reply's text"}),
    ('document_review_routes.py', 'POST /projects/<project_id>/documents/<document_id>/comments/<comment_id>/resolve'): _projects(_COMMENT, body={}),
    ('document_review_routes.py', 'POST /projects/<project_id>/documents/<document_id>/comments/<comment_id>/reopen'): _projects(_COMMENT, body={}),
    ('document_review_routes.py', 'POST /projects/<project_id>/documents/<document_id>/comments/addressed'): _projects(
        _THREAD, body={'thread_ids': ['{thread_id}']}),
    ('document_review_routes.py', 'DELETE /projects/<project_id>/documents/<document_id>/comments/<comment_id>'): _projects(_COMMENT, outside_a=_AUDIT),
    ('document_review_routes.py', 'GET /projects/<project_id>/documents/<document_id>/share'): _projects(_PRFAQ),
    ('document_review_routes.py', 'POST /projects/<project_id>/documents/<document_id>/share'): _projects(
        _PRFAQ, body={'expires_in_days': 30}, literals={'30': "the link's life in days"}),
    ('document_review_routes.py', 'DELETE /projects/<project_id>/documents/<document_id>/share'): _projects(_PRFAQ),
    # S2, shared/document_lineage_routes.py (8.00.00, G138): a document's lineage, the header's workspace's document and
    # its reviews (test_document_lineage_workspace.py holds what it answers).
    ('document_lineage_routes.py', 'GET /projects/<project_id>/documents/<document_id>/lineage'): _projects(_PRFAQ),
    # S2, shared/product_source_routes.py and product_proposal_routes.py: the Product tab's sources and proposals.
    ('product_source_routes.py', 'POST /projects/<project_id>/product-docs/<doc_id>/uploaded'): _projects(
        {**_P, 'doc_id': _child('src', 3)}, body={}, ok_status=202, payload_names_a='invoke', outside_a=_PERSON_COUNTS),
    ('product_source_routes.py', 'POST /projects/<project_id>/product-docs/<doc_id>/refresh'): _projects(
        {**_P, 'doc_id': _child('src', 2)}, body={}, ok_status=202, payload_names_a='invoke', outside_a=_PERSON_COUNTS),
    ('product_source_routes.py', 'POST /projects/<project_id>/product-docs/urls'): _projects(
        _P, body={'url': 'https://www.example.com/product'},
        literals={'https://www.example.com/product': "the page's address"}, ok_status=201,
        payload_names_a='invoke', outside_a=_PERSON_COUNTS),
    ('product_source_routes.py', 'POST /projects/<project_id>/product-docs/answers'): _projects(
        _P, body={'mode': 'typed', 'answers': [{'field': 'one_liner', 'question': 'In one line?', 'answer': 'Notes'}]},
        literals={'typed': 'how the answers came', 'one_liner': 'a field', 'In one line?': 'the question',
                  'Notes': 'the answer'}, ok_status=201),  # saved as a source read already: no worker
    ('product_proposal_routes.py', 'GET /projects/<project_id>/product-proposals/latest'): _projects(_P),
    ('product_proposal_routes.py', 'POST /projects/<project_id>/product-proposals/<proposal_id>/accept'): _projects(
        _PROPOSAL, body={'fields': {'one_liner': {'seen': ''}}}, literals={'': 'what the person saw: nothing'}),
    ('product_proposal_routes.py', 'POST /projects/<project_id>/product-proposals/<proposal_id>/dismiss'): _projects(_PROPOSAL, body={}),
    ('product_proposal_routes.py', 'POST /projects/<project_id>/product-extract'): _projects(
        _P, body={}, ok_status=202, payload_names_a='invoke', outside_a=_PERSON_COUNTS),
    # S2, shared/company_personas_routes.py: the place's company persona library.
    ('company_personas_routes.py', 'GET /company-personas'): _projects(no_ids="the header's workspace's library"),
    ('company_personas_routes.py', 'POST /company-personas/generate'): _projects(
        no_ids="a generation into the header's workspace's library", body={'persona_count': 2},
        literals={'2': 'how many personas'}, payload_names_a='invoke'),
    ('company_personas_routes.py', 'POST /company-personas/import'): _projects(
        no_ids="an import into the header's workspace's library",
        body={'input_type': 'text', 'content': 'Pat, a night-shift nurse who hates slow refunds'},
        literals={'text': 'the kind of input', 'Pat, a night-shift nurse who hates slow refunds': 'the pasted text'},
        payload_names_a='invoke'),
    ('company_personas_routes.py', 'GET /company-personas/jobs'): _projects(no_ids="the library's jobs"),
    ('company_personas_routes.py', 'GET /company-personas/jobs/<job_id>'): _projects(_LIBRARY_JOB),
    ('company_personas_routes.py', 'PUT /company-personas/<persona_id>'): _projects(
        _LIBRARY_PERSONA, body={'tagline': 'Edited'}, literals={'Edited': "the persona's new line"}),
    ('company_personas_routes.py', 'POST /company-personas/<persona_id>/notes'): _projects(
        _LIBRARY_PERSONA, body={'text': 'A note'}, literals={'A note': "the note's text"}),
    ('company_personas_routes.py', 'DELETE /company-personas/<persona_id>'): _projects(
        _LIBRARY_PERSONA, outside_a=_AUDIT),
    ('company_personas_routes.py', 'POST /company-personas/<persona_id>/regenerate-avatar'): _projects(
        _LIBRARY_PERSONA, body={}, **_WORKER),
    # S2, shared/persona_copy_routes.py: a persona between a project and its place's library.
    ('persona_copy_routes.py', 'GET /projects/<project_id>/personas/copy-sources'): _projects(_P),
    ('persona_copy_routes.py', 'POST /projects/<project_id>/personas/<persona_id>/promote'): _projects(
        _PERSONA, ok_status=201),
    ('persona_copy_routes.py', 'POST /projects/<project_id>/personas/copy'): _projects(
        {**_P, 'library_persona_id': _child('cp')},
        body={'source': {'scope': 'company'}, 'persona_ids': ['{library_persona_id}']},
        literals={'company': 'the source: the library'}, ok_status=201),
    # S2, shared/persona_grounding_routes.py: a persona's evidence, its freshness and its refresh.
    ('persona_grounding_routes.py', 'POST /projects/<project_id>/personas/evidence-pack'): _projects(
        {**_P, 'persona_id': _child('pe')}, body={'persona_ids': ['{persona_id}']}),
    ('persona_grounding_routes.py', 'GET /projects/<project_id>/personas/<persona_id>/evidence-freshness'): _projects(_PERSONA),
    ('persona_grounding_routes.py', 'POST /projects/<project_id>/personas/<persona_id>/evidence/refresh'): _projects(_PERSONA, body={}),
    # S2, shared/project_validation_routes.py: the Validate step (criteria, plan, synthetic run, report, the card).
    ('project_validation_routes.py', 'GET /projects/<project_id>/validation'): _projects(_P),
    ('project_validation_routes.py', 'POST /projects/<project_id>/validation/criteria'): _projects(
        _P, body={'replace': True}, ok_status=202, payload_names_a='invoke'),
    ('project_validation_routes.py', 'PUT /projects/<project_id>/validation/criteria'): _projects(
        _P, body={'criteria': [{'text': 'Paying takes two clicks', 'target': 4}]},
        literals={'Paying takes two clicks': 'a criterion', '4': 'its target'}),
    ('project_validation_routes.py', 'POST /projects/<project_id>/validation/plan'): _projects(
        _P, body={'mode': 'blank'}, literals={'blank': "the plan's start"}, ok_status=201),
    ('project_validation_routes.py', 'POST /projects/<project_id>/validation/synthetic'): _projects(
        _P, body={}, ok_status=202, payload_names_a='invoke'),
    ('project_validation_routes.py', 'POST /projects/<project_id>/validation/report'): _projects(
        _P, body={}, ok_status=202, payload_names_a='invoke'),
    ('project_validation_routes.py', 'PUT /projects/<project_id>/validation/form'): _projects(
        {**_P, 'task_id': attrgetter('task')},
        body={'tasks': [{'id': '{task_id}', 'text': 'Find the invoice'}], 'open': True, 'language': 'en'},
        literals={'Find the invoice': 'its text', 'en': "the card's language"},
        forwarded_unchecked={'task_id': _CARD_TASK}),
    # S2, shared/voice_session_routes.py: a voice session with a persona, or a product interview.
    ('voice_session_routes.py', 'GET /projects/<project_id>/personas/<persona_id>/voice-sessions'): _projects(_PERSONA),
    ('voice_session_routes.py', 'POST /projects/<project_id>/personas/<persona_id>/voice-sessions'): _projects(
        _PERSONA, body={'consent': True}, ok_status=201, outside_a=_VOICE_COUNTS, shared_rows=_VOICE_LIVE),
    ('voice_session_routes.py', 'GET /projects/<project_id>/personas/<persona_id>/voice-sessions/<session_id>'): _projects(_PERSONA_SESSION),
    ('voice_session_routes.py', 'POST /projects/<project_id>/personas/<persona_id>/voice-sessions/<session_id>/end'): _projects(
        _PERSONA_SESSION, body={}, ok_status=202, shared_rows=_VOICE_LIVE, payload_names_a='invoke'),
    ('voice_session_routes.py', 'GET /projects/<project_id>/product-interview/voice-sessions'): _projects(_P),
    ('voice_session_routes.py', 'POST /projects/<project_id>/product-interview/voice-sessions'): _projects(
        _P, body={'consent': True}, ok_status=201, outside_a=_VOICE_COUNTS, shared_rows=_VOICE_LIVE),
    ('voice_session_routes.py', 'GET /projects/<project_id>/product-interview/voice-sessions/<session_id>'): _projects(_PRODUCT_SESSION),
    ('voice_session_routes.py', 'POST /projects/<project_id>/product-interview/voice-sessions/<session_id>/end'): _projects(
        _PRODUCT_SESSION, body={}, ok_status=202, shared_rows=_VOICE_LIVE, payload_names_a='invoke'),
    # Resolves the workspace first, then answers the deployment's month in any workspace (one runtime, one bill):
    # its checks prove the header is honoured and nothing of B's is answered, not that the month is A's own (open
    # with voc-lead, whose GO put it among the deployment-wide routes).
    ('voice_session_routes.py', 'GET /projects/voice/usage'): _projects(
        no_ids="the deployment's month of voice, in any workspace"),
    # S3, settings_handler.py on the seam: the company and personal context, the design system, the email inbox.
    ('settings_handler.py', 'GET /settings/company-context'): _seam(no_ids="the header's workspace's company context"),
    ('settings_handler.py', 'PUT /settings/company-context'): _seam(
        no_ids="the header's workspace's company context", body={'vision': 'Grow', 'objectives': [{'title': 'Ship'}]},
        literals={'Grow': 'the vision the admin wrote', 'Ship': 'an objective the admin wrote'}, **_ADMINS),
    ('settings_handler.py', 'GET /settings/my-context'): _seam(no_ids="the caller's own context in the workspace"),
    ('settings_handler.py', 'PUT /settings/my-context'): _seam(
        no_ids="the caller's own context in the workspace", body={'objectives': [{'title': 'Mine'}]},
        literals={'Mine': 'an objective the caller wrote'}),
    ('settings_handler.py', 'GET /settings/design-system'): _seam(no_ids="the header's workspace's design system"),
    ('settings_handler.py', 'PUT /settings/design-system'): _seam(
        no_ids="the header's workspace's design system", body={'guidelines': 'Plain words'},
        literals={'Plain words': 'the guidelines the admin wrote'}, **_ADMINS),
    ('settings_handler.py', 'PUT /settings/design-system/integrations'): _seam(
        no_ids="the header's workspace's design tools' tokens", body={'figma_token': 'figd_new'},
        literals={'figd_new': 'a token the admin pasted'}, **_ADMINS),
    ('settings_handler.py', 'POST /settings/design-system/logo'): _seam(
        no_ids="an upload into the header's workspace's design folder",
        body={'content_type': 'image/png', 'size_bytes': 100},
        literals={'image/png': "the file's type", '100': "the file's size"}, ok_status=201, **_ADMINS),
    ('settings_handler.py', 'POST /settings/design-system/references'): _seam(
        no_ids="a new reference of the header's workspace",
        body={'kind': 'figma', 'title': 'New board', 'url': 'https://www.figma.com/file/new/board'},
        literals={'figma': "the reference's kind", 'New board': 'its title', 'https://www.figma.com/file/new/board':
                  'the address the admin pasted'}, ok_status=201, payload_names_a='invoke', **_ADMINS),
    ('settings_handler.py', 'POST /settings/design-system/references/<ref_id>/refresh'): _seam(
        _REFERENCE, ok_status=202, payload_names_a='invoke', **_ADMINS),
    ('settings_handler.py', 'DELETE /settings/design-system/references/<ref_id>'): _seam(_REFERENCE, **_ADMINS),
    ('settings_handler.py', 'POST /settings/design-system/references/<ref_id>/apply'): _seam(_REFERENCE, **_ADMINS),
    ('settings_handler.py', 'POST /settings/design-system/references/<ref_id>/logo'): _seam(_REFERENCE, **_ADMINS),
    ('settings_handler.py', 'GET /settings/email-inbox'): _seam(no_ids="the header's workspace's inbox", **_ADMINS),
    ('settings_handler.py', 'PUT /settings/email-inbox'): _seam(
        no_ids="the header's workspace's inbox", body=_CAPS,
        literals={'40': 'a daily cap', '4': "a sender's daily cap", '90': 'the daily model calls'}, **_ADMINS),
    ('settings_handler.py', 'POST /settings/email-inbox/feedback-type-dimension'): _seam(
        no_ids="the header's workspace's dimensions", **_ADMINS),
    # S3, ballots_handler.py: the room votes' facilitator routes (the public ones are routed by VOTE#: by design).
    ('ballots_handler.py', 'POST /voting-sessions'): _seam(
        _FREE_ROW, body={'row_id': '{row_id}', 'row_title': 'Vote now'}, literals={'Vote now': "the vote's title"}),
    ('ballots_handler.py', 'GET /voting-sessions'): _seam(_VOTED_ROW, query={'row_id': '{row_id}'}),
    ('ballots_handler.py', 'GET /voting-sessions/<session_id>'): _seam(_VOTE),
    ('ballots_handler.py', 'POST /voting-sessions/<session_id>/close'): _seam(_VOTE),
    # S3, the engineering agents' settings and setup (agents_handler.py, agents_engineering_setup_routes.py).
    ('agents_handler.py', 'GET /agents/engineering/settings'): _seam(
        no_ids="the header's workspace's hard cap", **_ADMINS),
    ('agents_handler.py', 'PUT /agents/engineering/settings'): _seam(
        no_ids="the header's workspace's hard cap", body={'hard_cap': True}, **_ADMINS),
    ('agents_engineering_setup_routes.py', 'GET /agents/engineering/setup'): _seam(
        no_ids="the header's workspace's setup guide", **_ADMINS),
    ('agents_engineering_setup_routes.py', 'PUT /agents/engineering/setup'): _seam(
        no_ids="the header's workspace's setup guide", body={'revision': SETUP_REVISION, 'intro': 'skipped'},
        literals={'skipped': "the guide's intro", str(SETUP_REVISION): 'the revision the guide read'}, **_ADMINS),
}
#: Why a research run may hand its selections on unread: the state machine reads them in the payload's workspace.
_TO_RESEARCH = ("handed to the research state machine unread; it reads them in the input's workspace, A's "
                '(research/test/test_research_workspace.py)')
_TO_THE_GENERATOR = ("kept in the job's config unread; the generator picks them among its own project's rows, in "
                     "the job's workspace (jobs/document_generator/test/test_document_jobs_workspace.py)")

#: More requests of switched routes, each sending ids its case does not (the optional ones a route reads: a batch of
#: projects, a build's sources, a run's selections): the same id checks (2, the one-id check, 4 and 5), by (file,
#: route, what it adds). ``test_every_id_field_the_projects_api_reads_is_sent_by_a_case`` keeps the list whole.
SWITCHED_VARIANTS: dict[tuple[str, str, str], RouteCase] = {
    ('settings_handler.py', 'PUT /settings/design-system', 'logo'): _seam(
        {'logo_id': lambda place: LOGO[place.side]}, body={'logo_id': '{logo_id}'}, refused_status=400, **_ADMINS),
    # The batch reads answer 200 with what they found: another place's project, as an unknown one, is left out.
    ('projects_handler.py', 'GET /projects', 'ids'): _projects(_P, query={'ids': '{project_id}'}, refused_status=200),
    ('projects_handler.py', 'POST /projects/prioritization/rows', 'project_ids'): _projects(
        _P, body={'project_ids': ['{project_id}']}, refused_status=200,
        echoes_its_ids="the batch names each project id it was sent in its errors: a 404 each, B's as an unknown "
                       "one's"),
    ('projects_handler.py', 'POST /projects/<project_id>/build-prototype', 'sources'): _projects(
        {**_P, 'prd_id': _child('prd'), 'prfaq_id': _child('pr')},
        body={'source_prd_id': '{prd_id}', 'source_prfaq_id': '{prfaq_id}'}, payload_names_a='invoke'),
    ('projects_handler.py', 'POST /projects/<project_id>/build-prototype', 'base_prototype_id'): _projects(
        {**_P, 'base_id': attrgetter('prototype')}, body={'base_prototype_id': '{base_id}'},
        payload_names_a='invoke'),
    ('projects_handler.py', 'POST /projects/<project_id>/build-prototype', 'grounding'): _projects(
        {**_P, 'research_id': _child('res'), 'doc_id': _child('src')},
        body={'use_research': True, 'selected_research_ids': ['{research_id}'],
              'selected_product_doc_ids': ['{doc_id}']}, payload_names_a='invoke'),
    ('projects_handler.py', 'POST /projects/<project_id>/feedback-preview', 'estimate'): _projects(
        _P, body={'mode': 'estimate', 'purpose': 'personas'},
        literals={'estimate': "the preview's mode", 'personas': 'what it is for'}),
    ('project_validation_routes.py', 'POST /projects/<project_id>/validation/plan', 'ai'): _projects(
        _P, body={'mode': 'ai'}, literals={'ai': "the plan's start: the model's draft"}, ok_status=202,
        payload_names_a='invoke'),
    ('project_validation_routes.py', 'POST /projects/<project_id>/validation/criteria', 'prd'): _projects(
        _PROJECT_PRD, body={'replace': True, 'prd_document_id': '{prd_id}'}, ok_status=202, payload_names_a='invoke'),
    ('project_validation_routes.py', 'PUT /projects/<project_id>/validation/form', 'prototype'): _projects(
        {**_P, 'prototype_id': attrgetter('prototype'), 'task_id': attrgetter('task')},
        body={'tasks': [{'id': '{task_id}', 'text': 'Find the invoice'}], 'open': True, 'language': 'en',
              'prototype_document_id': '{prototype_id}'},
        literals={'Find the invoice': 'its text', 'en': "the card's language"},
        forwarded_unchecked={'task_id': _CARD_TASK}),
    ('product_source_routes.py', 'POST /projects/<project_id>/product-docs/answers', 'proposal'): _projects(
        _PROPOSAL, body={'proposal_id': '{proposal_id}', 'mode': 'typed',
                         'answers': [{'field': 'one_liner', 'question': 'In one line?', 'answer': 'Notes'}]},
        literals={'typed': 'how the answers came', 'one_liner': 'a field', 'In one line?': 'the question',
                  'Notes': 'the answer'}, ok_status=201,
        forwarded_unchecked={'proposal_id': "stored on the new source as the proposal it answers, never read"}),
    ('persona_copy_routes.py', 'POST /projects/<project_id>/personas/copy', 'project'): _projects(
        {**_P, 'source_project_id': attrgetter('second'), 'persona_id': _child('pe', 2)},
        body={'source': {'scope': 'project', 'project_id': '{source_project_id}'}, 'persona_ids': ['{persona_id}']},
        literals={'project': 'the source: one of the place\'s projects'}, ok_status=201),
    ('project_validation_routes.py', 'POST /projects/<project_id>/validation/synthetic', 'personas'): _projects(
        {**_P, 'persona_id': _child('pe')}, body={'persona_ids': ['{persona_id}']}, ok_status=202,
        payload_names_a='invoke'),
    ('projects_handler.py', 'POST /projects/<project_id>/research', 'selections'): _projects(
        {**_P, 'persona_id': _child('pe'), 'document_id': _child('d')},
        body={'question': 'Why do refunds take so long?', 'selected_persona_ids': ['{persona_id}'],
              'selected_document_ids': ['{document_id}']},
        literals={'Why do refunds take so long?': 'the question'}, payload_names_a='stepfunctions',
        forwarded_unchecked=dict.fromkeys(('persona_id', 'document_id'), _TO_RESEARCH)),
    ('projects_handler.py', 'POST /projects/<project_id>/document', 'selections'): _projects(
        {**_P, 'persona_id': _child('pe'), 'document_id': _child('d')},
        body={**_GENERATE, 'selected_persona_ids': ['{persona_id}'], 'selected_document_ids': ['{document_id}']},
        literals=_GENERATE_LITERALS, payload_names_a='stepfunctions',
        forwarded_unchecked=dict.fromkeys(('persona_id', 'document_id'), _TO_THE_GENERATOR)),
    ('projects_handler.py', 'POST /projects/<project_id>/documents/<document_id>/persona-review', 'persona_ids'):
        _projects({**_PRFAQ, 'persona_id': _child('pe')}, body={'persona_ids': ['{persona_id}']}, **_WORKER),
}
#: The id fields projects_handler.py reads off a request (``body.get``, ``params.get``) that no case sends, each
#: with why.
ID_FIELDS_NOT_SENT = {
    'edit_id': "an idempotency token the caller mints for its own save, no place's id",
    'revise_job_id': ("read only in the request's own project and workspace (_project_job_row, keyed by the "
                      "request's scope), and anything but this project's Revise from comments pass of the caller's is "
                      "refused 400 revise_refused whoever's it is; the world seeds no such pass to send"),
}


#: The gaps the proof found and left open, each with what it is and where it goes: held by a test, so a route here
#: stays named until its gap is closed (and the entry goes with it).
OPEN_GAPS: dict[tuple[str, str], str] = {}   # (the voice evidence outside A: closed by 7.587.00)


#: The switch-on worlds, by file.
#: The projects API and the nine routers its middleware resolves for (S1, S2).
PROJECTS_FILES = ('projects_handler.py', 'document_review_routes.py', 'document_lineage_routes.py',
                  'product_source_routes.py',
                  'product_proposal_routes.py', 'company_personas_routes.py', 'persona_copy_routes.py',
                  'persona_grounding_routes.py', 'project_validation_routes.py', 'voice_session_routes.py')
SWITCHED_WORLDS: dict[str, Callable[[Any], Any]] = {**dict.fromkeys(PROJECTS_FILES, projects_world), **S3_WORLDS}

#: A handler that includes routers, and its rule for the paths that resolve their own scope (not its middleware's).
INCLUDING_HANDLERS = {'projects_handler.py': '_resolves_its_own_scope'}


def test_projects_resolve_true_in_the_env_turns_the_seam_on_and_its_other_spellings_do_not():
    """``PROJECTS_RESOLVE=true``, what ``-c workspacesNative=true`` sets on every Lambda
    (lib/utils/workspaces-native.ts, held by its own CDK test), turns ``RESOLVE`` on when the module loads (the
    projects world patches the same flag); another spelling or no value leaves it off."""
    from shared import project_request_scope

    spec = importlib.util.find_spec('shared.project_request_scope')
    assert spec is not None
    assert spec.loader is not None
    for env, on in (({'PROJECTS_RESOLVE': 'true'}, True), ({'PROJECTS_RESOLVE': 'True'}, False),
                    ({'PROJECTS_RESOLVE': '1'}, False), ({}, False)):
        with patch.dict('os.environ', env, clear=True):
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
        assert module.RESOLVE is on, env
    assert project_request_scope.resolve_switch({'PROJECTS_RESOLVE': 'true'}) is True


def _included_routers(handler: str) -> list[str]:
    """The router files ``handler`` includes (``app.include_router(<module>.app)`` at its top level), by file name."""
    tree = ast.parse((API_DIR / handler).read_text(encoding='utf-8'))
    found = []
    for stmt in tree.body:
        call = stmt.value if isinstance(stmt, ast.Expr) else None
        if (isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute) and call.func.attr == 'include_router'
                and call.args and isinstance(call.args[0], ast.Attribute) and isinstance(call.args[0].value, ast.Name)):
            found.append(f'{call.args[0].value.id}.py')
    return found


def _reaching(*, without: tuple[str, str] | None = None) -> frozenset[tuple[str, str]]:
    """The scan with the seam followed (``without``: one entry of cross_workspace_closure.py ``REFUSALS_ONLY`` or
    ``SCOPED_ONLY`` followed after all)."""
    with patch.dict(closure.SEAMS_OFF, {}, clear=True), patch.dict(closure.REFUSALS_ONLY), \
            patch.dict(closure.SCOPED_ONLY):
        if without is not None:
            (closure.REFUSALS_ONLY if without in closure.REFUSALS_ONLY else closure.SCOPED_ONLY).pop(without)
        return frozenset(closure.routes_reaching_the_resolver(API_DIR.parent, INSTANCE_RESOLVER_FILES))


@cache
def resolving_with_the_seam_on() -> frozenset[tuple[str, str]]:
    """Every route that resolves the workspace first with the seam on and is not workspace-scoped today: the
    cross-module scan with the seam followed (``_reaching``; cross_workspace_closure.py's ``SCOPED_ONLY`` not
    followed: reached only once a setting no native deployment has is set), plus the routes of each router an
    including handler takes under its resolving middleware (but its own-scope paths)."""
    reaching = _reaching()
    routes = set(inventory())
    taken = set()
    for handler, own_scope in INCLUDING_HANDLERS.items():
        own = getattr(importlib.import_module(handler.removesuffix('.py')), own_scope)
        handler_routes = {key for key in routes if key[0] == handler}
        if not handler_routes or not handler_routes <= reaching:
            continue  # its middleware does not resolve for every route: no router takes it
        for router in _included_routers(handler):
            assert (SHARED_DIR / router).exists(), f'{handler} includes {router}, which is not in shared/'
            taken |= {key for key in routes if key[0] == router and not own(key[1].split(' ', 1)[1])}
    return frozenset((reaching | taken) - WORKSPACE_SCOPED)


def test_the_projects_api_refuses_no_route_by_name_in_a_workspace():
    """Every included router's route counts as switched because the middleware threads it; one it refuses
    ``not_per_workspace_yet`` (``NOT_YET``) would be miscounted, so it must be empty, or this read must leave it out."""
    import projects_handler

    assert projects_handler.NOT_YET == {}


def _tables() -> dict[str, set[tuple[str, str]]]:
    """The switch-on tables of the routes behind the switch (``BY_DESIGN_SWITCHED`` is not one: it holds by-design
    routes, below)."""
    return {'SWITCHED_CASES': set(SWITCHED_CASES) | set(ENGINEERING_CASES), 'CASES_TO_WRITE': set(CASES_TO_WRITE),
            'NOT_YET_SWITCHED': set(NOT_YET_SWITCHED), 'NOT_BUILT': set(NOT_BUILT)}


def test_every_pending_route_is_in_exactly_one_switch_on_table_and_every_entry_is_pending():
    named: dict[tuple[str, str], list[str]] = {key: [] for key in pending()}
    for table, keys in _tables().items():
        for key in keys:
            named.setdefault(key, []).append(table)
    wrong = {key: tables for key, tables in named.items() if len(tables) != 1}
    assert not wrong, ('Route(s) not in exactly one switch-on table (cross_workspace_switch_on_tables.py): '
                       + ', '.join(f'{f} {r} ({t or "none"})' for (f, r), t in sorted(wrong.items())))
    stale = sorted(key for keys in _tables().values() for key in keys if key not in pending())
    assert stale == [], f'In a switch-on table but not pending (gone, renamed or workspace-scoped now): {stale}'


def test_every_seam_on_check_of_a_by_design_route_names_a_by_design_route():
    """``BY_DESIGN_SWITCHED`` holds the by-design routes (test_cross_workspace_routes.py ``BY_DESIGN``) whose no-leak
    check also runs with the switch on (test_cross_workspace_switch_on_reasons.py): each is a route by design there,
    never one behind the switch."""
    assert sorted(set(BY_DESIGN_SWITCHED) - set(BY_DESIGN)) == []
    assert sorted(set(BY_DESIGN_SWITCHED) & pending()) == []


def test_the_routes_that_resolve_with_the_seam_on_are_exactly_the_switched_ones():
    switched = set(SWITCHED_CASES) | set(ENGINEERING_CASES) | set(CASES_TO_WRITE)
    resolving = set(resolving_with_the_seam_on())
    assert sorted(resolving - switched) == [], 'These resolve with the seam on: give each its case (or CASES_TO_WRITE)'
    assert sorted(switched - resolving) == [], 'These are switched but do not resolve the workspace with the seam on'


def test_every_other_switch_on_entry_names_a_reason_and_each_not_built_one_its_slice():
    for table in (NOT_YET_SWITCHED, BY_DESIGN_SWITCHED, NOT_BUILT):
        assert all(isinstance(reason, str) and len(reason) > 20 for reason in table.values())
    assert [key for key, reason in NOT_BUILT.items() if not re.search(r'\([^)]*\w[^)]*\)', reason)] == []
    assert set(CASES_TO_WRITE.values()) <= {'S1', 'S2', 'S3', 'W4'}
    # (W4, 8.00.00: the engineering routes share agents_handler.py with the general agents' written cases)
    assert {key[0] for key, written in CASES_TO_WRITE.items() if written != 'W4'} & {
        file for file, _ in SWITCHED_CASES} == set(), 'a file is either written (every route in SWITCHED_CASES) or still to write'


def test_every_switched_case_names_every_id_its_request_carries():
    every = {**SWITCHED_CASES,
             **{(file, f'{route} [{label}]'): case for (file, route, label), case in SWITCHED_VARIANTS.items()}}
    assert {route: problems for (_, route), case in every.items()
            if (problems := case_problems(route.split(' [')[0], case))} == {}
    assert {(file, route) for file, route, _ in SWITCHED_VARIANTS} <= set(SWITCHED_CASES)


def _sent_fields(value: Any) -> set[str]:
    """Every key of a case's body or query, at any depth."""
    if isinstance(value, dict):
        return {*value, *(field for item in value.values() for field in _sent_fields(item))}
    if isinstance(value, list):
        return {field for item in value for field in _sent_fields(item)}
    return set()


def test_every_id_field_the_projects_api_reads_is_sent_by_a_case():
    """Each id field projects_handler.py and its nine routers read off a request as ``body.get('…')``,
    ``params.get('…')``, ``raw.get('…')`` (a body's nested map) or ``json_object_body(app).get('…')`` (a name ending
    ``_id``, ``_ids`` or ``ids``) is sent by a case or a variant, so its id from B and from the deployment
    is tried; or it is named, with why, in ID_FIELDS_NOT_SENT. Not seen: a field read another way (a subscript,
    another name), or by the modules those call (persona-review's and revise's, say, which their cases send)."""
    source = '\n'.join(path.read_text(encoding='utf-8') for path in (
        API_DIR / 'projects_handler.py', *(SHARED_DIR / name for name in PROJECTS_FILES if name != 'projects_handler.py')))
    read = set(re.findall(r"\b(?:body|params|raw|json_object_body\(app\))\.get\('([a-z_]*(?:_id|_ids|ids))'",
                          source))
    sent = {field for case in (*SWITCHED_CASES.values(), *SWITCHED_VARIANTS.values())
            for field in _sent_fields(case.body) | _sent_fields(case.query)}
    assert sorted(read - sent - set(ID_FIELDS_NOT_SENT)) == []
    assert sorted(set(ID_FIELDS_NOT_SENT) - read) == [], 'ID_FIELDS_NOT_SENT names a field the API no longer reads'


# ── The generated checks, with the seam on ───────────────────────────────────

_SWITCHED = sorted(SWITCHED_CASES)
_SWITCHED_WITH_IDS = sorted(key for key, case in SWITCHED_CASES.items() if case.ids)
#: Each id of a case that carries more than one, by itself from B or from the deployment, the rest A's.
_ONE_ID = sorted((file, route, name, source) for (file, route), case in SWITCHED_CASES.items()
                 if len(case.ids.get('A', {})) > 1 for name in case.ids['A'] for source in ('B', 'deployment'))
#: A's editor on A's project (the project-member path a workspace admin skips), and a member of A and B both (the
#: admin of each: header A with B's ids must still be refused, never allowed by its membership in B).
EDITOR = {'sub': 'sub-edi', 'cognito:username': 'edi', 'cognito:groups': 'users'}
IN_BOTH = {'sub': BOTH, 'cognito:username': BOTH.removeprefix('sub-'), 'cognito:groups': 'users'}
_CALLERS = pytest.mark.parametrize('caller', [ADA, ADA_MEMBER_ONLY, EDITOR],
                                   ids=['deployment-admin', 'member', 'editor'])
#: Check 1 names B in the header: a member of B there is no outsider, so the member of both is for checks 2 and 3.
_CALLERS_A = pytest.mark.parametrize('caller', [ADA, ADA_MEMBER_ONLY, EDITOR, IN_BOTH],
                                     ids=['deployment-admin', 'member', 'editor', 'in-both'])
#: A's admins, who may act on every route here in A (the one-id check asks A's own id to work; check 4 its answer),
#: but voice usage, the deployment admins' alone.
_CALLERS_ONE = pytest.mark.parametrize('caller', [ADA, ADA_MEMBER_ONLY, IN_BOTH],
                                       ids=['deployment-admin', 'member', 'in-both'])


@_CALLERS
@pytest.mark.parametrize(('file', 'route'), _SWITCHED)
def test_with_the_seam_on_a_member_of_a_naming_b_gets_the_one_404_and_changes_nothing(file, route, caller,
                                                                                      lambda_context):
    with SWITCHED_WORLDS[file](lambda_context) as world:
        check_other_workspace_header(world, SWITCHED_CASES[(file, route)], route, caller)


def check_after_working_in_a(world: World, case: RouteCase, route: str, caller: dict) -> None:
    """Check 1 with the caches warm: the same caller's request inside A first (resolved there: any answer but a 5xx or
    the one 404, an editor's 403 on an admin's route too), then naming B (a membership or scope cache keyed without
    the workspace would answer B from A's entry)."""
    status, body = _send(world, case, route, ws=WS_A, ids=case.ids.get('A', {}), caller=caller)
    assert status < 500, f'{route} inside A, before naming B: {status} {body}'
    assert (status, body) != (404, {'success': False, 'error': NOT_FOUND}), f'{route}: the caller is not in A'
    check_other_workspace_header(world, case, route, caller)


@_CALLERS
@pytest.mark.parametrize(('file', 'route'), _SWITCHED)
def test_with_the_seam_on_naming_b_after_working_in_a_still_gets_the_one_404(file, route, caller, lambda_context):
    with SWITCHED_WORLDS[file](lambda_context) as world:
        check_after_working_in_a(world, SWITCHED_CASES[(file, route)], route, caller)


@_CALLERS_A
@pytest.mark.parametrize(('file', 'route'), _SWITCHED_WITH_IDS)
def test_with_the_seam_on_a_member_of_a_is_refused_the_ids_of_b_exactly_as_unknown_ones(file, route, caller,
                                                                                        lambda_context):
    with SWITCHED_WORLDS[file](lambda_context) as world:
        check_other_workspace_ids(world, _refusal_for(world, SWITCHED_CASES[(file, route)], route, caller), route,
                                  caller)


@_CALLERS_ONE
@pytest.mark.parametrize(('file', 'route', 'name', 'source'), _ONE_ID)
def test_with_the_seam_on_one_id_of_another_place_inside_a_is_an_unknown_one(file, route, name, source, caller,
                                                                            lambda_context):
    """A's own ids but one, B's or the deployment's (A's document into B's project, B's member onto A's project, A's
    row onto the deployment's project): exactly as if that id existed nowhere."""
    _one_id_from(SWITCHED_CASES[(file, route)], file, route, name, source, caller, lambda_context)


def _one_id_from(case: RouteCase, file: str, route: str, name: str, source: str, caller: dict,
                 lambda_context: Any) -> None:
    """The one-id check of a case or a variant: A's own ids but ``name``, B's or the deployment's (``source``)."""
    ids = case.ids['B'] if source == 'B' else case.deployment_ids
    assert ids is not None
    check_one_id_from(partial(SWITCHED_WORLDS[file], lambda_context), case, route, name, ids, caller)


@_CALLERS_A
@pytest.mark.parametrize(('file', 'route'), _SWITCHED)
def test_with_the_seam_on_a_request_without_the_header_is_refused(file, route, caller, lambda_context):
    with SWITCHED_WORLDS[file](lambda_context) as world:
        check_missing_header(world, SWITCHED_CASES[(file, route)], route, caller)


#: Check 4's (file, route, caller): the deployment admins' route for the deployment admin alone (everyone else is
#: refused it: test_a_deployment_admins_route_refuses_everyone_else_inside_a).
_INSIDE_A = [pytest.param(file, route, caller, id=f'{file}-{route}-{name}') for file, route in _SWITCHED
             for caller, name in ((ADA, 'deployment-admin'), (ADA_MEMBER_ONLY, 'member'), (IN_BOTH, 'in-both'))
             if caller is ADA or (file, route) not in _DEPLOYMENT_ADMINS_ONLY]


@pytest.mark.parametrize(('file', 'route', 'caller'), _INSIDE_A)
def test_with_the_seam_on_the_same_request_inside_a_works_and_holds_nothing_of_b(file, route, caller, lambda_context):
    with SWITCHED_WORLDS[file](lambda_context) as world:
        check_inside_a(world, SWITCHED_CASES[(file, route)], route, caller)


@pytest.mark.parametrize('caller', [ADA_MEMBER_ONLY, IN_BOTH, EDITOR], ids=['member', 'in-both', 'editor'])
@pytest.mark.parametrize(('file', 'route'), sorted(_DEPLOYMENT_ADMINS_ONLY))
def test_a_deployment_admins_route_refuses_everyone_else_inside_a(file, route, caller, lambda_context):
    """Voice usage is the deployment's admins' alone, in a workspace too: anyone else, A's admin included, is refused
    403, changing nothing and answering nothing of anyone's."""
    case = SWITCHED_CASES[(file, route)]
    with SWITCHED_WORLDS[file](lambda_context) as world:
        status, body = _refused(world, case, route, ws=WS_A, ids={}, caller=caller)
    assert (status, body) == (403, {'success': False, 'error': 'Admin access required'}), body


#: The read in B that warms the member of both's caches, for a world the projects API does not serve (S3's with ids:
#: the settings and the votes; the engineering routes carry none): a read of B's own rows there (the projects API's
#: worlds read B's project).
_WARM_IN_B = {'ballots_handler.py': ('ballots_handler.py', 'GET /voting-sessions/<session_id>'),
              'settings_handler.py': ('settings_handler.py', 'GET /settings/company-context')}


@pytest.mark.parametrize(('file', 'route'), _SWITCHED_WITH_IDS)
def test_with_the_seam_on_the_member_of_both_is_refused_b_s_ids_after_working_in_b(file, route, lambda_context):
    """The member of both reads B's project in B first (S3's worlds: a read of B's own rows, ``_WARM_IN_B``; the
    caches hold B's membership and what it read, and the read changes nothing, so B's rows stand), then names B's ids
    in A: still refused exactly as unknown ones, never
    allowed by what the cache holds."""
    case = SWITCHED_CASES[(file, route)]
    warm_file, warm_route = _WARM_IN_B.get(file, ('projects_handler.py', 'GET /projects/<project_id>'))
    warm = SWITCHED_CASES[(warm_file, warm_route)]
    with SWITCHED_WORLDS[file](lambda_context) as world:
        status, body = _send(world, warm, warm_route, ws=WS_B, ids=warm.ids.get('B', {}), caller=IN_BOTH)
        assert status == 200, f"{warm_route} inside B, as the member of both: {status} {body}"
        check_other_workspace_ids(world, case, route, IN_BOTH)


@pytest.mark.parametrize(('file', 'route'), _SWITCHED_WITH_IDS)
def test_with_the_seam_on_the_member_of_both_may_act_on_b_s_ids_inside_b(file, route, lambda_context):
    """The control of the member of both's refusals inside A: inside B, B's admin too, B's ids work for them, so the
    refusal in A is the header's, not a want of rights in B."""
    with SWITCHED_WORLDS[file](lambda_context) as world:
        check_b_ids_inside_b(world, SWITCHED_CASES[(file, route)], route, IN_BOTH)


@pytest.mark.parametrize(('file', 'route', 'rows'), [
    ('projects_handler.py', 'GET /projects', 'projects'), ('projects_handler.py', 'GET /projects/prioritization', 'rows'),
    ('company_personas_routes.py', 'GET /company-personas', 'personas'),
    ('company_personas_routes.py', 'GET /company-personas/jobs', 'jobs'),
    ('persona_copy_routes.py', 'GET /projects/<project_id>/personas/copy-sources', 'company'),
    ('product_proposal_routes.py', 'GET /projects/<project_id>/product-proposals/latest', 'proposal'),
    ('document_review_routes.py', 'GET /projects/<project_id>/documents/<document_id>/share', 'share'),
    ('settings_handler.py', 'GET /settings/company-context', 'objectives'),
    ('settings_handler.py', 'GET /settings/my-context', 'objectives'),
    ('settings_handler.py', 'GET /settings/design-system', 'references'),
    ('settings_handler.py', 'GET /settings/email-inbox', 'address'),
    ('settings_handler.py', 'POST /settings/design-system/references/<ref_id>/apply', 'draft'),
    ('settings_handler.py', 'POST /settings/email-inbox/feedback-type-dimension', 'dimensions'),
    ('ballots_handler.py', 'GET /voting-sessions', 'session'),
    ('ballots_handler.py', 'GET /voting-sessions/<session_id>', 'session'),
    ('agents_handler.py', 'GET /agents/engineering/settings', 'updated_by'),
    ('agents_engineering_setup_routes.py', 'GET /agents/engineering/setup', 'updated_by'),
])
def test_with_the_seam_on_a_read_answers_a_s_own_rows(file, route, rows, lambda_context):
    """A read answers A's own rows (the field of its answer that holds them, ``rows``, is not empty and holds A's
    word), so its "nothing of B's" is not the emptiness of a resolver that found no place."""
    case = SWITCHED_CASES[(file, route)]
    with SWITCHED_WORLDS[file](lambda_context) as world:
        status, body = _send(world, case, route, ws=WS_A, ids=case.ids.get('A', {}), caller=ADA)
    assert status == 200, body
    held = body[rows]
    assert held, f'{route} inside A answered no row: {body}'
    assert PLACES['A'].word in str(held), f"{route} inside A answered none of A's rows: {body}"


def test_with_the_seam_on_the_feedback_preview_counts_a_s_reviews_alone(lambda_context):
    """A number shows no word: the preview's count inside A is A's one review, never A's with B's or the
    deployment's (each place holds one)."""
    route = 'POST /projects/<project_id>/feedback-preview'
    case = SWITCHED_CASES[('projects_handler.py', route)]
    with projects_world(lambda_context) as world:
        status, body = _send(world, case, route, ws=WS_A, ids=case.ids['A'], caller=ADA)
    assert (status, body.get('matched')) == (200, 1), body


def test_with_the_seam_on_the_feedback_estimate_answers_no_count_in_a_workspace(lambda_context):
    """The estimate reads the deployment-wide index and item count: in a workspace it answers none
    (shared/persona_feedback_preview.py), never a number every place's reviews make."""
    route = 'POST /projects/<project_id>/feedback-preview'
    case = SWITCHED_VARIANTS[('projects_handler.py', route, 'estimate')]
    with projects_world(lambda_context) as world:
        status, body = _send(world, case, route, ws=WS_A, ids=case.ids['A'], caller=ADA)
    assert (status, body.get('matched')) == (200, None), body


@pytest.mark.parametrize(('file', 'route'), sorted(key for key, case in SWITCHED_CASES.items()
                                            if set(_AUDIT) <= set(case.outside_a)))
def test_a_delete_inside_a_names_a_in_its_audit_row(file, route, lambda_context):
    """The audit rows a delete inside A writes (the deployment's ``AUDIT#delete`` partition) each name A as their
    target's workspace: check 4 lets them stand outside A, so here they must say whose delete it was."""
    case = SWITCHED_CASES[(file, route)]
    with SWITCHED_WORLDS[file](lambda_context) as world:
        status, body = _send(world, case, route, ws=WS_A, ids=case.ids['A'], caller=ADA)
        assert status == case.ok_status, body
        table = boto3.resource('dynamodb', region_name='us-east-1').Table('projects')
        rows = table.query(KeyConditionExpression='pk = :pk', ExpressionAttributeValues={':pk': 'AUDIT#delete'},
                           ConsistentRead=True)['Items']
    rows = [row for row in rows if AUDIT_SEED not in str(row['sk'])]  # B's and the deployment's, seeded, stay out
    assert rows, f'{route} inside A recorded no delete'
    targets = [row['target'] for row in rows]
    assert [target.get('workspace') if isinstance(target, dict) else target for target in targets] == (
        [WS_A] * len(rows)), targets


def _refusal_for(world: World, case: RouteCase, route: str, caller: dict) -> RouteCase:
    """The case as check 2 judges it for ``caller``: A's editor is refused an admin's route before any id is looked
    up (403, B's ids as unknown ones), so its refusal is the one an unknown id gets; every other caller's is the
    case's own."""
    if caller is not EDITOR:
        return case
    status, body = _send(world, case, route, ws=WS_A, ids=case.ids[UNKNOWN], caller=caller)
    assert status < 500, f'{route} as the editor, with unknown ids: {status} {body}'
    return replace(case, refused_status=status)


_VARIANTS = sorted(SWITCHED_VARIANTS)
_VARIANT_ONE_ID = sorted((file, route, label, name, source) for (file, route, label), case in SWITCHED_VARIANTS.items()
                         for name in case.ids['A'] for source in ('B', 'deployment'))


@_CALLERS_A
@pytest.mark.parametrize(('file', 'route', 'label'), _VARIANTS)
def test_with_the_seam_on_a_variant_with_the_ids_of_b_is_refused_as_unknown_ones(file, route, label, caller,
                                                                                lambda_context):
    with SWITCHED_WORLDS[file](lambda_context) as world:
        check_other_workspace_ids(world, _refusal_for(world, SWITCHED_VARIANTS[(file, route, label)], route, caller),
                                  route, caller)


@_CALLERS_ONE
@pytest.mark.parametrize(('file', 'route', 'label', 'name', 'source'), _VARIANT_ONE_ID)
def test_with_the_seam_on_a_variant_with_one_id_of_another_place_is_an_unknown_one(file, route, label, name, source,
                                                                                  caller, lambda_context):
    _one_id_from(SWITCHED_VARIANTS[(file, route, label)], file, route, name, source, caller, lambda_context)


@_CALLERS_ONE
@pytest.mark.parametrize(('file', 'route', 'label'), _VARIANTS)
def test_with_the_seam_on_a_variant_inside_a_works_and_holds_nothing_of_b(file, route, label, caller,
                                                                         lambda_context):
    with SWITCHED_WORLDS[file](lambda_context) as world:
        check_inside_a(world, SWITCHED_VARIANTS[(file, route, label)], route, caller)


@pytest.mark.parametrize(('file', 'route', 'label'), _VARIANTS)
def test_with_the_seam_on_a_variant_with_the_ids_of_b_works_inside_b(file, route, label, lambda_context):
    with SWITCHED_WORLDS[file](lambda_context) as world:
        check_b_ids_inside_b(world, SWITCHED_VARIANTS[(file, route, label)], route)


@pytest.mark.parametrize(('file', 'route'), _SWITCHED_WITH_IDS)
def test_with_the_seam_on_the_ids_of_b_work_inside_b(file, route, lambda_context):
    with SWITCHED_WORLDS[file](lambda_context) as world:
        check_b_ids_inside_b(world, SWITCHED_CASES[(file, route)], route)


@_CALLERS
@pytest.mark.parametrize(('file', 'route'), _SWITCHED)
def test_with_the_seam_on_naming_b_or_a_malformed_id_calls_no_cognito(file, route, caller, lambda_context):
    with SWITCHED_WORLDS[file](lambda_context) as world:
        check_no_cognito_call(world, SWITCHED_CASES[(file, route)], route, caller)


# ── The new checks catch what they are for: each over a stub world built to leak ──────────────────────────────

_STUB_ROUTE = 'GET /projects/<project_id>/documents/<document_id>'
_STUB_IDS = {'project_id': _project, 'document_id': _child('d')}
_STUB = _projects(_STUB_IDS)
_STUB_B_ID, _STUB_UNKNOWN_ID = PLACES['B'].child('d'), PLACES[UNKNOWN].child('d')
_OWN = (200, {'success': True, 'document': 'mine'})
_NONE = (404, {'success': False, 'error': 'Document not found'})


def _stub(answer: Callable[..., tuple[int, Any]], **world: Any) -> Callable[[], Any]:
    """A world factory whose handler is ``answer(path, ws=…, body=…, query=…, caller=…, call=…)``, over moto with
    one table it may write to (``stub``) and a double (``invoke``)."""
    @contextmanager
    def factory() -> Generator[World]:
        with mock_aws():
            table = pk_sk_table('stub')
            invoke = MagicMock(name='invoke')

            def call(_method: str, path: str, **request: Any) -> tuple[int, Any]:
                return answer(path, table=table, invoke=invoke, **request)
            yield World(call=call, doubles={'invoke': invoke}, **world)
    return factory


def _by_document(path: str, *, own: tuple = _OWN, foreign: tuple = _NONE, **_: Any) -> tuple[int, Any]:
    document = path.rsplit('/', 1)[1]
    if document == PLACES['A'].child('d'):
        return own
    return foreign if document == _STUB_B_ID else _NONE


def test_the_one_id_check_catches_another_places_id_told_from_an_unknown_one():
    leak = _stub(partial(_by_document, foreign=(403, {'success': False, 'error': 'Not yours'})))
    with pytest.raises(AssertionError, match="tells another place's document_id"):
        check_one_id_from(leak, _STUB, _STUB_ROUTE, 'document_id', _STUB.ids['B'])
    check_one_id_from(_stub(_by_document), _STUB, _STUB_ROUTE, 'document_id', _STUB.ids['B'])


def test_the_one_id_check_catches_a_failure_of_either_request():
    swapped_fails = _stub(partial(_by_document, foreign=(500, {'error': 'boom'})))
    with pytest.raises(AssertionError, match='with one id swapped failed'):
        check_one_id_from(swapped_fails, _STUB, _STUB_ROUTE, 'document_id', _STUB.ids['B'])

    def unknown_fails(path: str, **_: Any) -> tuple[int, Any]:
        return (500, {'error': 'boom'}) if path.endswith(_STUB_UNKNOWN_ID) else _by_document(path)

    with pytest.raises(AssertionError, match='with the id unknown failed'):
        check_one_id_from(_stub(unknown_fails), _STUB, _STUB_ROUTE, 'document_id', _STUB.ids['B'])


def test_the_one_id_check_catches_a_swap_that_proves_nothing_unless_it_is_named():
    ignores = _stub(lambda _path, **_: _OWN)
    with pytest.raises(AssertionError, match='the swap proves nothing'):
        check_one_id_from(ignores, _STUB, _STUB_ROUTE, 'document_id', _STUB.ids['B'])
    named = _projects(_STUB_IDS, forwarded_unchecked={'document_id': 'handed on unread'})
    check_one_id_from(ignores, named, _STUB_ROUTE, 'document_id', named.ids['B'])


def test_the_one_id_check_catches_another_places_data_handed_to_a_worker_or_written_into_a():
    b_thread = PLACES['B'].thread

    def hands_on(path: str, *, invoke: MagicMock, **_: Any) -> tuple[int, Any]:
        if path.endswith(_STUB_B_ID):
            invoke('worker', {'text': f'{B_MARK} notes'})
        return _by_document(path)

    def hands_on_unmarked(path: str, *, invoke: MagicMock, **_: Any) -> tuple[int, Any]:
        if path.endswith(_STUB_B_ID):
            invoke('worker', {'thread': b_thread})  # B's id of a fixed shape: no word to show it
        return _by_document(path)

    def writes(path: str, *, table: Any, **_: Any) -> tuple[int, Any]:
        if path.endswith(PLACES['deployment'].child('d')):
            table.put_item(Item={'pk': f'WS#{WS_A}#PROJECT#{PLACES["A"].project}', 'sk': 'COPY',
                                 'text': f'{PLACES["deployment"].word} notes'})
        return _by_document(path)

    def writes_unmarked(path: str, *, table: Any, **_: Any) -> tuple[int, Any]:
        if path.endswith(_STUB_B_ID):
            table.put_item(Item={'pk': f'WS#{WS_A}#PROJECT#{PLACES["A"].project}', 'sk': 'COPY', 'thread': b_thread})
        return _by_document(path)

    with pytest.raises(AssertionError, match="called a double with another place's data"):
        check_one_id_from(_stub(hands_on), _STUB, _STUB_ROUTE, 'document_id', _STUB.ids['B'])
    with pytest.raises(AssertionError, match="called a double with another place's data"):
        check_one_id_from(_stub(hands_on_unmarked, b_values=frozenset({b_thread})), _STUB, _STUB_ROUTE,
                          'document_id', _STUB.ids['B'])
    with pytest.raises(AssertionError, match="wrote a row holding another place's data"):
        check_one_id_from(_stub(writes, deployment_mark=PLACES['deployment'].word), _STUB, _STUB_ROUTE,
                          'document_id', _STUB.deployment_ids or {})
    with pytest.raises(AssertionError, match="wrote a row holding another place's data"):
        check_one_id_from(_stub(writes_unmarked, b_values=frozenset({b_thread})), _STUB, _STUB_ROUTE,
                          'document_id', _STUB.ids['B'])


def test_the_one_id_check_reads_alike_only_what_a_request_mints():
    """A job's id (``job_`` and 16 hex) and a time differ between two runs and are read alike; a world's own id (a
    pin's), a message that differs in a short number, or a shape that differs is a difference, never masked."""
    import uuid
    from datetime import UTC, datetime

    def mints(path: str, **_: Any) -> tuple[int, Any]:
        if path.endswith(PLACES['A'].child('d')):
            return _OWN
        return 202, {'success': True, 'job_id': f'job_{uuid.uuid4().hex[:16]}', 'at': datetime.now(UTC).isoformat()}

    def by_run(answer: Callable[[int], tuple[int, Any]]) -> Callable[[], Callable[..., tuple[int, Any]]]:
        """A world's answer: A's own for A's document, else ``answer`` of the run's number (each world counts anew)."""
        def world() -> Callable[..., tuple[int, Any]]:
            runs = iter(range(100))

            def says(path: str, **_: Any) -> tuple[int, Any]:
                return _OWN if path.endswith(PLACES['A'].child('d')) else answer(next(runs))
            return says
        return world

    counter = by_run(lambda run: (404, {'success': False, 'error': f'Document not found (try {run})'}))
    reshapes = by_run(lambda run: (200, {'success': True}) if run % 2 else (200, {'success': True, 'extra': [1]}))

    def names(path: str, **_: Any) -> tuple[int, Any]:
        if path.endswith(PLACES['A'].child('d')):
            return _OWN
        pin = PLACES['A'].resolved if path.endswith(_STUB_B_ID) else PLACES['A'].pin  # another of A's pins for B's id
        return 404, {'success': False, 'error': 'Document not found', 'pin': pin}

    check_one_id_from(_stub(mints), _STUB, _STUB_ROUTE, 'document_id', _STUB.ids['B'])
    with pytest.raises(AssertionError, match="tells another place's document_id"):
        check_one_id_from(_stub(names), _STUB, _STUB_ROUTE, 'document_id', _STUB.ids['B'])
    for differs in (counter, reshapes):
        with pytest.raises(AssertionError, match='did otherwise'):
            check_one_id_from(_stub(differs()), _STUB, _STUB_ROUTE, 'document_id', _STUB.ids['B'])


def test_a_refusal_holding_an_unmarked_id_of_b_or_the_deployment_is_caught():
    b_thread = PLACES['B'].thread  # an id of B's the request did not send (one it sent is its own to repeat)
    refusal = (404, {'success': False, 'error': NOT_FOUND})
    leaks = _stub(lambda _path, **_: (404, {'success': False, 'error': f'Workspace not found ({b_thread})'}),
                  b_values=frozenset({b_thread}))
    with leaks() as world, pytest.raises(AssertionError, match="answered B's data"):
        check_other_workspace_header(world, _STUB, _STUB_ROUTE, ADA)
    with _stub(lambda _path, **_: refusal, b_values=frozenset({b_thread}))() as world:
        check_other_workspace_header(world, _STUB, _STUB_ROUTE, ADA)  # the same refusal, holding nothing: passes
    deployment = PLACES['deployment'].project
    answers = _stub(lambda _path, **_: (200, {'success': True, 'see': deployment}),
                    deployment_values=frozenset({deployment}))
    with answers() as world, pytest.raises(AssertionError, match="the deployment's data"):
        check_inside_a(world, _STUB, _STUB_ROUTE)
    with _stub(lambda _path, **_: _OWN, deployment_values=frozenset({deployment}))() as world:
        check_inside_a(world, _STUB, _STUB_ROUTE)


def test_check_3_catches_a_refusal_that_does_not_hold_for_a_s_ids():
    from shared.project_request_scope import WORKSPACE_REQUIRED

    refusal = (409, {'success': False, 'error': WORKSPACE_REQUIRED, 'code': WORKSPACE_REQUIRED_CODE})

    def follows(path: str, *, ws: str | None, **_: Any) -> tuple[int, Any]:
        if ws is None and PLACES['A'].project in path:
            return _OWN  # a resolver that guesses the workspace from A's project id
        return refusal if ws is None else _OWN

    with _stub(follows)() as world, pytest.raises(AssertionError, match='without a workspace, with'):
        check_missing_header(world, _STUB, _STUB_ROUTE, ADA)
    with _stub(lambda _path, *, ws, **_: refusal if ws is None else _OWN)() as world:
        check_missing_header(world, _STUB, _STUB_ROUTE, ADA)


def test_the_warm_cache_check_catches_an_answer_kept_from_a():
    not_found = (404, {'success': False, 'error': NOT_FOUND})

    def answers(*, kept: bool) -> Callable[..., tuple[int, Any]]:
        seen: set[str] = set()

        def answer(_path: str, *, ws: str | None, caller: dict, **_: Any) -> tuple[int, Any]:
            if ws == WS_A:
                seen.add(caller['sub'])
                return _OWN
            return _OWN if kept and ws == WS_B and caller['sub'] in seen else not_found  # A's entry answering B
        return answer

    with _stub(answers(kept=True))() as world, pytest.raises(AssertionError, match=r'<document_id>: \(200'):
        check_after_working_in_a(world, _STUB, _STUB_ROUTE, ADA)
    with _stub(answers(kept=False))() as world:
        check_after_working_in_a(world, _STUB, _STUB_ROUTE, ADA)


@pytest.mark.parametrize('kind', ['persona', 'product'])
@pytest.mark.parametrize(('caller', 'warm_in_b'), [(ADA, False), (ADA_MEMBER_ONLY, False), (IN_BOTH, False),
                                                   (IN_BOTH, True)],
                         ids=['deployment-admin', 'member', 'in-both', 'in-both-after-b'])
def test_a_voice_start_inside_a_gives_the_relay_a_s_evidence_alone(kind, caller, warm_in_b, lambda_context):
    """A voice start inside A writes the relay's evidence under the session's own id, outside A's prefix by design
    (the relay reads it there): for a persona its profile and its cited reviews, A's own (its review's words), never
    the review its persona also cites, held in B's and the deployment's partitions only; for the product, its name
    and context. Every object the start puts under the session's prefix is read, for each caller who may start one
    in A, and for the member of both after a start in B too (B's caches warm): none holds anything of B's or the
    deployment's (check 4 sees objects by their key, ETag and time only)."""
    route = ('POST /projects/<project_id>/personas/<persona_id>/voice-sessions' if kind == 'persona'
             else 'POST /projects/<project_id>/product-interview/voice-sessions')
    case = SWITCHED_CASES[('voice_session_routes.py', route)]
    with projects_world(lambda_context) as world:
        if warm_in_b:
            status, body = _send(world, case, route, ws=WS_B, ids=case.ids['B'], caller=caller)
            assert status == 201, f'the start in B: {status} {body}'
        status, body = _send(world, case, route, ws=WS_A, ids=case.ids['A'], caller=caller)
        assert status == 201, body
        s3 = boto3.client('s3', region_name='us-east-1')
        prefix = f"ws/{WS_A}/scratch/voice/{body['session_id']}/"
        listed = s3.list_objects_v2(Bucket=RAW_BUCKET, Prefix=prefix).get('Contents', [])
        keys = [item.get('Key', '') for item in listed]
        assert f'{prefix}evidence.json' in keys, keys
        evidence = '\n'.join(s3.get_object(Bucket=RAW_BUCKET, Key=key)['Body'].read().decode() for key in keys)
        assert PLACES['A'].word in evidence, f'the evidence names nothing of A: {evidence[:300]}'
        if kind == 'persona':
            assert f"{PLACES['A'].word} customers wait too long" in evidence, f"no review of A's: {evidence[:300]}"
        else:
            assert f"{PLACES['A'].word} bikes" in evidence, f"no product of A's: {evidence[:300]}"
        whose = _foreign(world, evidence) or _fixed_foreign(world, evidence, ())
    assert not whose, f"the relay's evidence holds {whose}'s data: {evidence[:500]}"


def test_a_shared_row_may_change_by_a_s_entry_but_never_by_another_place_s():
    """The live streams' exception: a request inside A may add A's own entry or drop one, and a change to B's
    (removed, or given another time) fails, though the row is excused from the not-A's and the foreign-data checks."""
    live = ('VOICEUSE#LIVE', 'LIVE')
    case = _projects(no_ids='a stub', shared_rows={live: 'the live set'})
    b_session = voice_session(PLACES['B'], 'persona')
    a_session = voice_session(PLACES['A'], 'persona')

    def stub(change: str) -> Callable[..., tuple[int, Any]]:
        def answer(_path: str, *, table: Any, **_: Any) -> tuple[int, Any]:
            if change in ('a', 'b-time'):
                session = f"sess-{PLACES['A'].word}-x" if change == 'a' else b_session
                table.update_item(Key={'pk': live[0], 'sk': live[1]}, UpdateExpression='SET live.#s = :t',
                                  ExpressionAttributeNames={'#s': session}, ExpressionAttributeValues={':t': 10})
            else:
                table.update_item(Key={'pk': live[0], 'sk': live[1]}, UpdateExpression='REMOVE live.#s',
                                  ExpressionAttributeNames={'#s': a_session if change == 'a-drop' else b_session})
            return 200, {'success': True}
        return answer

    for change, fails in (('a', False), ('a-drop', False), ('b', True), ('b-time', True)):
        factory = _stub(stub(change))
        with factory() as world:
            boto3.resource('dynamodb', region_name='us-east-1').Table('stub').put_item(
                Item={'pk': live[0], 'sk': live[1], 'live': {b_session: 9, a_session: 9}})
            if fails:
                with pytest.raises(AssertionError, match="changed another place's entry of a shared row"):
                    check_inside_a(world, case, 'GET /stub')
            else:
                check_inside_a(world, case, 'GET /stub')


def test_with_the_seam_on_the_evidence_pack_answers_a_s_own_review(lambda_context):
    """The evidence pack inside A answers A's persona's review (its words), so its "nothing of B's" is not the
    emptiness of a reader that found nothing; the review the persona also cites, in B's and the deployment's
    partitions only, is not in it."""
    route = 'POST /projects/<project_id>/personas/evidence-pack'
    case = SWITCHED_CASES[('persona_grounding_routes.py', route)]
    with projects_world(lambda_context) as world:
        status, body = _send(world, case, route, ws=WS_A, ids=case.ids['A'], caller=ADA)
    assert status == 200, body
    assert f"{PLACES['A'].word} customers wait too long" in str(body), body
    assert "never A's" not in str(body), body


def test_the_evidence_reader_does_read_a_cited_review_held_in_a(lambda_context):
    """The control of the cited-elsewhere review: put in A's own partition too (with A's words, dated long before any
    fresh window, so only its citation can bring it in), it reaches A's voice evidence through the voice start, so its
    absence elsewhere is the reader keeping to A, not a reader that never reads a second citation."""
    route = 'POST /projects/<project_id>/personas/<persona_id>/voice-sessions'
    case = SWITCHED_CASES[('voice_session_routes.py', route)]
    with projects_world(lambda_context) as world:
        feedback = boto3.resource('dynamodb', region_name='us-east-1').Table('feedback')
        feedback.put_item(Item=_review(PLACES['A'], CITED_ELSEWHERE_REVIEW, f"{PLACES['A'].word} riders cite this too",
                                       day='2025-01-15'))  # outside every fresh window: it comes in as cited only
        status, body = _send(world, case, route, ws=WS_A, ids=case.ids['A'], caller=ADA)
        assert status == 201, body
        key = f"ws/{WS_A}/scratch/voice/{body['session_id']}/evidence.json"
        evidence = boto3.client('s3', region_name='us-east-1').get_object(
            Bucket=RAW_BUCKET, Key=key)['Body'].read().decode()
    assert f"{PLACES['A'].word} riders cite this too" in evidence, evidence[:500]


def _outside_every_workspace(case: RouteCase) -> list[str]:
    """The S3 prefixes outside every workspace's (``ws/``) a case lets a request inside A write."""
    return [pk for pk, _ in case.outside_a if pk.endswith('/') and not pk.startswith('ws/')]


def test_every_open_gap_is_a_route_writing_outside_every_workspace_and_the_other_way_round():
    """A route whose case lets A's data go under an S3 prefix outside every workspace's is an open gap here, with its
    reason, and an open gap is such a route: an entry goes only with its excuse, and a new excuse comes with an
    entry."""
    writing = {key for key, case in SWITCHED_CASES.items() if _outside_every_workspace(case)}
    assert set(OPEN_GAPS) == writing, (set(OPEN_GAPS) ^ writing)
    assert all(len(reason) > 20 for reason in OPEN_GAPS.values())
