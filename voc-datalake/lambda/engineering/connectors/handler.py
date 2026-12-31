"""The broker's Lambda function URL (IAM authentication; docs/autonomous-engineering.md, "Repository connectors").

POST ``{"operation": ..., "args": {...}}``; the caller comes from the request's IAM identity (``identity``), never
from the body. Status codes: 200 with ``{"result": ...}``; 400 a body the broker cannot read; 403 a caller that is
not an agent, or a role that may not make the operation; 404 a read of what the repository does not have; 409 a
refusal for the run's, the dial's or the board's state, or a host state other than the checked one (the branch
moved, another tree); 422 a refusal by the write rules or of the submitted patch; 502 a host error; 503 no
repository connection, the run's records or the way of working unreadable for now, or the host rate limiting (with
``Retry-After``). Every refusal carries ``{"error": <plain reason>}``.

The broker's connector: the GitHub and GitLab clients (``github.GitHubHost``, ``gitlab.GitLabHost``, each connection on
its own host's: ``router.HostRouter``) over the connections' SSM credentials, once the stack names their prefix; with the engineering table, the workspace bucket and the aggregates table named too, the
run's record and the board's GO ledger (``records.RunRecords``), the submitted patch's reader
(``patches.WorkspacePatches``) and the dial (``dial.WaysOfWorking``), and, with voc-agents named
(``ENGINEERING_CONNECTIONS_TABLE``), the connections' CI attestations (``records.RunRecords.attested``; without it no
run is attested, so every push and pull request is refused). Without them, ``hosts.UNCONNECTED`` stands in and every permitted operation answers 503.

Nothing from the body is logged or echoed (it may hold a bundle, a comment, or a token pasted by mistake): the log
line has the operation, the caller's role, run and agent index, and the status.

``reactions`` (7.10.00, ``{"run_id"}``) is voc-engineering-runtime's alone: its execution role in the session named
after its function (``ENGINEERING_RUNTIME_ROLE_NAME``, ``ENGINEERING_RUNTIME_FUNCTION_NAME``), checked as an agent's
identity is; an agent asking for it is refused 403, and the runtime asking for any other operation is too. ``head``
(7.47.00, ``{"connection", "repository", "branch", "issue"?}``) is voc-engineering-start's alone, admitted the same
way (``ENGINEERING_START_ROLE_NAME``, ``ENGINEERING_START_FUNCTION_NAME``), and so is ``push_approved_docs`` (7.52.00,
``{connection, repository, default_branch, kind, digest, requested_by, draft?}``: the approved docs' pull request, its
refusals' answers carrying a ``code`` beside the reason: ``human_driven``, ``not_approved``, ``digest_mismatch``). An
agent's ``read`` of kind ``tenets`` (7.52.00, ``{"kind": "tenets", "target": "accepted"}``) answers its run's
connection's accepted tenets from the store; the approved docs' reader and their claims are wired with the engineering
table and the workspace bucket (``records.ApprovedDocsRecords``, ``records.DocsClaims``).

Since 7.57.00 ``open_upstream_pr`` (``{branch}``, the PR author's alone) offers a fork's run's upstream pull request,
one click away, and ``open_or_update_draft_pr``'s answer carries its outcome on a fork (``upstream``); the connection's
kind and a fork's upstream are read from its credential (``github_upstream.GitHubUpstream``), and the upstream pull
requests' records written with the claims' attributes (``upstream_records.UpstreamRecords``).

Since 7.60.00 a fine-grained connection's write token is read from its own path (``ENGINEERING_TOKEN_PARAMETER_PREFIX``,
``/[<prefix>-]voc/engineering-token/``: ``credentials.WriteTokens``), which only this function is told and granted; a
deployment that names none refuses every push and pull request on such a connection (503). A write the token was
refused (403) answers 409 with ``code: token_cannot_write``, one it was not accepted for (7.63.00: 401 or 404, the token to
replace) 409 with ``code: token_not_accepted``.
"""
from __future__ import annotations

import base64
import binascii
import json
import os
import re
import time
from collections.abc import Callable, Mapping
from functools import lru_cache
from typing import Any, Final

from botocore.exceptions import BotoCoreError, ClientError

from engineering.connectors.broker import Broker, DocsRequest, NotNow, NotPermitted
from engineering.connectors.connections import CONNECTION_ID, PARAMETER_PREFIX_ENV, WRITE_TOKENS_PREFIX_ENV
from engineering.connectors.credentials import ParameterStoreCredentials, WriteTokens
from engineering.connectors.dial import WaysOfWorking
from engineering.connectors.github import GitHubHost
from engineering.connectors.gitlab import GitLabHost
from engineering.connectors.hosts import (
    NO_CONNECTION,
    OBJECT_ID,
    UNCONNECTED,
    WRITE_READY_BY,
    WRITE_RESERVE_SECONDS,
    CommentTarget,
    Conflict,
    Connector,
    HostBusy,
    HostError,
    InvalidTarget,
    NoConnection,
    NotFound,
    ReadKind,
    Unavailable,
    remaining_until,
)
from engineering.connectors.identity import (
    HEAD,
    LABEL_ISSUE,
    OPEN_OR_UPDATE_DRAFT_PR,
    OPEN_UPSTREAM_PR,
    POST_COMMENT,
    PUSH_APPROVED_DOCS,
    PUSH_BUNDLE,
    REACTIONS,
    READ,
    RUNTIME_ROLE,
    START_ROLE,
    TENETS_READ,
    Caller,
    UnknownCaller,
    caller_from_event,
    own_account,
    runtime_caller_from_event,
)
from engineering.connectors.patches import WorkspacePatches
from engineering.connectors.records import ApprovedDocsRecords, DocsClaims, RunRecords, WriteClaims
from engineering.connectors.router import HostRouter
from engineering.connectors.upstream_records import UpstreamRecords
from engineering.connectors.write_policy import WriteRefused
from engineering.freeze import write_refusal
from engineering.run_pages import FRONTEND_URL_ENV, RunPages
from engineering.runtime.interface import MAX_ATTEMPT
from engineering.workspace.store import WorkspaceStore
from shared.engineering_agents import ENGINEERING_TABLE_ENV
from shared.engineering_run_scopes import RunScopeError, scope_of_run_here
from shared.engineering_scope import (
    ENGINEERING_SCOPE,
    ENGINEERING_WORKSPACE_BUCKET_ENV,
    SCOPE_FIELD,
    is_scope,
    use_scope,
)
from shared.invocation_cost import instrumented_handler
from shared.logging import logger

#: The agent roles' IAM role names, ``{role}`` standing for the role (set by lib/stacks/engineering-broker.ts).
ROLE_NAME_PATTERN_ENV: Final = 'AGENT_ROLE_NAME_PATTERN'
#: A Lambda function URL takes at most 6 MB of request; a body over that is not one the broker reads.
MAX_BODY_CHARS: Final = 6 * 1024 * 1024
MAX_TEXT: Final = 65_536
MAX_NAME: Final = 1024
_READ_KINDS: Final[Mapping[str, ReadKind]] = {
    'file': 'file', 'history': 'history', 'issue': 'issue', 'pull_request': 'pull_request',
    # (8.00.00, G248: a page of the repository's pull requests, a map's pr_pages/<n> shard)
    'pull_requests': 'pull_requests',
    # (8.00.00: a page of the changed files of the pull request the run reviews, a map's pr_files/<n> shard)
    'pull_request_files': 'pull_request_files'}
_COMMENT_TARGETS: Final[Mapping[str, CommentTarget]] = {'issue': 'issue', 'pull_request': 'pull_request'}
#: The stores the run's record, the GO ledger, the patches and the dial live in (set by engineering-broker.ts).
TABLE_ENV: Final = ENGINEERING_TABLE_ENV
BUCKET_ENV: Final = ENGINEERING_WORKSPACE_BUCKET_ENV   # (shared/engineering_scope.py's, one home)
AGGREGATES_ENV: Final = 'AGGREGATES_TABLE'
#: voc-agents, where the connections' CI attestations are (records.py ``attested``; unnamed: never attested). The
#: broker's own name for it: the Agents API's ``AGENTS_TABLE`` (shared/agents_store.py) is the table the broker reads of
#: only the attestations' partitions.
CONNECTIONS_TABLE_ENV: Final = 'ENGINEERING_CONNECTIONS_TABLE'
#: voc-engineering-runtime's execution role and function names (engineering-reactions.ts): the one caller besides the
#: agents, for the reactions read alone (identity.py ``runtime_caller_from_event``). Unset: no runtime is admitted.
RUNTIME_ROLE_NAME_ENV: Final = 'ENGINEERING_RUNTIME_ROLE_NAME'
RUNTIME_FUNCTION_ENV: Final = 'ENGINEERING_RUNTIME_FUNCTION_NAME'
#: voc-engineering-start's execution role and function names (engineering-start.ts, 7.47.00): the ``head`` read alone.
#: Unset: no start is admitted.
START_ROLE_NAME_ENV: Final = 'ENGINEERING_START_ROLE_NAME'
START_FUNCTION_ENV: Final = 'ENGINEERING_START_FUNCTION_NAME'


class BadRequest(Exception):
    """The body is not a request the broker reads; the message says what is wrong, without echoing it."""


#: Under the function URL's 6 MB response limit, with room for the headers: JSON escaping and a pull request's
#: combined thread pages can make an answer larger than the client's per-response cap.
MAX_ANSWER_BYTES: Final = 5_500_000


def _response(status: int, payload: Mapping[str, object], retry_after: int | None = None) -> dict[str, Any]:
    headers = {'Content-Type': 'application/json'}
    if retry_after is not None:
        headers['Retry-After'] = str(retry_after)
    body = json.dumps(payload)
    if len(body.encode()) > MAX_ANSWER_BYTES:
        return {'statusCode': 502, 'headers': {'Content-Type': 'application/json'},
                'body': json.dumps({'error': 'The answer is larger than the broker returns; read a smaller page.'})}
    return {'statusCode': status, 'headers': headers, 'body': body}


def _request(event: Mapping[str, object]) -> tuple[str, dict[str, object], object]:
    """The operation, its args and the scope the body names (``SCOPE_FIELD``, None when it names none: 8.00.00, the
    start's and the runtime's calls in a workspace's run, ``reactions_broker.signed_call``)."""
    raw = event.get('body')
    if not isinstance(raw, str) or not raw or len(raw) > MAX_BODY_CHARS:
        raise BadRequest('The request needs a JSON body of at most 6 MB.')
    try:
        if event.get('isBase64Encoded') is True:
            raw = base64.b64decode(raw, validate=True).decode('utf-8')
        parsed = json.loads(raw)
    except (binascii.Error, UnicodeDecodeError, ValueError):
        raise BadRequest('The body is not JSON.') from None
    if not isinstance(parsed, dict) or not {'operation', 'args'} <= set(parsed) <= {'operation', 'args', SCOPE_FIELD}:
        raise BadRequest('The body is {"operation": ..., "args": {...}} and nothing else.')
    operation, args = parsed['operation'], parsed['args']
    if not isinstance(operation, str) or operation not in _OPERATIONS:
        raise BadRequest(f'The operation is one of {", ".join(sorted(_OPERATIONS))}.')
    if not isinstance(args, dict):
        raise BadRequest('The args are a JSON object.')
    return operation, args, parsed.get(SCOPE_FIELD)


def _scope_for(caller: Caller, args: Mapping[str, object], named: object,
               scope_of: Callable[[str], str] | None) -> str:
    """The engineering scope the call acts in (8.00.00): voc-engineering-start's, the one its body names (the start
    runs in the scope the Agents API resolved; none: the deployment's own); an agent's, its run's own (its routing row,
    by the run its session names: an agent never names one); the runtime's, the run its reactions read names, which its
    body's scope, when named, must be. ``scope_of`` None: the deployment's own (a broker with no table)."""
    if caller.role == START_ROLE:
        if named is None:
            return ENGINEERING_SCOPE
        if not is_scope(named) or not isinstance(named, str):
            raise BadRequest(f'{SCOPE_FIELD} is default or a workspace id.')
        return named
    if named is not None and caller.role != RUNTIME_ROLE:
        raise BadRequest('An agent names no workspace: its run says which.')
    run_id = caller.run_id or args.get('run_id')
    if scope_of is None or not isinstance(run_id, str) or not _RUN_ID.fullmatch(run_id):
        return ENGINEERING_SCOPE   # (a malformed run id is the operation's own refusal)
    scope = scope_of(run_id)
    if named is not None and named != scope:
        raise BadRequest('The run is not in the workspace the request names.')
    return scope


def _keys(args: Mapping[str, object], required: set[str], optional: frozenset[str] = frozenset()) -> None:
    keys = set(args)
    if not required <= keys or not keys <= required | optional:
        expected = ', '.join(sorted(required)) + (f' (and optionally {", ".join(sorted(optional))})' if optional else '')
        raise BadRequest(f'The args are exactly: {expected}.')


def _text(args: Mapping[str, object], key: str, limit: int) -> str:
    value = args.get(key)
    if not isinstance(value, str) or not value or len(value) > limit:
        raise BadRequest(f'{key} is a non-empty string of at most {limit} characters.')
    return value


def _choice[T](args: Mapping[str, object], key: str, choices: Mapping[str, T]) -> T:
    value = args.get(key)
    if not isinstance(value, str) or value not in choices:
        raise BadRequest(f'{key} is one of {", ".join(choices)}.')
    return choices[value]


#: A write's optional ``attempt`` (the caller's task attempt, 1 by default): with the caller's run and agent and the
#: operation, the key a write is made once for (broker.py ``_once``). Its bound is the runtime's own (a task's attempts,
#: ``runtime/interface.py`` ``MAX_ATTEMPT``), so every attempt an agent can work at can write.
_ATTEMPT: Final = frozenset({'attempt'})


def _attempt(args: Mapping[str, object]) -> int:
    attempt = args.get('attempt', 1)
    if isinstance(attempt, bool) or not isinstance(attempt, int) or not 0 < attempt <= MAX_ATTEMPT:
        raise BadRequest(f'attempt is a whole number from 1 to {MAX_ATTEMPT}.')
    return attempt


def _read(broker: Broker, caller: Caller, args: Mapping[str, object]) -> dict[str, object]:
    _keys(args, {'kind', 'target'}, frozenset({'cursor'}))
    if args.get('kind') == TENETS_READ:
        # (7.52.00: the run's connection's accepted tenets, from the store: no cursor, no host)
        if args.get('target') != 'accepted' or 'cursor' in args:
            raise BadRequest('A tenets read is {"kind": "tenets", "target": "accepted"}.')
        page = broker.tenets(caller)
        return {'content': page.content, 'next_cursor': None}
    cursor = _text(args, 'cursor', MAX_NAME) if 'cursor' in args else None
    page = broker.read(caller, _choice(args, 'kind', _READ_KINDS), _text(args, 'target', MAX_NAME), cursor)
    return {'content': page.content, 'next_cursor': page.next_cursor}


def _post_comment(broker: Broker, caller: Caller, args: Mapping[str, object]) -> dict[str, object]:
    """``{on, number?, body, attempt?}``: ``{"url"}``. (8.00.00) ``number`` may be left out on a pull request: the
    broker comments on the one the run reviews, from its record; an issue's is named."""
    _keys(args, {'on', 'body'}, _ATTEMPT | {'number'})
    url = broker.post_comment(caller, _choice(args, 'on', _COMMENT_TARGETS), _optional_number(args, 'number'),
                              _text(args, 'body', MAX_TEXT), _attempt(args))
    return {'url': url}


#: The most labels one ``label_issue`` names (a triage's kind and severity).
MAX_LABELS: Final = 2


def _label_issue(broker: Broker, caller: Caller, args: Mapping[str, object]) -> dict[str, object]:
    """``{number, labels, attempt?}`` (the understander's, 7.50.00): ``{"number", "labels"}``, the labels the run's
    first call put on the issue (7.71.02), which the caller compares with its own (7.71.04: no ``set_by``)."""
    _keys(args, {'number', 'labels'}, _ATTEMPT)
    number, labels = args['number'], args['labels']
    if isinstance(number, bool) or not isinstance(number, int) or number < 1:
        raise BadRequest('number is a positive integer.')
    if (not isinstance(labels, list) or not 0 < len(labels) <= MAX_LABELS
            or not all(isinstance(label, str) and 0 < len(label) <= MAX_NAME for label in labels)):
        raise BadRequest(f'labels is a list of 1-{MAX_LABELS} label names.')
    return {'number': number, 'labels': list(broker.label_issue(caller, number, tuple(labels), _attempt(args)))}


def _push_bundle(broker: Broker, caller: Caller, args: Mapping[str, object]) -> dict[str, object]:
    """``{branch, patch, tree_hash, message, attempt?}``: the caller's submitted patch (its workspace key) as one
    commit."""
    _keys(args, {'branch', 'patch', 'tree_hash', 'message'}, _ATTEMPT)
    tree_hash = _text(args, 'tree_hash', MAX_NAME)
    if not OBJECT_ID.fullmatch(tree_hash):
        raise BadRequest('tree_hash is a full git tree id (the one the board\'s GO names).')
    branch = _text(args, 'branch', MAX_NAME)
    pushed = broker.push_bundle(caller, branch, _text(args, 'patch', MAX_NAME), tree_hash,
                                _text(args, 'message', MAX_TEXT), _attempt(args))
    return {'branch': branch, 'tree_hash': pushed}


def _open_or_update_draft_pr(broker: Broker, caller: Caller, args: Mapping[str, object]) -> dict[str, object]:
    """``{branch, title, body, attempt?}``: ``{number, url}``, and on a fork connection (7.57.00) ``upstream``, what
    came of the run's upstream pull request (``{state, upstream?, number?, url?, as?, reason?, compare_url?, title?,
    description?}``: ``link`` keeps the one-click link)."""
    _keys(args, {'branch', 'title', 'body'}, _ATTEMPT)
    ref = broker.open_or_update_draft_pr(caller, _text(args, 'branch', MAX_NAME), _text(args, 'title', MAX_NAME),
                                         _text(args, 'body', MAX_TEXT), _attempt(args))
    return {'number': ref.number, 'url': ref.url, **({'upstream': ref.upstream} if ref.upstream is not None else {})}


def _open_upstream_pr(broker: Broker, caller: Caller, args: Mapping[str, object]) -> dict[str, object]:
    """``{branch}`` (the PR author's, 7.57.00): the run's upstream pull request, ``{state, upstream, number, url, as,
    reason, compare_url, title, description, repeated}`` (opened, or ``link``: its one-click link); a safety check's
    refusal is 409 with its reason, no link, kept on the run's record."""
    _keys(args, {'branch'}, _ATTEMPT)
    _attempt(args)
    return broker.open_upstream_pr(caller, _text(args, 'branch', MAX_NAME))


#: A run id (a ULID), as the runtime's reactions read names the run it asks about.
_RUN_ID: Final = re.compile(r'[0-9A-HJKMNP-TV-Z]{26}')


def _reactions(broker: Broker, caller: Caller, args: Mapping[str, object]) -> dict[str, object]:
    """``{run_id}`` (the runtime's alone): ``{"reactions": <voc-reactions/1> | null}``, null when the run has no
    recorded pull request."""
    _keys(args, {'run_id'})
    run_id = _text(args, 'run_id', MAX_NAME)
    if not _RUN_ID.fullmatch(run_id):
        raise BadRequest('run_id is a run id (a ULID).')
    found = broker.reactions(caller, run_id)
    return {'reactions': None if found is None else found.view()}



def _optional_number(args: Mapping[str, object], key: str) -> int | None:
    """``args[key]`` when it is a whole number from 1 below 2**31, None when left out; ``BadRequest`` otherwise."""
    value = args.get(key)
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int) or not 0 < value < 2 ** 31:
        raise BadRequest(f'{key} is a positive integer.')
    return value


def _head(broker: Broker, caller: Caller, args: Mapping[str, object]) -> dict[str, object]:
    """``{connection, repository, branch, issue?, pull_request?}`` (voc-engineering-start's alone): ``{"commit",
    "issue": {number, state} | null, "pull_request": {number, state, head_commit, base} | null}``, the issue's state
    null when the repository has no such issue, and the pull request null when it has no such pull request (8.00.00,
    a review run's start)."""
    _keys(args, {'connection', 'repository', 'branch'}, frozenset({'issue', 'pull_request'}))
    connection = _text(args, 'connection', MAX_NAME)
    if not CONNECTION_ID.fullmatch(connection):
        raise BadRequest('connection is a connection id.')
    return broker.head(caller, connection, _text(args, 'repository', MAX_NAME), _text(args, 'branch', MAX_NAME),
                       _optional_number(args, 'issue'), _optional_number(args, 'pull_request'))


def _push_approved_docs(broker: Broker, caller: Caller, args: Mapping[str, object]) -> dict[str, object]:
    """``{connection, repository, default_branch, kind, digest, requested_by, draft?}`` (voc-engineering-start's alone,
    7.52.00): ``{pr: {number, url, branch}, kind, version, digest, tree_hash, draft, repeated}``."""
    _keys(args, {'connection', 'repository', 'default_branch', 'kind', 'digest', 'requested_by'},
          frozenset({'draft'}))
    from engineering.knowledge.render_docs import DIGEST, KINDS
    connection = _text(args, 'connection', MAX_NAME)
    if not CONNECTION_ID.fullmatch(connection):
        raise BadRequest('connection is a connection id.')
    kind, digest = args.get('kind'), args.get('digest')
    if kind not in KINDS:
        raise BadRequest('kind is knowledge or tenets.')
    if not isinstance(digest, str) or not DIGEST.fullmatch(digest):
        raise BadRequest('digest is the rendering\'s sha256, 64 hexadecimal characters.')
    # (who asked: the dial reads only a person's subject, so anything else works Human-driven: dial.py)
    person = _text(args, 'requested_by', MAX_NAME)
    draft = args.get('draft', False)
    if not isinstance(draft, bool):
        raise BadRequest('draft is true or false.')
    return broker.push_approved_docs(caller, DocsRequest(
        connection=connection, repository=_text(args, 'repository', MAX_NAME),
        default_branch=_text(args, 'default_branch', MAX_NAME), kind=str(kind), digest=digest, requested_by=person,
        draft=draft))


_OPERATIONS: Final[Mapping[str, Callable[[Broker, Caller, Mapping[str, object]], dict[str, object]]]] = {
    READ: _read,
    POST_COMMENT: _post_comment,
    LABEL_ISSUE: _label_issue,
    PUSH_BUNDLE: _push_bundle,
    OPEN_OR_UPDATE_DRAFT_PR: _open_or_update_draft_pr,
    OPEN_UPSTREAM_PR: _open_upstream_pr,
    REACTIONS: _reactions,
    HEAD: _head,
    PUSH_APPROVED_DOCS: _push_approved_docs,
}


#: Each refusal the broker or the host client raises, and its status: the nearest class in the refusal's MRO.
_REFUSAL_STATUSES: Final[Mapping[type, int]] = {
    NotPermitted: 403, NotNow: 409, Conflict: 409, WriteRefused: 422,
    InvalidTarget: 400, NotFound: 404, HostBusy: 503, Unavailable: 503, HostError: 502,
}


def _refusal(exc: WriteRefused | HostError) -> dict[str, Any]:
    status = next(_REFUSAL_STATUSES[kind] for kind in type(exc).__mro__ if kind in _REFUSAL_STATUSES)
    # (a docs write's refusal names why beside its reason: broker.py ``DocsRefused``)
    code = getattr(exc, 'code', '')
    return _response(status, {'error': exc.reason, **({'code': code} if isinstance(code, str) and code else {})},
                     retry_after=exc.retry_after if isinstance(exc, HostBusy) else None)


#: The operations that write to the code host and record a claim row in voc-engineering: each refused under M3's
#: freeze and after the move while the scope is the deployment's (engineering/freeze.py ``write_refusal``); the reads
#: (``read``, ``reactions``, ``head``) go on.
WRITING_OPERATIONS: Final = frozenset({POST_COMMENT, LABEL_ISSUE, PUSH_BUNDLE, OPEN_OR_UPDATE_DRAFT_PR,
                                       OPEN_UPSTREAM_PR, PUSH_APPROVED_DOCS})


def _answer(event: Mapping[str, object], caller: Caller, broker: Broker,
            scope_of: Callable[[str], str] | None = None) -> tuple[str | None, dict[str, Any]]:
    operation: str | None = None
    try:
        operation, args, named = _request(event)
        try:
            scope = _scope_for(caller, args, named, scope_of)
        except (ClientError, BotoCoreError, RunScopeError):
            logger.exception('broker: the run\'s workspace could not be read')
            return operation, _response(503, {'error': 'The run\'s workspace could not be read: retry.'})
        if operation in WRITING_OPERATIONS and (refused := write_refusal(scope)) is not None:
            return operation, refused   # M3's freeze, the move, or the run's own workspace no longer active
        with use_scope(scope):   # (the run's own workspace: its records, connections and patches there alone)
            return operation, _response(200, {'result': _OPERATIONS[operation](broker, caller, args)})
    except BadRequest as exc:
        return operation, _response(400, {'error': str(exc)})
    except NoConnection:
        return operation, _response(503, {'error': NO_CONNECTION})
    except (WriteRefused, HostError) as exc:
        return operation, _refusal(exc)


def _caller(event: Mapping[str, object], role_name_pattern: str, account: str,
            runtime: tuple[str, str], start: tuple[str, str] = ('', '')) -> Caller | None:
    """An agent of a run, else voc-engineering-runtime (``runtime``: its role's and its function's names), else
    voc-engineering-start (``start``, the same), else None."""
    try:
        return caller_from_event(event, role_name_pattern, account)
    except UnknownCaller:
        pass
    try:
        return runtime_caller_from_event(event, runtime[0], runtime[1], account)
    except UnknownCaller:
        pass
    try:
        return runtime_caller_from_event(event, start[0], start[1], account, role=START_ROLE)
    except UnknownCaller:
        return None


def handle(event: Mapping[str, object], role_name_pattern: str, account: str, broker: Broker,
           runtime: tuple[str, str] = ('', ''), start: tuple[str, str] = ('', ''),
           scope_of: Callable[[str], str] | None = None) -> dict[str, Any]:
    """The function URL's response to ``event``, for callers of ``account`` (the broker's own): an agent of a run,
    or voc-engineering-runtime (``runtime``: its execution role's name and its function's, which Lambda names its
    session after; ``('', '')``: none admitted), or voc-engineering-start (``start``, the same, 7.47.00).
    ``scope_of(run_id)``: a run's own workspace (8.00.00, its routing row; None: the deployment's own)."""
    caller = _caller(event, role_name_pattern, account, runtime, start)
    if caller is None:
        logger.warning('broker call refused', extra={'status': 403})
        return _response(403, {'error': 'The caller is not an engineering agent.'})
    operation, response = _answer(event, caller, broker, scope_of)
    logger.info('broker call', extra={'operation': operation, 'role': caller.role, 'run_id': caller.run_id,
                                      'agent': caller.agent_index, 'status': response['statusCode']})
    return response


def host_router(parameter_prefix: str) -> HostRouter:
    """Both host clients over the connections' SSM credentials under ``parameter_prefix``, each connection served by
    its own host's (the broker's, and the checkout cache's writer's)."""
    store = ParameterStoreCredentials(parameter_prefix)
    return HostRouter(store.stored, GitHubHost(store.get), GitLabHost(store.gitlab))


@lru_cache(maxsize=1)
def broker_for(parameter_prefix: str, table: str = '', bucket: str = '', aggregates: str = '',
               agents: str = '', token_prefix: str = '', frontend_url: str = '') -> Broker:
    """The container's broker (one, so its credentials and tokens stay warm): the GitHub client over the
    connections under ``parameter_prefix``, and the run's records, the patches and the dial in ``table``, ``bucket``
    and ``aggregates`` (``UNCONNECTED`` while any is unnamed), the CI attestations in ``agents`` (none attested while
    it is unnamed); no connector without a prefix. Since 7.57.00 every connection's kind and a fork's upstream (the
    credentials), and the upstream pull requests' records; since 7.60.00 the fine-grained connections' write tokens
    under ``token_prefix`` ('' for none: their pushes and pull requests are refused); since 8.00.00 the web app at
    ``frontend_url``, whose run page the run's pull request names for its report ('' for none: it names none)."""
    if not parameter_prefix:
        return Broker(None)
    host = host_router(parameter_prefix)
    upstream = host.upstream()
    tokens = WriteTokens(token_prefix) if token_prefix else None
    if not (table and bucket and aggregates):
        return Broker(Connector(host=host, bundles=UNCONNECTED, runs=UNCONNECTED, ledger=UNCONNECTED,
                                dial=UNCONNECTED, writes=UNCONNECTED, upstream=upstream))
    from shared.aws import get_dynamodb_client, get_dynamodb_resource, get_s3_client

    # No ListBucket on the broker's role: an object never written answers 403, read as missing (and counted).
    workspace = WorkspaceStore(get_s3_client(), bucket, denied_is_missing=True)
    records = RunRecords(get_dynamodb_client(), table, workspace, agents)
    return Broker(Connector(host=host, bundles=WorkspacePatches(workspace, host.file_at), runs=records,
                            ledger=records, dial=WaysOfWorking(get_dynamodb_resource().Table(aggregates)),
                            writes=WriteClaims(get_dynamodb_client(), table),
                            docs=ApprovedDocsRecords(approved_docs(get_dynamodb_client(), table, workspace)),
                            docs_writes=DocsClaims(get_dynamodb_client(), table), upstream=upstream,
                            upstream_ledger=UpstreamRecords(get_dynamodb_client(), table), write_tokens=tokens,
                            token_writes=host if tokens is not None else None,
                            run_pages=RunPages(frontend_url) if frontend_url else None))


def approved_docs(client: Any, table: str, workspace: WorkspaceStore) -> Any:
    """What an administrator approved, over the knowledge store's rows and objects (``knowledge/docs.py``)."""
    from engineering.knowledge.docs import ApprovedDocs, KnowledgeDocs
    from engineering.knowledge.store import PackStore
    from engineering.knowledge.tenets import TenetsStore

    return ApprovedDocs(KnowledgeDocs(PackStore(client, table, workspace)), TenetsStore(client, table))


@instrumented_handler   # (its metrics flush: the workspace store's count of denied reads taken as missing)
def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    account = own_account(getattr(context, 'invoked_function_arn', None))
    environ = os.environ
    # (the reads before a write end by Lambda's remaining time less what the write and its read-back need)
    ready = WRITE_READY_BY.set(remaining_until(context, time.time(), WRITE_RESERVE_SECONDS))
    try:
        return handle(event, environ.get(ROLE_NAME_PATTERN_ENV, ''), account,
                      broker_for(environ.get(PARAMETER_PREFIX_ENV, ''), environ.get(TABLE_ENV, ''),
                                 environ.get(BUCKET_ENV, ''), environ.get(AGGREGATES_ENV, ''),
                                 environ.get(CONNECTIONS_TABLE_ENV, ''), environ.get(WRITE_TOKENS_PREFIX_ENV, ''),
                                 environ.get(FRONTEND_URL_ENV, '')),
                      (environ.get(RUNTIME_ROLE_NAME_ENV, ''), environ.get(RUNTIME_FUNCTION_ENV, '')),
                      (environ.get(START_ROLE_NAME_ENV, ''), environ.get(START_FUNCTION_ENV, '')),
                      scope_of_run_here if environ.get(TABLE_ENV) else None)
    finally:
        WRITE_READY_BY.reset(ready)
