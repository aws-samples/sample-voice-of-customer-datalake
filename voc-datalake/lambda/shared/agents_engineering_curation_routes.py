"""A person's curation of what the agents read (8.00.00, G204; included by ``api/agents_handler.py``): a connection's
accepted skill version promoted to the shared skill, and a person's edit of a knowledge pack.

    POST /agents/engineering/skills/<role>/versions/<version>/promote?connection=<id>
         {expected_shared, instructions, examples, summary, reason?}       -> 201 {connection, role, version, event,
                                                                                    announcement}
    POST /agents/engineering/knowledge/<connection>/<package>/versions/<version>/edit
         {edits: [{kind, claim, citations?, subject?, replaces?}]}         -> 201 {connection, version}

**Promote** (engineering/skills/actions.py ``SkillActions.promote`` over ``SkillStore.promote_version``): the shared
skill's next version, written from the connection's accepted version with the administrator's own text (the store
refuses one that copies the connection's lines: the shared skill every connection reads names no repository),
PROPOSED, never applied: an administrator accepts it as any other proposal (``…/versions/<n>/accept`` with no
``connection``). Seeding is the template's adoption (``…/skills/<role>/template/adopt``), a proposal as well.

**Edit** (engineering/knowledge/store.py ``PackStore.edit``): the administrator's claims on top of ``version``, each
one added or in the place of the claim it ``replaces`` (its id), held to the bar of a mapped claim (one safe line,
citations of the connection's repository only: knowledge/reduce.py ``apply_edits``), published as the package's next
version, a DRAFT whose author is the administrator, built from the same commit as ``version`` (its provenance: who,
when, ``reason`` ``edit``, its base). It is approved as any draft (``…/approve``); the next refresh keeps its edits.

Administrators of the request's scope only, acting for themselves (the engineering gate), 404 while the engineering
agents are off; each write recorded in the scope's engineering audit (shared/engineering_audit.py: the ids,
never the text); 409 when what the screen read changed, 503 when a store cannot be read or written.
"""
from __future__ import annotations

import os
import re
from collections.abc import Mapping
from typing import Any, Final

from aws_lambda_powertools.event_handler.api_gateway import Router
from botocore.exceptions import BotoCoreError, ClientError

from shared import engineering_agent_runs as eng_runs
from shared.agents_store import require_agents_table
from shared.engineering_agents import engineering_client_and_table, require_engineering_on
from shared.engineering_audit import audited
from shared.engineering_gate import require_engineering_admin
from shared.exceptions import AuthorizationError, ConflictError, NotFoundError, ServiceUnavailableError, ValidationError
from shared.logging import logger, tracer
from shared.project_access import Caller
from shared.request_body import json_object_body
from shared.route_answers import json_response

__all__ = ['app']

#: The most claims one edit takes.
MAX_EDITS: Final = 20
#: A claim's id (knowledge/notes.py ``Note.id``).
CLAIM_ID: Final = re.compile(r'[0-9a-f]{16}\Z')
NOT_SAVED: Final = 'the change could not be saved: read it again and retry'
_STATUSES: Final = {'invalid': ValidationError, 'not_found': NotFoundError, 'forbidden': AuthorizationError,
                    'conflict': ConflictError, 'unavailable': ServiceUnavailableError}
#: The hosts a connection's repository lives on (engineering/connectors: gitlab.com is GitLab's one host).
WEB_HOSTS: Final = {'github': 'github.com', 'gitlab': 'gitlab.com'}

app = Router()


def _admin() -> Caller:
    require_engineering_on()
    return require_engineering_admin(app.current_event.raw_event)


def _refused(error: Exception) -> Exception:
    """A store's refusal as the answer it is (its ``kind``), else a 400."""
    return _STATUSES.get(str(getattr(error, 'kind', 'invalid')), ValidationError)(str(error)[:500])


# --- a skill's promotion --------------------------------------------------------------------------------------------


@app.post('/agents/engineering/skills/<role>/versions/<version>/promote')
@tracer.capture_method(capture_response=False)
def promote_engineering_skill_version(role: str, version: str):
    """``?connection=<id>`` ``{expected_shared, instructions, examples, summary, reason?}`` → 201: the module's doc."""
    caller = _admin()
    from engineering.knowledge.store import Actor
    from engineering.skills.actions import SkillActions
    from engineering.skills.model import SkillError
    from engineering.skills.store import SkillStore

    connection = (app.current_event.query_string_parameters or {}).get('connection') or ''
    client, table = engineering_client_and_table()
    actions = SkillActions(SkillStore(client, table), Actor(caller.subject, 'person', admin=True))
    body = json_object_body(app)
    ids = {'connection': '', 'role': role, 'source_connection': connection, 'source_version': version}
    try:
        answer = audited(require_agents_table(), 'skill.promote', by=caller.subject, ids=ids,
                         write=lambda: actions.promote(connection, role, version, body), refusals=(SkillError,))
    except SkillError as refused:
        raise _refused(refused) from None
    except (ClientError, BotoCoreError) as exc:
        logger.exception('engineering: a skill promotion failed')
        raise ServiceUnavailableError('the skill version could not be saved: read it again and retry') from exc
    logger.info('engineering: a connection\'s skill version promoted to the shared skill',
                extra={'role': role, 'version': answer['version'].get('version')})
    return json_response(201, answer)


# --- a knowledge pack's edit ----------------------------------------------------------------------------------------


def _rules(connection: str) -> Any:
    """What the edit's citations may name: the stored connection's repository (any of its paths, commits and review
    comments); 404 for a connection not stored."""
    from engineering.knowledge.notes import CitationRules
    row = eng_runs.connection_row(require_agents_table(), connection)
    if row is None:
        raise NotFoundError('no stored connection of that id')
    host = eng_runs.connection_host(row)
    if host not in WEB_HOSTS:
        raise ValidationError('the connection\'s host takes no knowledge pack edits')
    return CitationRules('gitlab' if host == 'gitlab' else 'github',
                         f'https://{WEB_HOSTS[host]}/{row.get("repository", "")}')


def _edits(body: Mapping[str, Any], package: str, author: str) -> list[Any]:
    """The body's claims as the pack's edits, each authored by the administrator (the store checks the rest)."""
    from engineering.knowledge.notes import KINDS, Note
    from engineering.knowledge.reduce import Edit
    if set(body) != {'edits'} or not isinstance(body['edits'], list) or not 0 < len(body['edits']) <= MAX_EDITS:
        raise ValidationError(f'the body is {{edits: [{{kind, claim, citations?, subject?, replaces?}}]}}, 1-{MAX_EDITS}')
    edits = []
    for item in body['edits']:
        if not isinstance(item, Mapping) or set(item) - {'kind', 'claim', 'citations', 'subject', 'replaces'}:
            raise ValidationError('an edit is {kind, claim, citations?, subject?, replaces?}')
        kind, claim, citations = item.get('kind'), item.get('claim'), item.get('citations', [])
        subject, replaces = item.get('subject', ''), item.get('replaces', '')
        if kind not in KINDS:
            raise ValidationError(f'an edit\'s kind is one of {list(KINDS)}')
        if not isinstance(claim, str) or not isinstance(subject, str):
            raise ValidationError('an edit\'s claim and subject are text')
        if not isinstance(citations, list) or not all(isinstance(c, str) for c in citations):
            raise ValidationError('an edit\'s citations are a list of texts')
        if not isinstance(replaces, str) or (replaces and not CLAIM_ID.fullmatch(replaces)):
            raise ValidationError('replaces is the id of the claim the edit takes the place of')
        edits.append(Edit(Note(str(kind), package, claim, tuple(citations), subject, author), replaces))
    return edits


@app.post('/agents/engineering/knowledge/<connection_id>/<package>/versions/<version>/edit')
@tracer.capture_method(capture_response=False)
def edit_engineering_knowledge_version(connection_id: str, package: str, version: str):
    """``{edits}`` → 201 ``{connection, version}``: the new draft (the module's doc)."""
    caller = _admin()
    from urllib.parse import unquote

    from engineering.knowledge.store import Actor, PackError, PackStore
    from engineering.skills.views import VERSION_NUMBER
    from engineering.workspace.layout import CONNECTION, LayoutError, decode_package
    from engineering.workspace.store import WorkspaceStore
    from shared.aws import get_s3_client
    from shared.engineering_scope import current_scope

    if not CONNECTION.fullmatch(connection_id) or not VERSION_NUMBER.fullmatch(version):
        raise NotFoundError('no such connection or version')
    try:
        path = decode_package(unquote(package))
    except LayoutError:
        raise NotFoundError('no such package: name it in the workspace layout\'s encoding (the root is =2E)') from None
    edits, rules = _edits(json_object_body(app), path, caller.subject), _rules(connection_id)
    client, table = engineering_client_and_table()
    packs = PackStore(client, table, WorkspaceStore(get_s3_client(), os.environ.get('ENGINEERING_WORKSPACE_BUCKET', ''),
                                                    denied_is_missing=True))
    editor = Actor(caller.subject, 'person', admin=True)
    ids = {'connection': connection_id, 'package': path, 'version': version}
    try:
        drafted = audited(require_agents_table(), 'knowledge.edit', by=caller.subject, ids=ids,
                          write=lambda: packs.edit(current_scope(), connection_id, path, int(version), edits, editor,
                                                   rules), refusals=(PackError, LayoutError))
    except (PackError, LayoutError) as refused:
        raise _refused(refused) from None
    except (ClientError, BotoCoreError) as exc:
        logger.exception('engineering: a knowledge pack edit failed')
        raise ServiceUnavailableError(NOT_SAVED) from exc
    logger.info('engineering: a knowledge pack edited by a person',
                extra={'connection_id': connection_id, 'base': int(version), 'version': drafted.version})
    return json_response(201, {'connection': connection_id, 'version': drafted.view()})
