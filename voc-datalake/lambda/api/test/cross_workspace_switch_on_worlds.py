"""The worlds of the switch-on suite (test_cross_workspace_switch_on.py): each one handler over two seeded workspaces
with the projects seam ON, in the shape cross_workspace_worlds.py's worlds have (``World``), so the seam-off suite's
generated checks run over them unchanged.

The projects world (projects_handler.py, S1, and the routers it includes, S2): voc-projects, voc-workspaces,
voc-jobs, voc-aggregates, voc-feedback and the raw bucket in moto, holding three places (``PLACES``): workspace A
(``A_MARK``), workspace B (``B_MARK``) and the deployment's own projects (``DEPLOYMENT_MARK``). Each place has a
project and a second one, a persona citing its review, a PRD, a document, a PR/FAQ series of two versions with an
open thread, a research report, a decision, a job, three product sources (a file read, a page, a pending PDF), the
product context and an open proposal, the Validate block, a board row (B and the deployment also a saved scoring
setup and a ballot), a prototype with an open, a resolved and an addressed pin, its pin form and a finished draft, a
company library with a persona and a job, a participant link, two voice sessions, and a review. Every value a place
seeds carries its word, and every child id too (``d_bramblewood1``), so an answer to A that holds B's word holds
something of B's; the ids of a fixed shape (each place's projects', thread's, pins', prototype's, pin form's, PR/FAQ
series', proposal's, Validate criterion's and task's) and its write time cannot, and are B's ``World.b_values`` and
the deployment's ``World.deployment_values`` (``fixed_values``). A fourth place, ``UNKNOWN``, names ids that exist
nowhere. The seam on as ``PROJECTS_RESOLVE=true`` turns it on in a deployment born on workspaces.
"""
from __future__ import annotations

import json
import re
import time
from collections import OrderedDict
from collections.abc import Callable, Generator
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any
from unittest.mock import MagicMock, patch

import boto3
from cross_workspace_worlds import A_MARK, B_MARK, UNKNOWN, WS_A, WS_B, World, _caller, _seed_workspace
from moto import mock_aws
from moto_helpers import pk_sk_table
from moto_state import REGION, MotoState, capture, restore

from shared import voice_sessions

NOW = '2026-12-12T09:00:00+00:00'
RAW_BUCKET = 'raw-bucket'
#: The board's user pool (the reviewer routes' sign-in: shared/engagement_identity.py ``board_viewer``).
BOARD_POOL = 'us-east-1_boardpool'
#: A word every deployment row of the projects world holds, and no workspace's.
DEPLOYMENT_MARK = 'deploymentwide'
#: The one prototype job each place's first prototype version was built by (its document id names its project).
PROTOTYPE_JOB = 'job_1'
#: One walkthrough step, the body of a walkthrough save.
STEP = {'title': 'Start here', 'body': 'Pick a plan', 'selector': '#plan'}


#: A member of both workspaces (the admin of each): the caller who could cross by being in both, if an id were
#: allowed by its own place's membership rather than the header's.
BOTH = 'sub-cy'
#: A review in B's and the deployment's partitions only, under an id that holds no word: A's persona cites it too, so
#: a read of A's evidence that left A's scope would bring their text in (read in A's scope, it finds nothing).
CITED_ELSEWHERE_REVIEW = 'f-cited-elsewhere-1'
#: Each place's number, in its Validate ids (``c000002`` is B's criterion).
_PLACE_NUMBER = {'A': 1, 'B': 2, 'deployment': 3, UNKNOWN: 4}
#: Each place's write time (NOW is A's).
_TIMES = {'A': NOW, 'B': '2026-12-11T08:00:00+00:00', 'deployment': '2026-12-10T07:00:00+00:00'}


def prototype_id(project_id: str) -> str:
    """The first version's document id of ``project_id``'s prototype."""
    from shared.document_versions import versioned_document_id

    return versioned_document_id(project_id, 'prototype', PROTOTYPE_JOB)


def _fixed(digit: str, tail: str) -> tuple[str, str, str, str]:
    """A comment id and an open, a resolved and an addressed pin id of one place (their shapes hold no word)."""
    return (f'dc_{digit * 20}{tail}', f'pin_{digit * 20}{tail}', f'pin_{digit * 19}9{tail}',
            f'pin_{digit * 19}8{tail}')


@dataclass(frozen=True)
class Place:
    """One place of the world and every id it holds (UNKNOWN's: ids that exist nowhere)."""

    side: str
    ws: str | None
    word: str
    project: str
    second: str
    owner: str
    #: A member of the project (an editor), and an account on none of the place's projects (an add's: in A and B a
    #: member of the workspace, the deployment's an account of the pool only).
    member: str
    newcomer: str
    thread: str
    pin: str
    resolved: str
    addressed: str
    members: dict[str, str] = field(default_factory=dict)

    def child(self, kind: str, n: int = 1) -> str:
        """The id of the place's ``kind`` (``d``, ``pe``, ``prd``, ``pr``, ``dec``, ``job``, ``src``, ``row``,
        ``draft``), carrying its word."""
        return f'{kind}_{self.word}{n}'

    @property
    def time(self) -> str:
        """When the place's seeded rows were written (but its review, dated today, and its thread, timed by
        comments.thread_item): each place its own, so a time of B's in A's answer shows."""
        return _TIMES.get(self.side, NOW)

    @property
    def criterion(self) -> str:
        """The place's Validate criterion's id (``c`` + six digits, each place its own)."""
        return f'c00000{_PLACE_NUMBER[self.side]}'

    @property
    def task(self) -> str:
        """The place's testers' card task's id (``t`` + six digits, each place its own)."""
        return f't00000{_PLACE_NUMBER[self.side]}'

    @property
    def proposal(self) -> str:
        """The place's open product proposal (``pp_`` + its time + 12 hex, a shape that holds no word)."""
        return f'pp_20261212T090000000000Z_{self.thread[-6:] * 2}'

    @property
    def prototype(self) -> str:
        return prototype_id(self.project)

    @property
    def pk(self) -> str:
        return f'WS#{self.ws}#PROJECT#{self.project}' if self.ws else f'PROJECT#{self.project}'


_PINS_A, _PINS_B, _PINS_D, _PINS_U = (_fixed(digit, tail) for digit, tail in (
    ('1', 'aaaa00'), ('2', 'bbbb11'), ('3', 'dddd33'), ('4', 'eeee44')))
PLACES: dict[str, Place] = {
    'A': Place('A', WS_A, A_MARK, 'proj_20261212090000_aaaa0000', 'proj_20261212090000_aaaa2222', 'sub-ada',
               'sub-edi', 'sub-fay', *_PINS_A,
               {'sub-ada': 'admin', 'sub-edi': 'editor', 'sub-vic': 'viewer', 'sub-fay': 'editor', BOTH: 'admin'}),
    'B': Place('B', WS_B, B_MARK, 'proj_20261212090000_bbbb1111', 'proj_20261212090000_bbbb2222',
               f'sub-{B_MARK}-bea', f'sub-{B_MARK}-bo', f'sub-fay{B_MARK}', *_PINS_B,
               {f'sub-{B_MARK}-bea': 'admin', f'sub-{B_MARK}-bo': 'editor', f'sub-fay{B_MARK}': 'editor',
                BOTH: 'admin'}),
    'deployment': Place('deployment', None, DEPLOYMENT_MARK, 'proj_20261212090000_dddd3333',
                        'proj_20261212090000_dddd4444', f'sub-{DEPLOYMENT_MARK}-dan', f'sub-{DEPLOYMENT_MARK}-dax',
                        f'sub-fay{DEPLOYMENT_MARK}', *_PINS_D),
    UNKNOWN: Place(UNKNOWN, None, 'unknown', 'proj_20261212090000_eeee4444', 'proj_20261212090000_eeee5555',
                   'sub-nobody', 'sub-nobody', 'sub-nobody', *_PINS_U),
}


def fixed_values(place: Place) -> frozenset[str]:
    """The place's ids that hold no word (their shape is fixed): its projects', its thread's, its pins', its
    prototype's, its pin form's and its PR/FAQ series', and its write time. An answer to A, a row a request inside
    A changes or a call it makes that holds one of B's or the deployment's leaks it."""
    from shared import document_series, prototype_pins
    from shared.ws_repo import WorkspaceScope

    scope = None if place.ws is None else WorkspaceScope(place.ws)
    return frozenset({place.project, place.second, place.thread, place.pin, place.resolved, place.addressed,
                      place.prototype, place.time, place.proposal, place.criterion, place.task,
                      prototype_pins.scoped_pin_form_id(place.prototype, workspace=scope),
                      document_series.series_id(place.project, 'prfaq', f'{place.word} launch')})


def _meta(place: Place, project_id: str, name: str, members: dict[str, str]) -> dict:
    pk = f'WS#{place.ws}#PROJECT#{project_id}' if place.ws else f'PROJECT#{project_id}'
    return {'pk': pk, 'sk': 'META', 'gsi1pk': f'WS#{place.ws}#TYPE#PROJECT' if place.ws else 'TYPE#PROJECT',
            'gsi1sk': place.time, 'project_id': project_id, 'name': name, 'description': f'{name} description',
            'status': 'active', 'created_at': place.time, 'updated_at': place.time, 'visibility': 'private',
            'owner_sub': place.owner, 'owner_username': place.owner.removeprefix('sub-'),
            'owner_email': f'{place.owner.removeprefix("sub-")}@example.com',
            'members': {sub: {'role': role, 'username': sub.removeprefix('sub-'),
                              'email': f'{sub.removeprefix("sub-")}@example.com', 'added_by': place.owner,
                              'added_at': place.time}
                        for sub, role in members.items()}}


def _seed_project(table: Any, place: Place) -> None:
    """The place's two projects (its member on the first, viewer ``sub-vic`` too in A), the first's persona, PRD,
    document, PR/FAQ series with its open thread, research report, decision, product context: every value naming the
    place."""
    from shared import document_comments as comments
    from shared import document_series
    from shared.project_keys import PRODUCT_CONTEXT_SK
    from shared.ws_repo import WorkspaceScope

    word, pk = place.word, place.pk
    members = {place.member: 'editor', **({'sub-vic': 'viewer'} if place.side == 'A' else {})}
    from shared import project_validation as pv

    meta = _meta(place, place.project, f'{word} launch', members)
    # The project's Validate block (its criterion and the testers' card's task, naming the place).
    meta['validation'] = pv.to_dynamo({'criteria': [{'id': place.criterion, 'text': f'{word} criterion', 'target': 4}],
                                       'tasks': [{'id': place.task, 'text': f'{word} task'}], 'revision': 1})
    table.put_item(Item=meta)
    # The member of both is on each workspace's second project: a copy from B's second project inside A must still be
    # refused, though they may copy from it in B.
    table.put_item(Item=_meta(place, place.second, f'{word} second', {BOTH: 'editor'} if place.ws else {}))
    second_pk = f'WS#{place.ws}#PROJECT#{place.second}' if place.ws else f'PROJECT#{place.second}'
    table.put_item(Item={'pk': second_pk, 'sk': f'PERSONA#{place.child("pe", 2)}', 'persona_id': place.child('pe', 2),
                         'name': f'{word} second persona', 'tagline': f'{word} second line', 'created_at': place.time})
    # The persona cites the place's review (its evidence and its input: the grounding routes read them).
    cited = [f'f-{word}-1', *([CITED_ELSEWHERE_REVIEW] if place.side == 'A' else [])]
    table.put_item(Item={'pk': pk, 'sk': f'PERSONA#{place.child("pe")}', 'persona_id': place.child('pe'),
                         'name': f'{word} persona', 'tagline': f'{word} tagline', 'created_at': place.time,
                         'evidence_feedback_ids': cited, 'input_feedback_ids': cited})
    table.put_item(Item={'pk': pk, 'sk': f'PRD#{place.child("prd")}', 'document_id': place.child('prd'),
                         'document_type': 'prd', 'title': f'{word} PRD',
                         'content': f'## Success Metrics\n- {word} customers find an invoice in a minute',
                         'created_at': place.time})
    table.put_item(Item={'pk': pk, 'sk': f'DOC#{place.child("d")}', 'document_id': place.child('d'),
                         'document_type': 'custom', 'title': f'{word} notes', 'content': f'{word} content',
                         'created_at': place.time, 'gsi1pk': f'{pk}#DOCUMENTS', 'gsi1sk': place.time})
    base = f'{word} launch'
    for version in (1, 2):
        table.put_item(Item={'pk': pk, 'sk': f'PRFAQ#{place.child("pr", version)}',
                             'document_id': place.child('pr', version), 'document_type': 'prfaq', 'version': version,
                             'title': f'{base} (v{version})', 'base_title': base,
                             'content': f'{word} draft {version}', 'created_at': place.time})
    table.put_item(Item={'pk': pk, 'sk': f'RESEARCH#{place.child("res")}', 'document_id': place.child('res'),
                         'document_type': 'research', 'title': f'{word} research', 'content': f'{word} findings',
                         'created_at': place.time})
    table.put_item(Item={'pk': pk, 'sk': f'DOC#{place.child("dec")}', 'document_id': place.child('dec'),
                         'document_type': 'decision', 'title': f'{word} decision', 'content': f'{word} decision',
                         'revision': 1, 'created_at': place.time,
                         'decision': {'verdict': 'pursue', 'rationale': f'{word} first', 'history': []}})
    # (Not one_liner: the open proposal proposes it, unseen, so an accept writes it.)
    table.put_item(Item={'pk': pk, 'sk': PRODUCT_CONTEXT_SK, 'product_name': f'{word} bikes',
                         'product_summary': f'{word} rides', 'updated_at': place.time})
    scope = None if place.ws is None else WorkspaceScope(place.ws)
    series = document_series.series_id(place.project, 'prfaq', base)
    document = table.get_item(Key={'pk': pk, 'sk': f'PRFAQ#{place.child("pr")}'})['Item']
    author = comments.user_author(place.owner, place.owner.removeprefix('sub-'))
    item = comments.thread_item(project_id=place.project, series_id=series, document=document, author=author,
                                text=f'{word} thread', anchor=None, workspace=scope)
    comments.put_thread(table, {**item, **comments.comment_key(place.project, series, place.thread, workspace=scope),
                                'comment_id': place.thread}, workspace=scope)


def _seed_work(jobs: Any, table: Any, place: Place, s3: Any) -> None:
    """The place's job, its product source (its extracted text in the bucket) and an open product proposal citing
    it."""
    word = place.word
    jobs.put_item(Item={'pk': place.pk, 'sk': f'JOB#{place.child("job")}', 'job_id': place.child('job'),
                        'job_type': 'research', 'status': 'completed', 'progress': 100,
                        'current_step': f'{word} done', 'created_at': place.time, 'updated_at': place.time})
    from shared.product_sources import product_doc_extracted_key, product_doc_raw_key
    from shared.ws_repo import WorkspaceScope

    scope = None if place.ws is None else WorkspaceScope(place.ws)
    text_key = product_doc_extracted_key(place.project, place.child('src'), workspace=scope)
    s3.put_object(Bucket=RAW_BUCKET, Key=text_key, Body=f'{word} source text'.encode())
    table.put_item(Item={'pk': place.pk, 'sk': f'PRODUCT_DOC#{place.child("src")}', 'doc_id': place.child('src'),
                         'filename': f'{word}.md', 'content_type': 'text/markdown', 'size_bytes': 10,
                         's3_raw_key': product_doc_raw_key(place.project, place.child('src'), 'md', workspace=scope),
                         's3_extracted_key': text_key,
                         'status': 'ready', 'error': None, 'extracted_chars': 10, 'created_at': place.time,
                         'source_kind': 'file'})
    # A PDF the browser has just put, pending: its object under the place's own source key, so the uploaded route
    # checks it and hands it to the twin.
    from shared.product_sources import product_doc_source_key

    pdf = f'%PDF-1.4 {word} brochure'.encode()
    pdf_key = product_doc_source_key(place.project, place.child('src', 3), 'pdf', workspace=scope)
    s3.put_object(Bucket=RAW_BUCKET, Key=pdf_key, Body=pdf, ContentType='application/pdf')
    table.put_item(Item={'pk': place.pk, 'sk': f'PRODUCT_DOC#{place.child("src", 3)}', 'doc_id': place.child('src', 3),
                         'filename': f'{word} brochure.pdf', 'content_type': 'application/pdf', 'size_bytes': len(pdf),
                         's3_raw_key': pdf_key, 's3_extracted_key': None, 'status': 'pending', 'error': None,
                         'extracted_chars': 0, 'created_at': place.time, 'source_kind': 'file'})
    # A source read from a page (``url``): the one kind a refresh reads again.
    table.put_item(Item={'pk': place.pk, 'sk': f'PRODUCT_DOC#{place.child("src", 2)}', 'doc_id': place.child('src', 2),
                         'filename': f'https://{word}.example.com/product', 'url': f'https://{word}.example.com/product',
                         'content_type': 'text/html', 'size_bytes': 10, 's3_raw_key': None, 's3_extracted_key': None,
                         'status': 'ready', 'error': None, 'extracted_chars': 0, 'created_at': place.time,
                         'source_kind': 'url'})
    _, _, stamp_hex = place.proposal.partition('Z_')
    table.put_item(Item={
        'pk': place.pk, 'sk': f'PRODUCT_PROPOSAL#20261212T090000000000Z#{stamp_hex}', 'proposal_id': place.proposal,
        'status': 'open', 'created_at': place.time,
        'sources': [{'source_id': 'S1', 'doc_id': place.child('src'), 'name': f'{word}.md'}],
        'fields': {'one_liner': {'status': 'proposed', 'value': f'{word} in one line', 'seen': '',
                                 'citations': [{'source_id': 'S1', 'quote': word}]}}})


def _seed_board(aggregates: Any, place: Place) -> None:
    """The place's board row; B's and the deployment's also a saved scoring setup (a metric of its own) and a
    second row with a ballot on it, so a read of another place's setup or scores shows."""
    from shared import prioritization_axes as axes_mod
    from shared.prioritization_keys import PRIORITIZATION_PK
    from shared.scoped_keys import scoped_pk
    from shared.ws_repo import WorkspaceScope

    scope = None if place.ws is None else WorkspaceScope(place.ws)
    board = scoped_pk(scope, PRIORITIZATION_PK)
    row = place.child('row')
    aggregates.put_item(Item={'pk': board, 'sk': f'ROW#{row}', 'row_id': row, 'project_id': place.project,
                              'document_ids': [place.child('prd')], 'prototype_id': '', 'is_default': False,
                              'created_at': place.time, 'updated_at': place.time})
    if place.side == 'A':
        return
    metric = {**axes_mod.default_axes()[0], 'id': f'm_{place.word}1', 'builtin': False,
              'label': f'{place.word} reach', 'description': f'{place.word} riders reached'}
    aggregates.put_item(Item={'pk': board, 'sk': axes_mod.CONFIG_SK,
                              'axes': axes_mod.wire_axes([*axes_mod.default_axes(), metric]), 'config_version': 1,
                              'updated_at': place.time, 'updated_by': f'{place.word} admin'})
    # The ballot is on a second row: a ballot freezes its row's composition, and the first row is recomposed.
    scored = place.child('row', 2)
    aggregates.put_item(Item={'pk': board, 'sk': f'ROW#{scored}', 'row_id': scored, 'project_id': place.project,
                              'document_ids': [place.child('d')], 'prototype_id': '', 'is_default': False,
                              'created_at': place.time, 'updated_at': place.time})
    aggregates.put_item(Item={'pk': board, 'sk': f'BALLOT#{scored}#user:{place.owner}', 'row_id': scored,
                              'impact': 4, 'notes': f'{place.word} ballot note', 'updated_at': place.time})


def _seed_library(table: Any, jobs: Any, place: Place) -> None:
    """The place's company persona library (its container's META and a persona) and a job of it."""
    from shared.company_personas import COMPANY_PERSONAS_CONTAINER
    from shared.project_keys import project_pk
    from shared.ws_repo import WorkspaceScope

    scope = None if place.ws is None else WorkspaceScope(place.ws)
    pk = project_pk(COMPANY_PERSONAS_CONTAINER, workspace=scope)
    word = place.word
    table.put_item(Item={'pk': pk, 'sk': 'META', 'project_id': COMPANY_PERSONAS_CONTAINER, 'kind': 'company_personas',
                         'name': 'Company personas', 'visibility': 'private', 'owner_sub': 'system:company',
                         'persona_count': 1, 'created_at': place.time, 'updated_at': place.time})
    table.put_item(Item={'pk': pk, 'sk': f'PERSONA#{place.child("cp")}', 'persona_id': place.child('cp'),
                         'name': f'{word} library persona', 'tagline': f'{word} library line',
                         'created_at': place.time, 'notes': []})
    jobs.put_item(Item={'pk': pk, 'sk': f'JOB#{place.child("job", 2)}', 'job_id': place.child('job', 2),
                        'job_type': 'generate_personas', 'status': 'completed', 'progress': 100,
                        'current_step': f'{word} library done', 'created_at': place.time, 'updated_at': place.time,
                        'initiated_by': place.owner})


def _review(place: Place, feedback_id: str = '', text: str = '', day: str = '') -> dict:
    """One review of the place dated today, or ``day`` (``f-<word>-1``, or ``feedback_id``), its text naming the
    place."""
    from row_builders import web_review_row

    from shared.ws_repo import WorkspaceScope

    scope = None if place.ws is None else WorkspaceScope(place.ws)
    return web_review_row(scope, feedback_id or f'f-{place.word}-1', day or datetime.now(UTC).strftime('%Y-%m-%d'),
                          text or f'{place.word} customers wait too long')


def _seed_prototype(s3: Any, table: Any, jobs: Any, aggregates: Any, place: Place) -> None:
    """The place's prototype's first version (its object, one walkthrough step, its own pin form), an open, a
    resolved and an addressed pin on it, and a finished feedback draft of it (its job row and object): every value
    naming the place."""
    from shared import prototype_pins
    from shared.document_versions import persist_versioned_document
    from shared.prototype_drafts import DRAFT_JOB_TYPE, KIND_FEEDBACK
    from shared.prototype_walkthrough import walkthrough_block
    from shared.prototypes import prototype_draft_s3_key, prototype_s3_key
    from shared.ws_repo import WorkspaceScope

    word = place.word
    scope = None if place.ws is None else WorkspaceScope(place.ws)
    doc_id = place.prototype
    form_id = prototype_pins.scoped_pin_form_id(doc_id, workspace=scope)
    step = {'title': f'{word} start', 'body': f'{word} plan', 'selector': f'#{word}-plan'}
    html = prototype_pins.inject_pin_widget(
        f'<!DOCTYPE html><html><body><h1>{word} checkout</h1>{walkthrough_block([step])}</body></html>', form_id)
    s3.put_object(Bucket=RAW_BUCKET, Key=prototype_s3_key(place.project, doc_id, workspace=scope), Body=html.encode())
    persist_versioned_document(table, place.project, 'prototype', f'{word} checkout', PROTOTYPE_JOB, {
        'content': '', 'prototype_format': 'html', 'created_at': place.time, 'job_id': PROTOTYPE_JOB}, workspace=scope)
    if scope is not None:  # a workspace version stores its own form id, as a save writes it
        table.update_item(Key={'pk': place.pk, 'sk': f'PROTOTYPE#{doc_id}'}, UpdateExpression='SET #f = :f',
                          ExpressionAttributeNames={'#f': prototype_pins.PIN_FORM_FIELD},
                          ExpressionAttributeValues={':f': form_id})
    # The version's own pin form (the testers' card is saved on it), in the place's forms partition.
    aggregates.put_item(Item=prototype_pins.pin_form_item(place.project, doc_id, f'{word} pins', place.time,
                                                          workspace=scope))
    for pin_id, status in ((place.pin, prototype_pins.STATUS_OPEN), (place.resolved, prototype_pins.STATUS_RESOLVED),
                           (place.addressed, prototype_pins.STATUS_ADDRESSED)):
        aggregates.put_item(Item={**prototype_pins.pin_key(form_id, pin_id, workspace=scope), 'pin_id': pin_id,
                                  'form_id': form_id, 'document_id': doc_id, 'status': status, 'flagged': False,
                                  'comment': f'{word} pin', 'anchor': {'selector': f'#{word}-pay', 'route': '/'},
                                  'replies': [], 'created_at': place.time, 'updated_at': place.time})
    draft = place.child('draft')
    accepted = [{'pin_id': place.pin, 'form_id': form_id, 'document_id': doc_id, 'version': 1}]
    jobs.put_item(Item={
        'pk': place.pk, 'sk': f'JOB#{draft}', 'job_id': draft, 'job_type': DRAFT_JOB_TYPE, 'status': 'completed',
        'ttl': 4_102_444_800, 'completed_at': place.time,
        'doc_config': {'base_document_id': doc_id, 'kind': KIND_FEEDBACK, 'pins': accepted},
        'draft': {'base_document_id': doc_id, 'base_version': 1, 'kind': KIND_FEEDBACK,
                  'instruction': f'{word} incorporate', 'summary': f'{word} summary',
                  'outcomes': [{'pin_id': place.pin, 'outcome': 'done', 'note': f'{word} note'}]}})
    s3.put_object(Bucket=RAW_BUCKET, Key=prototype_draft_s3_key(place.project, draft, workspace=scope),
                  Body=f'<!DOCTYPE html><html><body><h1>{word} draft</h1></body></html>'.encode())


#: The audit rows a place's deletes left before the world began (B's and the deployment's), told from the ones a
#: request writes by ``AUDIT_SEED`` in their sort key.
AUDIT_SEED = '#seeded#'


def _seed_shared_stores(table: Any, participants: Any, place: Place) -> None:
    """What the place holds in the stores a delete inside A touches beside its own rows: a participant list linked
    to its project (the link in the project's partition, the list carrying the project in ``project_ids``), and
    (B's and the deployment's) a delete already recorded in the deployment's ``AUDIT#delete`` partition, naming its
    place; so a delete in A that took another place's link or record would change a row that is not A's."""
    from shared.participants_keys import list_key
    from shared.ws_repo import WorkspaceScope

    scope = None if place.ws is None else WorkspaceScope(place.ws)
    list_id = place.child('lst')
    participants.put_item(Item={'pk': place.pk, 'sk': f'LIST#{list_id}', 'linked_at': place.time})
    participants.put_item(Item={**list_key(list_id, workspace=scope), 'list_id': list_id,
                                'name': f'{place.word} riders', 'project_ids': {place.project}})
    if place.side != 'A':
        target = {'project_id': place.project, 'persona_id': place.child('pe', 9),
                  **({'workspace': place.ws} if place.ws else {})}
        table.put_item(Item={'pk': 'AUDIT#delete', 'sk': f'{place.time}{AUDIT_SEED}{place.word}', 'kind': 'persona',
                             'target': target, 'actor': {'sub': place.owner, 'kind': 'user'},
                             'deleted_at': place.time})


#: The voice config every Lambda reads (VOICE_PERSONAS): a runtime, a model, the month's minutes and the caps.
VOICE_ENV = json.dumps({'runtime_arn': 'arn:aws:bedrock-agentcore:us-east-1:111111111111:runtime/voc_persona_voice-X',
                        'model_id': 'amazon.nova-2-5-sonic', 'monthly_minutes': 300, 'session_minutes': 15,
                        'max_concurrent': 8})


def voice_session(place: Place, kind: str) -> str:
    """The place's voice session with its persona (``persona``) or its product interview (``product``). Its id
    holds the place's word: the shared live set's and the scratch prefix's checks see another place's session by
    it, so a world with random session ids would hide one."""
    return f'sess-{place.word}-{kind}'


def _patch_voice(stack: ExitStack, table: Any, aggregates: Any, feedback: Any, s3: Any,
                 minted: list[str]) -> MagicMock:
    """The voice routes' stores (the world's tables; the relay's credentials and stop doubled; a new session's id is
    the next of ``minted``, then ``sess-0001`` on); the relay's stop, a double."""
    from botocore.credentials import Credentials

    from shared import voice_session_routes

    stack.enter_context(patch.dict('os.environ', {'VOICE_PERSONAS': VOICE_ENV}))
    credentials = Credentials('AKIDEXAMPLE', 'secret', 'token').get_frozen_credentials()
    counter = iter(range(1, 10_000))

    def new_id() -> str:
        return minted.pop(0) if minted else f'sess-{next(counter):04d}'

    stores = voice_sessions.Stores(projects=table, aggregates=aggregates, feedback=feedback, s3=s3, bucket=RAW_BUCKET,
                                   credentials=lambda: credentials, new_id=new_id)
    stack.enter_context(patch.object(voice_session_routes, '_stores', return_value=stores))
    stack.enter_context(patch.object(voice_session_routes, 'get_aggregates_table', return_value=aggregates))
    stop = MagicMock(name='get_agentcore_client')
    stack.enter_context(patch.object(voice_sessions, 'get_agentcore_client', stop))
    return stop


def _voice_ids() -> list[str]:
    """The ids the places' sessions are minted with, in the order ``_seed_voice`` starts them."""
    return [voice_session(PLACES[side], kind) for side in ('A', 'B', 'deployment') for kind in ('persona', 'product')]


def _seed_voice(call: Callable[..., tuple[int, Any]], table: Any) -> None:
    """Each place's two sessions, minted with the ids ``voice_session`` names (``_patch_voice`` given
    ``_voice_ids()``), through the places' own start routes: A's and B's in their workspace, the deployment's with
    the seam off, as a deployment holds its own."""
    from shared import project_request_scope

    for side in ('A', 'B', 'deployment'):
        place = PLACES[side]
        owner = _as_owner(place)
        with patch.object(project_request_scope, 'RESOLVE', place.ws is not None):
            for path in (f'/projects/{place.project}/personas/{place.child("pe")}/voice-sessions',
                         f'/projects/{place.project}/product-interview/voice-sessions'):
                status, body = call('POST', path, ws=place.ws, body={'consent': True}, query=None, caller=owner)
                if status not in (200, 201):
                    raise RuntimeError(f"the world's voice session for {side} at {path}: {status} {body}")
        for kind in ('persona', 'product'):
            row = table.get_item(Key=voice_sessions.session_key(voice_session(place, kind)))['Item']
            if row.get('workspace_id') != place.ws:
                raise RuntimeError(f"the world's {kind} session of {side} is stamped {row.get('workspace_id')}")


def _as_owner(place: Place) -> dict:
    return {'sub': place.owner, 'cognito:username': place.owner.removeprefix('sub-'), 'cognito:groups': 'users'}


def _seed_shares(call: Callable[..., tuple[int, Any]]) -> dict[str, str]:
    """Each place's review link on its PR/FAQ, made through the place's own share route (A's and B's in their
    workspace, the deployment's with the seam off): its link row, its routing row (DOCSHARE#) and its listing, so a
    share read or revoke that reached another place's link would find one. Answers each place's share id (``shr_``
    and 32 hex, minted: it holds no word, so it joins the place's fixed values)."""
    from shared import project_request_scope

    shares: dict[str, str] = {}
    for side in ('A', 'B', 'deployment'):
        place = PLACES[side]
        path = f'/projects/{place.project}/documents/{place.child("pr")}/share'
        with patch.object(project_request_scope, 'RESOLVE', place.ws is not None):
            status, body = call('POST', path, ws=place.ws, body={'expires_in_days': 30}, query=None,
                                caller=_as_owner(place))
        if status != 200 or not body.get('created'):
            raise RuntimeError(f"the world's share for {side}: {status} {body}")
        found = set(re.findall(r'shr_[0-9a-f]{32}', json.dumps(body)))
        if len(found) != 1:
            raise RuntimeError(f"the world's share for {side} answers no one share id: {body}")
        shares[side] = found.pop()
    return shares


def _signed(project_id: str, doc_id: str, *, workspace: Any) -> str:
    """A signed URL of the place's object (its workspace id in it, never another's)."""
    return f'https://cdn.example/{workspace.ws if workspace else "-"}/{project_id}/{doc_id}?Signature=s'


def _avatar(persona: dict, _bucket: str | None = None, project_id: str | None = None, *, workspace: Any) -> dict:
    """The avatar generator without the image model: a URL of the place's."""
    return {'avatar_url': _signed(project_id or '', persona['persona_id'], workspace=workspace),
            'avatar_prompt': f"prompt for {persona.get('name', '')}"}


def _cognito_user(sub: str) -> dict:
    username = sub.removeprefix('sub-')
    return {'Username': username, 'Enabled': True,
            'Attributes': [{'Name': 'sub', 'Value': sub}, {'Name': 'email', 'Value': f'{username}@example.com'}]}


#: Every account of the deployment's one user pool: the places' members and the deployment's own (the directory the
#: picker searches holds them all, so a picker that does not keep to the place's members shows another's).
_ACCOUNTS = sorted({*PLACES['A'].members, *PLACES['B'].members, PLACES['deployment'].owner,
                    PLACES['deployment'].member, PLACES['deployment'].newcomer})


def _list_users(**params: Any) -> dict:
    """Cognito ListUsers for the projects API's picker and add (a sub, or a username or email prefix)."""
    _field, _, value = params.get('Filter', '').partition(' ')
    if '"' in value:
        wanted = value.split('"')[1]
        subs = [sub for sub in _ACCOUNTS if wanted in (sub, sub.removeprefix('sub-'))
                or sub.removeprefix('sub-').startswith(wanted)]
        return {'Users': [_cognito_user(sub) for sub in subs]}
    return {'Users': [_cognito_user(sub) for sub in _ACCOUNTS]}


def _patch_doubles(stack: ExitStack, s3: Any, workspaces: Any) -> dict[str, MagicMock]:
    """The routes' outside world: the workers a start invokes (one recorder), the state machines research and a
    document run on, the model, signed URLs and the avatar image."""
    import feedback_form_handler
    import projects
    import projects_handler
    from shared import assist_jobs, product_source_routes

    invoke = MagicMock(name='invoke_lambda_async')
    for module in (projects_handler, assist_jobs, product_source_routes):
        stack.enter_context(patch.object(module, 'invoke_lambda_async', invoke))
    machines = MagicMock(name='stepfunctions')
    # projects_handler's own name for boto3 (its only client is the state machines'), never the module's.
    stack.enter_context(patch.object(projects_handler, 'boto3', MagicMock(**{'client.return_value': machines})))
    model = MagicMock(name='converse', return_value='{}')
    stack.enter_context(patch('shared.converse.converse', model))
    stack.enter_context(patch.object(projects, 'get_s3_client', return_value=s3))
    stack.enter_context(patch('shared.aws.get_s3_client', return_value=s3))
    stack.enter_context(patch('shared.cloudfront_signing.sign_url', lambda url: f'{url}?Signature=s'))
    stack.enter_context(patch.object(projects, 'prototype_signed_url', _signed))
    stack.enter_context(patch.object(projects_handler, 'prototype_draft_signed_url', _signed))
    stack.enter_context(patch.object(projects, 'get_workspaces_table', return_value=workspaces))
    stack.enter_context(patch.object(feedback_form_handler, 'get_workspaces_table', return_value=workspaces))
    stack.enter_context(patch.object(projects, '_generate_persona_avatar', _avatar))
    return {'invoke': invoke, 'stepfunctions': machines, 'model': model}


def _patch_routers(stack: ExitStack, table: Any, workspaces: Any) -> None:
    """The tables the routers under the projects API read through getters of their own (S2): the document review
    routes' (comments, shares; the reviewer routes' workspace status, a fresh cache, the board's pool), the Product
    tab's routers', the library's and the copy routes', the grounding and the Validate routes' (and Validate's bucket)."""
    from shared import document_review_routes
    from shared.ws_repo import WorkspaceStatusCache

    stack.enter_context(patch.object(document_review_routes, 'get_projects_table', return_value=table))
    stack.enter_context(patch.object(document_review_routes, 'get_workspaces_table', return_value=workspaces))
    stack.enter_context(patch.object(document_review_routes, '_STATUSES', WorkspaceStatusCache()))
    stack.enter_context(patch.dict('os.environ', {'BOARD_USER_POOL_ID': BOARD_POOL}))
    _patch_product_routers(stack, table)
    from shared import (
        company_personas_routes,
        persona_copy_routes,
        persona_grounding_routes,
        project_validation_routes,
    )

    # The library's and the copy routes' table (each bound to a getter of its own at import).
    stack.enter_context(patch.object(company_personas_routes, 'projects_table', return_value=table))
    stack.enter_context(patch.object(persona_copy_routes, '_table', return_value=table))
    aggregates = boto3.resource('dynamodb', region_name='us-east-1').Table('aggregates')
    feedback = boto3.resource('dynamodb', region_name='us-east-1').Table('feedback')
    s3 = boto3.client('s3', region_name='us-east-1')
    for module in (persona_grounding_routes, project_validation_routes):
        stack.enter_context(patch.object(module, 'get_projects_table', return_value=table))
        stack.enter_context(patch.object(module, 'get_aggregates_table', return_value=aggregates))
        stack.enter_context(patch.object(module, 'get_feedback_table', return_value=feedback))
    stack.enter_context(patch.object(project_validation_routes, 'get_s3_client', return_value=s3))


def _patch_product_routers(stack: ExitStack, table: Any) -> None:
    """The Product tab's routers (sources, proposals): their tables, the bucket and the source worker's invoke, and
    a URL source's address lookup answered with one public address (no network)."""
    from shared import product_proposal_routes, product_source_routes, product_source_worker, product_sources

    s3 = boto3.client('s3', region_name='us-east-1')
    aggregates = boto3.resource('dynamodb', region_name='us-east-1').Table('aggregates')
    stack.enter_context(patch.object(product_sources, 'get_projects_table', return_value=table))
    stack.enter_context(patch.object(product_sources, 'get_s3_client', return_value=s3))
    stack.enter_context(patch.object(product_source_worker, 'get_s3_client', return_value=s3))
    stack.enter_context(patch.object(product_source_routes, 'get_aggregates_table', return_value=aggregates))
    stack.enter_context(patch.object(product_proposal_routes, 'get_projects_table', return_value=table))
    stack.enter_context(patch.object(product_proposal_routes, 'get_aggregates_table', return_value=aggregates))
    stack.enter_context(patch('shared.url_policy.socket.getaddrinfo', lambda *_a, **_k: [
        (2, 1, 6, '', ('93.184.216.34', 0))]))


@dataclass(frozen=True)
class _Seeded:
    """What the projects world's first build in this process left once seeded: its tables and bucket, each place's
    share id (minted, so a restored world answers the same ones), and when (``_clock``)."""

    state: MotoState
    shares: dict[str, str]
    at: float


#: The projects world as last seeded in this process (empty until then): every later world restores it instead of
#: seeding through the API again (moto_state.py), about 1.5 s a world.
_SEEDED: list[_Seeded] = []
#: How long a seeded world may be restored, in seconds: a third of a voice session's connect window. The seeded
#: sessions are minted, and a read of one whose ``connect_by`` (its mint plus CONNECT_SECONDS and
#: CONNECT_SKEW_SECONDS, 70 s) has passed ends it and takes it out of the live set: a write no fresh world's read
#: makes. Reseeding this often costs one seeding (about 1.5 s) per 23 s of a worker's time.
_SEEDED_MAX_AGE = (voice_sessions.CONNECT_SECONDS + voice_sessions.CONNECT_SKEW_SECONDS) / 3
#: The world's tables, in the order ``_new_stores`` and ``_restored_stores`` answer them.
_TABLES = ('projects', 'workspaces', 'jobs', 'aggregates', 'feedback', 'participants')
#: The clock a seeded world's age is read on (its own name, so a test can move it without moving every module's).
_clock = time.monotonic


def _fresh_seed() -> _Seeded | None:
    """The kept seeded world, unless there is none or it is older than ``_SEEDED_MAX_AGE``."""
    if _SEEDED and _clock() - _SEEDED[0].at < _SEEDED_MAX_AGE:
        return _SEEDED[0]
    return None


def _seed_stores(s3: Any, table: Any, workspaces: Any, jobs: Any, aggregates: Any, feedback: Any,
                 participants: Any) -> None:
    """Every row and object the places hold before a request, written straight to the stores."""
    places = [PLACES['A'], PLACES['B'], PLACES['deployment']]
    _seed_workspace(workspaces, WS_A, f'{A_MARK.title()} Outfitters', A_MARK, PLACES['A'].members)
    _seed_workspace(workspaces, WS_B, f'{B_MARK.title()} Bikes', B_MARK, PLACES['B'].members)
    # The review A's persona cites but must never reach: in B's partition, and the deployment's (a read that fell
    # back to the deployment on a miss would bring its text in).
    feedback.put_item(Item=_review(PLACES['B'], CITED_ELSEWHERE_REVIEW, f"{B_MARK} customers who were never A's"))
    feedback.put_item(Item=_review(PLACES['deployment'], CITED_ELSEWHERE_REVIEW,
                                   f"{DEPLOYMENT_MARK} customers who were never A's"))
    for place in places:
        _seed_project(table, place)
        _seed_work(jobs, table, place, s3)
        _seed_library(table, jobs, place)
        _seed_board(aggregates, place)
        _seed_prototype(s3, table, jobs, aggregates, place)
        feedback.put_item(Item=_review(place))
    # A project's delete requires voc-participants before its fence (7.558.00) and removes its links there.
    for place in places:
        _seed_shared_stores(table, participants, place)


def _new_stores() -> tuple[Any, ...]:
    """The world's empty bucket and tables (``_TABLES``)."""
    from shared.indexes import PROJECTS_BY_TYPE_INDEX
    from shared.test.moto_tables import create_feedback_table_by_date_and_id

    boto3.client('s3', region_name=REGION).create_bucket(Bucket=RAW_BUCKET)
    builders = {'projects': lambda name: pk_sk_table(name, gsi1_index=PROJECTS_BY_TYPE_INDEX),
                'feedback': create_feedback_table_by_date_and_id,
                'participants': lambda name: pk_sk_table(name, gsi1_index='gsi1')}
    return tuple(builders.get(name, pk_sk_table)(name) for name in _TABLES)


def _restored_stores(seeded: _Seeded) -> tuple[Any, ...]:
    """The first build's tables (``_TABLES``) and bucket put back, a copy."""
    restore(seeded.state)
    dynamodb = boto3.resource('dynamodb', region_name=REGION)
    return tuple(dynamodb.Table(name) for name in _TABLES)


@contextmanager
def projects_world(lambda_context: Any) -> Generator[World]:
    import product_context
    import projects
    import projects_handler
    from shared import assist_jobs, persona_feedback_preview, project_request_scope, request_workspace
    from shared import jobs as job_store
    from shared.workspace import MembershipCache

    cognito = MagicMock()
    cognito.list_users.side_effect = _list_users
    seeded = _fresh_seed()
    with ExitStack() as stack:
        stack.enter_context(mock_aws())
        stack.enter_context(patch.dict('os.environ', {
            'WORKSPACES_TABLE': 'workspaces', 'PROJECTS_TABLE': 'projects', 'RAW_DATA_BUCKET': RAW_BUCKET,
            'RESEARCH_STATE_MACHINE_ARN': 'arn:aws:states:us-east-1:123456789012:stateMachine:research',
            'DOCUMENT_STATE_MACHINE_ARN': 'arn:aws:states:us-east-1:123456789012:stateMachine:docs',
            'ASSIST_WORKER_FUNCTION': 'voc-projects-assist', 'AGGREGATES_TABLE': 'aggregates',
            'PIN_SUBMIT_API_BASE': 'https://abcdefghij.execute-api.us-east-1.amazonaws.com/v1',
            'AVATARS_CDN_URL': 'https://cdn.example/avatars'}))
        # The raw-data bucket: prototypes and drafts, and what a project's or a document's delete sweeps.
        s3 = boto3.client('s3', region_name=REGION)
        stack.enter_context(patch.object(project_request_scope, 'RESOLVE', True))
        stack.enter_context(patch.object(request_workspace, '_MEMBERSHIPS', MembershipCache()))
        if seeded is None:
            table, workspaces, jobs, aggregates, feedback, participants = stores = _new_stores()
            _seed_stores(s3, *stores)
        else:
            table, workspaces, jobs, aggregates, feedback, participants = _restored_stores(seeded)
        stack.enter_context(patch.object(request_workspace, 'cached_table', lambda *_: workspaces))
        stack.enter_context(patch.object(projects, 'projects_table', table))
        # product_context.py holds the projects table it read at import.
        stack.enter_context(patch.object(product_context, 'projects_table', table))
        stack.enter_context(patch.object(projects, '_get_cognito_client', lambda: cognito))
        stack.enter_context(patch.object(projects, 'get_participants_table', return_value=participants))
        for module in (projects, projects_handler, assist_jobs, job_store):
            stack.enter_context(patch.object(module, 'get_jobs_table', return_value=jobs))
        for module in (projects, projects_handler):
            stack.enter_context(patch.object(module, 'get_aggregates_table', return_value=aggregates))
        stack.enter_context(patch.object(projects, 'feedback_table', feedback))
        stack.enter_context(patch.object(persona_feedback_preview, '_cache', OrderedDict()))
        stack.enter_context(patch.object(persona_feedback_preview, '_index_counts', {}))
        _patch_routers(stack, table, workspaces)
        doubles = {'cognito': cognito, **_patch_doubles(stack, s3, workspaces)}
        call = _caller(projects_handler, lambda_context, projects=table)
        doubles['agentcore'] = _patch_voice(stack, table, aggregates, feedback, s3,
                                            _voice_ids() if seeded is None else [])
        if seeded is None:
            _seed_voice(call, table)
            shares = _seed_shares(call)
            seeded = _Seeded(state=capture(), shares=shares, at=_clock())
            _SEEDED[:] = [seeded]
        shares = seeded.shares
        yield World(call=call, doubles=doubles,
                    deployment_mark=DEPLOYMENT_MARK, b_values=fixed_values(PLACES['B']) | {shares['B']},
                    deployment_values=fixed_values(PLACES['deployment']) | {shares['deployment']})
