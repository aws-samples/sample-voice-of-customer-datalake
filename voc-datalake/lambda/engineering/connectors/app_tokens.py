"""voc-engineering-app-tokens (7.45.00; docs/autonomous-engineering.md, "Repository connectors": "A GitHub App in two
clicks"): the one function that signs with a deployment's GitHub App key outside the broker.

It runs the broker's code (``credentials.parse_app_key``, ``github.sign_app_jwt``) under a role of its own, with the
signing layer, and takes three actions, each a direct invoke (the stack: lib/stacks/engineering-app-tokens.ts), and
refuses every other, and any request off its shape, before anything is read (``AppTokensRefused``):

* ``inspect_installation`` ``{app_id, installation_id}``, the Agents API's (``github_apps.py``): the installation as
  the App's JWT reads it (GitHub's ``/app/installations/<id>``: an installation of another App answers 404 there, and
  one whose ``app_id`` differs or that is suspended is refused alike, ``InstallationRefused``), then its repositories,
  read with an installation token of ``{metadata: read}`` alone, which is revoked before the answer (a ``DELETE`` of
  GitHub's ``/installation/token``). The answer, ``{account: {login, type}, app_slug, repositories: [{repository,
  private, archived, default_branch}], truncated}`` (``app_slug``: the App's slug as GitHub reports it now, which a
  rename of the App can change), never carries a token;
* ``issues_token`` ``{app_id, repositories}``, the github_issues ingestor's (a deployment-wide run's sign-in with an
  App): for each repository the installation that covers it (GitHub's ``/repos/<owner>/<name>/installation`` read
  with the JWT; a 404 is not covered, answered in ``uncovered``), then one installation token per installation with exactly
  ``{issues: read, metadata: read}`` and ``repositories`` narrowed to the run's ones it covers. The answer,
  ``{tokens: [{repositories, token, expires_at}], uncovered}``, is the ingestor's, which revokes each token at the
  end of its run. Since 8.00.00 a workspace's run names its workspace (``workspace_id``) and signs in with that
  workspace's own App, and a deployment-wide run with the deployment's: before anything is minted the App must be
  the scope's (its ``CONNECTIONS#<scope>`` / ``GITHUB_APP#<id>`` row in voc-agents, not removed:
  ``app_belongs_to``), else the request is refused (D8: no workspace signs in with another's App). Every other
  action naming a workspace is refused (each runs in its sender's engineering scope instead, below);
* ``ensure_label`` ``{app_id, installation_id, repository, label}`` (7.50.02), the Agents API's: the ``voc-agent``
  label on one connected repository, created only when it is missing. ``label`` must be exactly ``LABEL`` (any
  other name is refused before anything is read), the installation must be the one GitHub says covers the
  repository (``/repos/<owner>/<name>/installation`` read with the JWT: another App's, another installation or a
  suspended one is ``InstallationRefused``), and the token is minted with exactly ``{issues: write}`` and
  ``repositories`` narrowed to that one repository, used for a read of the label and, when GitHub answers 404, its
  create (``LABEL_COLOR``, ``LABEL_DESCRIPTION``), then revoked. The answer, ``{repository, label, created}``, never
  carries the token; the Agents API writes the audit row (this function holds no table).

Since 7.57.00 (any public repository; docs/autonomous-engineering.md, "Any public repository"), three more actions, the
Agents API's, each with one installation token of ``{metadata: read}`` alone, naming no repository (a public
repository is not in the installation: the token reads what any reader of a public repository reads, and can write
nothing anywhere), revoked before the answer:

* ``public_search`` ``{app_id, installation_id, query}``: the picker's query (``upstream.parse_query``): one repository
  by ``owner/name`` or address, else GitHub's repository search, public ones only (``is:public``), at most
  ``upstream.SEARCH_RESULTS``; ``{repositories: [facts]}``, private ones never answered;
* ``public_repository`` ``{app_id, installation_id, repository, details}``: one repository's facts and, with
  ``details``, its opt-out marker and what its CONTRIBUTING file asks (``{repository: facts | null, opt_out,
  contributing}``): what a public connection's save and the fork workflow's start check;
* ``inspect_fork`` ``{app_id, installation_id, upstream}``: the installation (as ``inspect_installation`` checks it) and
  the forks of ``upstream`` among its repositories (each fork's ``parent`` read), ``{account, forks: [{repository,
  default_branch, private, archived}]}``: the fork workflow's install.

And ``issues_token`` reads a public repository no installation covers with such a token too (one more token of
``{metadata: read}`` from an installation of the App, narrowed to nothing), so a public connection's issues are read
as feedback.

Since 8.00.00 one more, the Agents API's **Check installation**: ``move_hook`` ``{app_id, url}``, the App's webhook
address moved to its workspace's endpoint (an App made in a workspace before 8.00.00 has its hook on the deployment's
address, where its deliveries are refused). ``url`` must be ``…/webhooks/github_issues/<ws>`` with ``<ws>`` the
request's own engineering scope (``HOOK_PATH``; anything else is refused before anything is read); the hook is read
with the App's JWT and patched only when it differs (``{moved}``), its secret and events untouched.

The App's key is read from ``{prefix}_github-app/<app_id>/key`` (its App id checked) and kept ``CACHE_SECONDS``; a key
that cannot be read is ``AppKeyUnavailable``. Since 8.00.00 (W5b) every action runs in the engineering scope its
sender names (shared/engineering_scope.py ``SCOPE_FIELD``: the Agents API's request's workspace, ``scoped_request``),
or a workspace's issues sign-in's ``workspace_id``: a workspace's App's key is read from its own parameters,
``{prefix}ws/<ws>/_github-app/<app_id>/key``, never another scope's (no fallback: an App of another scope has no key
there). The key, the JWT and any token are never logged or put in an error; a
host failure is ``HostBusy`` (rate limited, unreachable) or ``HostError`` (any other answer), naming the call and the
status only. Every request goes to ``api.github.com`` through the broker's transport (no redirect, a path never a URL).
"""
from __future__ import annotations

import os
import re
import time
from collections.abc import Callable, Mapping
from functools import lru_cache
from typing import Any, Final
from urllib.parse import quote, urlencode

import boto3
from cryptography.hazmat.primitives.asymmetric import rsa

from engineering.connectors.connections import ISSUE_LABEL, PARAMETER_PREFIX_ENV, REPOSITORY, github_number
from engineering.connectors.credentials import AppKeys, CredentialUnusable
from engineering.connectors.github import (
    API_HOST,
    ISSUES_WRITE,
    METADATA_READ,
    RAW_ACCEPT,
    TOKEN_PATH,
    send_request,
    sign_app_jwt,
)
from engineering.connectors.hosts import HostError, NoConnection
from engineering.connectors.transport import HttpsTransport, Response, Transport, dig, json_of, text_of
from engineering.connectors.upstream import (
    CONTRIBUTING_PATHS,
    MAX_FILE_BYTES,
    OPT_OUT_MARKERS,
    SEARCH_RESULTS,
    UpstreamRefused,
    contributing_asks,
    facts_of,
    opt_out,
    parse_query,
    search_text,
)
from shared.engineering_scope import ENGINEERING_SCOPE, SCOPE_FIELD, scope_of_event, use_scope
from shared.invocation_cost import measure_invocation_cost
from shared.logging import logger
from shared.plugin_capabilities import github_app_sign_in_plugin
from shared.workspace_ids import WORKSPACE_FIELD, is_workspace_id

INSPECT: Final = 'inspect_installation'
ISSUES_ACTION: Final = 'issues_token'
LABEL_ACTION: Final = 'ensure_label'
SEARCH_ACTION: Final = 'public_search'
REPOSITORY_ACTION: Final = 'public_repository'
FORK_ACTION: Final = 'inspect_fork'
#: (8.00.00) The App's own hook moved to its workspace's endpoint: an App made in a workspace before 8.00.00 has its
#: hook on the deployment's address, where its deliveries are refused.
HOOK_ACTION: Final = 'move_hook'
ACTIONS: Final = frozenset({INSPECT, ISSUES_ACTION, LABEL_ACTION, SEARCH_ACTION, REPOSITORY_ACTION, FORK_ACTION,
                            HOOK_ACTION})
#: The only address ``move_hook`` sets: an https URL whose path ends in the webhook of a workspace of the plugin that
#: signs in with a GitHub App (shared/plugin_capabilities.py; github_apps.py ``hook_url``); the last segment must be
#: a workspace id (``is_workspace_id``) and the request's own scope (``_act``).
HOOK_PATH: Final = re.compile(r'https://[A-Za-z0-9.-]+(?::\d+)?(?:/[A-Za-z0-9._-]+)*/webhooks/'
                              + re.escape(github_app_sign_in_plugin() or '') + r'/(?P<ws>[A-Za-z0-9_]+)')
MAX_HOOK_URL_CHARS: Final = 512
_HOOK_FIELDS: Final = frozenset({'action', 'app_id', 'url'})
#: What a public repository's token may do (7.57.00): read what is public; it names no repository.
PUBLIC_PERMISSIONS: Final = METADATA_READ
#: The forks of an upstream an inspection reads the parent of, at most.
MAX_FORKS_READ: Final = 20
#: Exactly what the Issues source's token may do (the plan's, pinned by test_app_tokens.py).
ISSUES_PERMISSIONS: Final = {'issues': 'read', 'metadata': 'read'}
#: Exactly what the label's token may do: create a label on its one repository (the broker's labels write, github.py;
#: pinned by test_app_tokens.py).
LABEL_PERMISSIONS: Final = ISSUES_WRITE
#: The one label ``ensure_label`` creates (connections.py ISSUE_LABEL: the engineering agents' issue trigger's), with a
#: fixed color and description. Any other name is refused.
LABEL: Final = ISSUE_LABEL
LABEL_COLOR: Final = '5319e7'
LABEL_DESCRIPTION: Final = 'Picked up by the VoC agents'
#: What an inspection's token may do: list the installation's repositories, nothing else (the broker's metadata read).
INSPECT_PERMISSIONS: Final = METADATA_READ
#: The most repositories an Issues source names (plugins/_shared/github_config.py MAX_REPOS).
MAX_REPOSITORIES: Final = 20
#: An inspection reads at most this many pages of 100 repositories (more is answered ``truncated``).
MAX_PAGES: Final = 10
PAGE_SIZE: Final = 100
#: Each request's timeout: an inspection answers the Agents API, which waits 25 s.
REQUEST_TIMEOUT_SECONDS: Final = 5.0
#: The keys a request may carry besides ``action``; a workspace's is named so its refusal says why.
_INSPECT_FIELDS: Final = frozenset({'action', 'app_id', 'installation_id'})
_ISSUES_FIELDS: Final = frozenset({'action', 'app_id', 'repositories'})
#: (8.00.00) A workspace's run's ``issues_token``: its workspace's id beside them.
ISSUES_WORKSPACE_FIELD: Final = WORKSPACE_FIELD
#: voc-agents, where each scope's GitHub Apps are recorded (the broker's name for it, connectors/handler.py).
APP_OWNERS_TABLE_ENV: Final = 'ENGINEERING_CONNECTIONS_TABLE'
_LABEL_FIELDS: Final = frozenset({'action', 'app_id', 'installation_id', 'repository', 'label'})
_SEARCH_FIELDS: Final = frozenset({'action', 'app_id', 'installation_id', 'query'})
_REPOSITORY_FIELDS: Final = frozenset({'action', 'app_id', 'installation_id', 'repository', 'details'})
_FORK_FIELDS: Final = frozenset({'action', 'app_id', 'installation_id', 'upstream'})
_WORKSPACE_FIELDS: Final = frozenset({'workspace', 'workspace_id', 'ws'})
#: The installation answers' refusal (another App's, gone, suspended): one sentence for each, never the id read.
OTHER_APP: Final = ('this installation belongs to another GitHub App, or is gone: install this App from Agents → '
                    'Connections')
SUSPENDED: Final = 'this installation is suspended on GitHub: unsuspend it in its settings, then check it again'


class AppTokensRefused(Exception):
    """A request this function does not take: another action, a field off its shape, a workspace. Raised before
    anything is read."""


class AppKeyUnavailable(Exception):
    """The App's key is not stored here, or not readable (the message never quotes it)."""


class InstallationRefused(Exception):
    """The installation is not this App's (GitHub answers 404 to its JWT), or it is suspended."""


def _number(value: object, name: str) -> str:
    """An App's or an installation's id (``connections.github_number``), or ``AppTokensRefused`` naming ``name``."""
    text = github_number(value)
    if text is None:
        raise AppTokensRefused(f'{name} is a GitHub id (digits)')
    return text


def _repositories(value: object) -> tuple[str, ...]:
    if not isinstance(value, list) or not 1 <= len(value) <= MAX_REPOSITORIES:
        raise AppTokensRefused(f'repositories is a list of 1 to {MAX_REPOSITORIES} owner/name')
    found: dict[str, str] = {}
    for item in value:
        match = REPOSITORY.fullmatch(item) if isinstance(item, str) else None
        if match is None or match.group('name') in {'.', '..'}:
            raise AppTokensRefused('repositories is a list of owner/name')
        found.setdefault(item.lower(), item)
    return tuple(found.values())


def _public_request(action: str, event: Mapping[str, Any]) -> dict[str, Any]:
    """A 7.57.00 action's arguments: the App and the installation whose read-only token reads, and the query, the
    repository (with ``details``) or the upstream."""
    fields = {SEARCH_ACTION: _SEARCH_FIELDS, REPOSITORY_ACTION: _REPOSITORY_FIELDS, FORK_ACTION: _FORK_FIELDS}[action]
    if frozenset(event) != fields:
        raise AppTokensRefused(f'the request is {{{", ".join(sorted(fields))}}}')
    found: dict[str, Any] = {'app_id': _number(event['app_id'], 'app_id'),
                             'installation_id': int(_number(event['installation_id'], 'installation_id'))}
    if action == SEARCH_ACTION:
        try:
            found['query'] = parse_query(event['query'])
        except UpstreamRefused as refused:
            raise AppTokensRefused(str(refused)) from None
    elif action == REPOSITORY_ACTION:
        if not isinstance(event['details'], bool):
            raise AppTokensRefused('details is true or false')
        found.update(repository=_repositories([event['repository']])[0], details=event['details'])
    else:
        found['upstream'] = _repositories([event['upstream']])[0]
    return found


def parse_request(event: object) -> tuple[str, dict[str, Any]]:
    """The action and its checked arguments, or ``AppTokensRefused`` (nothing read yet). Since 8.00.00 (W5b) any
    action runs in the engineering scope its sender names (shared/engineering_scope.py ``SCOPE_FIELD``, the Agents
    API's ``scoped_request``; none: the deployment's own), whose App keys are its own parameters alone; a workspace's
    issues sign-in (the ingestor's) names its workspace as ``workspace_id``, and runs in it; nothing else names one."""
    action = event.get('action') if isinstance(event, Mapping) else None
    if action not in ACTIONS or not isinstance(event, Mapping):
        raise AppTokensRefused(f'this function takes {", ".join(sorted(repr(name) for name in ACTIONS))} only')
    named = _WORKSPACE_FIELDS & set(event)
    if named and not (action == ISSUES_ACTION and named == frozenset({ISSUES_WORKSPACE_FIELD})
                      and is_workspace_id(event[ISSUES_WORKSPACE_FIELD]) and SCOPE_FIELD not in event):
        raise AppTokensRefused('only a workspace\'s issues sign-in names its workspace (workspace_id, its id)')
    try:
        scope = scope_of_event(event)
    except ValueError:
        raise AppTokensRefused('the request names a scope that is neither default nor a workspace id') from None
    workspace_id = event.get(ISSUES_WORKSPACE_FIELD)
    action, request = _parse_action(str(action), {name: value for name, value in event.items()
                                                  if name not in (ISSUES_WORKSPACE_FIELD, SCOPE_FIELD)})
    return action, {**request, 'workspace_id': workspace_id, 'scope': scope if workspace_id is None else workspace_id}


def _hook_request(event: Mapping[str, Any]) -> dict[str, Any]:
    """``move_hook``'s arguments: the App and its workspace's webhook address (``HOOK_PATH``), or ``AppTokensRefused``."""
    if frozenset(event) != _HOOK_FIELDS:
        raise AppTokensRefused('the request is {action, app_id, url}')
    url = event['url']
    matched = HOOK_PATH.fullmatch(url) if isinstance(url, str) and len(url) <= MAX_HOOK_URL_CHARS else None
    if matched is None or not is_workspace_id(matched.group('ws')):
        raise AppTokensRefused('url is a workspace\'s github_issues webhook (https://…/webhooks/github_issues/<ws>)')
    return {'app_id': _number(event['app_id'], 'app_id'), 'url': url, 'hook_workspace': matched.group('ws')}


def _parse_action(action: str, event: Mapping[str, Any]) -> tuple[str, dict[str, Any]]:
    """One action's arguments (the workspace taken out), or ``AppTokensRefused``."""
    if action in (SEARCH_ACTION, REPOSITORY_ACTION, FORK_ACTION):
        return action, _public_request(action, event)
    if action == LABEL_ACTION:
        if frozenset(event) != _LABEL_FIELDS:
            raise AppTokensRefused('the request is {action, app_id, installation_id, repository, label, workspace_id?}')
        if event['label'] != LABEL:
            raise AppTokensRefused(f'the only label this function creates is {LABEL!r}')
        return action, {'app_id': _number(event['app_id'], 'app_id'),
                        'installation_id': int(_number(event['installation_id'], 'installation_id')),
                        'repository': _repositories([event['repository']])[0]}
    if action == INSPECT:
        if frozenset(event) != _INSPECT_FIELDS:
            raise AppTokensRefused('the request is {action, app_id, installation_id, workspace_id?}')
        return action, {'app_id': _number(event['app_id'], 'app_id'),
                        'installation_id': int(_number(event['installation_id'], 'installation_id'))}
    if action == HOOK_ACTION:
        return action, _hook_request(event)
    if frozenset(event) != _ISSUES_FIELDS:
        raise AppTokensRefused('the request is {action, app_id, repositories, workspace_id?}')
    return action, {'app_id': _number(event['app_id'], 'app_id'), 'repositories': _repositories(event['repositories'])}


def app_belongs_to(table: Any, workspace_id: str | None, app_id: str) -> bool:
    """Whether GitHub App ``app_id`` is the scope's own: the workspace's, or (None) the deployment's
    (``ENGINEERING_SCOPE``): its App row in the scope's connections partition (voc-agents ``table``), not removed; one
    consistent GetItem."""
    from engineering.connectors.connections import partition
    from engineering.connectors.github_apps import APP_ROW_PREFIX

    with use_scope(ENGINEERING_SCOPE if workspace_id is None else workspace_id):
        key = {'pk': partition(), 'sk': f'{APP_ROW_PREFIX}{app_id}'}
    item = table.get_item(Key=key, ConsistentRead=True, ProjectionExpression='#removed',
                          ExpressionAttributeNames={'#removed': 'removed'}).get('Item')
    return item is not None and item.get('removed') is not True


def _owners_table() -> Any:
    """voc-agents (``APP_OWNERS_TABLE_ENV``), or ``AppTokensRefused`` when the function names none (fail closed)."""
    name = os.environ.get(APP_OWNERS_TABLE_ENV, '')
    if not name:
        raise AppTokensRefused('this function names no table of the GitHub Apps\' owners')
    from shared.aws import get_dynamodb_resource
    return get_dynamodb_resource().Table(name)


@lru_cache(maxsize=1)
def _ssm() -> Any:
    return boto3.client('ssm')


class AppTokens:
    """The three actions over the App keys under ``prefix`` (SSM through ``client``) and GitHub (``transport``)."""

    def __init__(self, prefix: str, client: Callable[[], Any] = _ssm, transport: Transport | None = None,
                 clock: Callable[[], float] = time.time, monotonic: Callable[[], float] = time.monotonic) -> None:
        self._prefix = prefix
        self._client = client
        self._transport = transport or HttpsTransport(timeout=REQUEST_TIMEOUT_SECONDS, host=API_HOST,
                                                      repeatable=TOKEN_PATH)
        self._clock = clock
        self._keys = AppKeys(prefix, client, monotonic)

    # --- the App's key and GitHub ---------------------------------------------------------------------------

    def _key(self, app_id: str) -> rsa.RSAPrivateKey:
        if not self._prefix:
            raise AppKeyUnavailable('the deployment names no parameter path for the GitHub Apps\' keys')
        try:
            return self._keys.get(app_id)
        except CredentialUnusable:
            raise AppKeyUnavailable('the App\'s stored key is unusable: remove the App and create it again') from None
        except NoConnection:
            raise AppKeyUnavailable('the App\'s key is not stored here: remove the App and create it again') from None

    def _jwt(self, app_id: str) -> str:
        return f'Bearer {sign_app_jwt(app_id, self._key(app_id), self._clock())}'

    def _send(self, method: str, path: str, authorization: str, what: str, body: object = None,
              ok: tuple[int, ...] = (200,)) -> Response:
        return send_request(self._transport, self._clock, method, path, authorization, what, body=body, ok=ok,
                            user_agent='voc-engineering-app-tokens')

    def _mint(self, jwt: str, installation_id: int, permissions: Mapping[str, str],
              repositories: list[str] | None = None) -> tuple[str, str]:
        """An installation token for ``permissions`` (and ``repositories``' names, when given): (token, expires_at)."""
        body: dict[str, Any] = {'permissions': dict(permissions)}
        if repositories is not None:
            body['repositories'] = repositories
        data = json_of(self._send('POST', f'/app/installations/{installation_id}/access_tokens', jwt,
                                  'the token request', body=body, ok=(201,)))
        return text_of(data, 'token'), text_of(data, 'expires_at')

    def _revoke(self, token: str) -> None:
        """Revoke ``token`` (sent once); a revocation that fails is logged, never raised: the token expires within the
        hour."""
        try:
            self._send('DELETE', '/installation/token', f'Bearer {token}', 'the token revocation', ok=(204,))
        except HostError as error:
            logger.warning('engineering GitHub App token not revoked', extra={'status': error.status})

    # --- the actions ------------------------------------------------------------------------------------------

    def inspect(self, app_id: str, installation_id: int) -> dict[str, Any]:
        """The installation's account and repositories, read with a revoked ``metadata: read`` token (never answered)."""
        jwt = self._jwt(app_id)
        found = self._send('GET', f'/app/installations/{installation_id}', jwt, 'the installation read', ok=(200, 404))
        if found.status == 404:
            raise InstallationRefused(OTHER_APP)
        data = json_of(found)
        if str(dig(data, 'app_id')) != app_id:
            raise InstallationRefused(OTHER_APP)
        if dig(data, 'suspended_at') is not None:
            raise InstallationRefused(SUSPENDED)
        account = {'login': text_of(dig(data, 'account'), 'login'), 'type': text_of(dig(data, 'account'), 'type')}
        token, _ = self._mint(jwt, installation_id, INSPECT_PERMISSIONS)
        try:
            repositories, truncated = self._repositories(token)
        finally:
            self._revoke(token)
        logger.info('engineering GitHub App installation inspected',
                    extra={'app_id': app_id, 'installation_id': installation_id, 'repositories': len(repositories)})
        slug = dig(data, 'app_slug')
        return {'account': account, 'app_slug': slug if isinstance(slug, str) else '', 'repositories': repositories,
                'truncated': truncated}

    def _repositories(self, token: str) -> tuple[list[dict[str, Any]], bool]:
        found: list[dict[str, Any]] = []
        for page in range(1, MAX_PAGES + 1):
            query = urlencode({'per_page': PAGE_SIZE, 'page': page})
            data = json_of(self._send('GET', f'/installation/repositories?{query}', f'Bearer {token}',
                                      'the repositories read'))
            listed = dig(data, 'repositories')
            items = listed if isinstance(listed, list) else []
            for item in items:
                name = dig(item, 'full_name')
                match = REPOSITORY.fullmatch(name) if isinstance(name, str) else None
                if match is None:
                    continue
                branch = dig(item, 'default_branch')
                found.append({'repository': name, 'private': dig(item, 'private') is True,
                              'archived': dig(item, 'archived') is True,
                              'default_branch': branch if isinstance(branch, str) else '',
                              'fork': dig(item, 'fork') is True})
            total = dig(data, 'total_count')
            if len(items) < PAGE_SIZE or (isinstance(total, int) and len(found) >= total):
                return found, False
        return found, True

    def issues(self, app_id: str, repositories: tuple[str, ...]) -> dict[str, Any]:
        """One ``{issues: read, metadata: read}`` token per installation covering the run's ``repositories``, each
        narrowed to the ones it covers; the rest ``uncovered``. A failure revokes the tokens already minted."""
        jwt = self._jwt(app_id)
        covered: dict[int, list[str]] = {}
        uncovered: list[str] = []
        for repository in repositories:
            found = self._send('GET', f'/repos/{repository}/installation', jwt, 'the installation lookup',
                               ok=(200, 404))
            data = None if found.status == 404 else json_of(found)
            installation = dig(data, 'id')
            if (data is None or not isinstance(installation, int) or str(dig(data, 'app_id')) != app_id
                    or dig(data, 'suspended_at') is not None):
                uncovered.append(repository)
                continue
            covered.setdefault(installation, []).append(repository)
        tokens: list[dict[str, Any]] = []
        try:
            for installation, names in covered.items():
                token, expires_at = self._mint(jwt, installation, ISSUES_PERMISSIONS,
                                               [name.split('/', 1)[1] for name in names])
                tokens.append({'repositories': names, 'token': token, 'expires_at': expires_at})
        except Exception:
            for minted in tokens:
                self._revoke(minted['token'])
            raise
        # (7.57.00: a public repository no installation covers is read with a token of the App that names no
        # repository and holds metadata: read alone, so a public connection's issues are read as feedback; a failure
        # here leaves them uncovered, never the covered ones unread)
        public = None
        if uncovered:
            try:
                public = self._public_issues(jwt, list(covered) or self._installations(jwt), uncovered)
            except HostError as error:
                logger.warning('engineering GitHub App public issues token not minted',
                               extra={'status': getattr(error, 'status', None)})
        if public is not None:
            tokens.append(public)
            uncovered = [name for name in uncovered if name not in public['repositories']]
        logger.info('engineering GitHub App issues tokens minted',
                    extra={'app_id': app_id, 'tokens': len(tokens), 'uncovered': len(uncovered)})
        return {'tokens': tokens, 'uncovered': uncovered}


    def ensure_label(self, app_id: str, installation_id: int, repository: str) -> dict[str, Any]:
        """``LABEL`` on ``repository``, created only when GitHub answers 404 to its read, with a token of exactly
        ``LABEL_PERMISSIONS`` for that one repository of ``installation_id`` (the installation GitHub says covers it),
        revoked before the answer: ``{repository, label, created}``, never the token."""
        jwt = self._jwt(app_id)
        found = self._send('GET', f'/repos/{repository}/installation', jwt, 'the installation lookup', ok=(200, 404))
        data = None if found.status == 404 else json_of(found)
        if (data is None or dig(data, 'id') != installation_id or str(dig(data, 'app_id')) != app_id
                or dig(data, 'suspended_at') is not None):
            raise InstallationRefused(OTHER_APP)
        token, _ = self._mint(jwt, installation_id, LABEL_PERMISSIONS, [repository.split('/', 1)[1]])
        try:
            created = self._create_label(token, repository)
        finally:
            self._revoke(token)
        logger.info('engineering GitHub App label ensured',
                    extra={'app_id': app_id, 'installation_id': installation_id, 'label_created': created})
        return {'repository': repository, 'label': LABEL, 'created': created}

    def move_hook(self, app_id: str, url: str) -> dict[str, Any]:
        """(8.00.00) The App's webhook address set to ``url`` (its workspace's, checked by ``_hook_request`` and
        ``_act``), read first with the App's JWT (GitHub's ``/app/hook/config``) and patched only when it differs:
        ``{moved}``. Only the address changes: its secret, content type and events stay GitHub's."""
        jwt = self._jwt(app_id)
        current = dig(json_of(self._send('GET', '/app/hook/config', jwt, 'the App\'s hook read')), 'url')
        if current == url:
            return {'moved': False}
        self._send('PATCH', '/app/hook/config', jwt, 'the App\'s hook update', body={'url': url})
        logger.info('engineering GitHub App hook moved to its workspace', extra={'app_id': app_id})
        return {'moved': True}

    def _create_label(self, token: str, repository: str) -> bool:
        """Whether ``LABEL`` was created now (False: it was there, or another writer made it meanwhile: 422)."""
        authorization = f'Bearer {token}'
        label = quote(LABEL, safe='')
        read = self._send('GET', f'/repos/{repository}/labels/{label}', authorization, 'the label read', ok=(200, 404))
        if read.status == 200:
            return False
        made = self._send('POST', f'/repos/{repository}/labels', authorization, 'the label create', ok=(201, 422),
                          body={'name': LABEL, 'color': LABEL_COLOR, 'description': LABEL_DESCRIPTION})
        return made.status == 201

    # --- any public repository (7.57.00) ---------------------------------------------------------------------------

    def _public_token(self, jwt: str, installation_id: int) -> tuple[str, str]:
        """An installation token of ``PUBLIC_PERMISSIONS`` naming no repository, and when it expires
        (``InstallationRefused`` when the installation is not this App's, or is gone or suspended: GitHub answers 403,
        404 or 422 to its mint)."""
        data = self._send('POST', f'/app/installations/{installation_id}/access_tokens', jwt, 'the token request',
                          body={'permissions': dict(PUBLIC_PERMISSIONS)}, ok=(201, 403, 404, 422))
        if data.status != 201:
            raise InstallationRefused(OTHER_APP)
        minted = json_of(data)
        return text_of(minted, 'token'), text_of(minted, 'expires_at')

    def _with_public_token[T](self, app_id: str, installation_id: int, read: Callable[[str], T]) -> T:
        token, _ = self._public_token(self._jwt(app_id), installation_id)
        try:
            return read(f'Bearer {token}')
        finally:
            self._revoke(token)

    def _repository(self, authorization: str, repository: str) -> Any:
        found = self._send('GET', f'/repos/{repository}', authorization, 'the repository read', ok=(200, 404))
        return None if found.status == 404 else facts_of(json_of(found))

    def public_search(self, app_id: str, installation_id: int, query: tuple[str, str]) -> dict[str, Any]:
        """The picker's results: one repository by name, or a search of public ones; never a private one."""
        kind, text = query

        def read(authorization: str) -> list[Any]:
            if kind == 'repository':
                found = self._repository(authorization, text)
                return [] if found is None else [found]
            q = urlencode({'q': search_text(text), 'per_page': SEARCH_RESULTS})
            data = json_of(self._send('GET', f'/search/repositories?{q}', authorization, 'the repository search'))
            items = dig(data, 'items')
            return [found for found in map(facts_of, items if isinstance(items, list) else []) if found is not None]

        found = self._with_public_token(app_id, installation_id, read)
        public = [facts.answer() for facts in found if not facts.private][:SEARCH_RESULTS]
        logger.info('engineering public repositories searched', extra={'app_id': app_id, 'found': len(public)})
        return {'repositories': public}

    def public_repository(self, app_id: str, installation_id: int, repository: str, details: bool) -> dict[str, Any]:
        """One repository's facts (None when GitHub has no public one by that name) and, with ``details``, its
        opt-out marker and what its CONTRIBUTING file asks."""
        def read(authorization: str) -> dict[str, Any]:
            found = self._repository(authorization, repository)
            if found is None or found.private:
                return {'repository': None, 'opt_out': None, 'contributing': None}
            if not details:
                return {'repository': found.answer(), 'opt_out': None, 'contributing': None}
            name = found.repository
            labels = [marker for marker in OPT_OUT_MARKERS if self._send(
                'GET', f'/repos/{name}/labels/{quote(marker, safe="")}', authorization, 'the label read',
                ok=(200, 404)).status == 200]
            path, text = self._contributing(authorization, name)
            return {'repository': found.answer(), 'opt_out': opt_out(found.topics, labels, text),
                    'contributing': contributing_asks(path, text).view() if path else None}

        return self._with_public_token(app_id, installation_id, read)

    def _contributing(self, authorization: str, repository: str) -> tuple[str, str]:
        for path in CONTRIBUTING_PATHS:
            found = send_request(self._transport, self._clock, 'GET',
                                 f'/repos/{repository}/contents/{quote(path, safe="/")}', authorization,
                                 'the CONTRIBUTING read', ok=(200, 404), accept=RAW_ACCEPT,
                                 user_agent='voc-engineering-app-tokens')
            if found.status == 200:
                return path, found.body[:MAX_FILE_BYTES].decode('utf-8', errors='replace')
        return '', ''

    def inspect_fork(self, app_id: str, installation_id: int, upstream: str) -> dict[str, Any]:
        """The installation (as ``inspect`` checks it) and the forks of ``upstream`` it covers (each fork's parent
        read), with a revoked ``metadata: read`` token; never a token in the answer."""
        inspected = self.inspect(app_id, installation_id)
        candidates = [item for item in inspected['repositories'] if item.get('fork') is True][:MAX_FORKS_READ]

        def read(authorization: str) -> list[dict[str, Any]]:
            forks = []
            for item in candidates:
                found = self._repository(authorization, str(item['repository']))
                if found is not None and found.parent.lower() == upstream.lower():
                    forks.append({'repository': found.repository, 'default_branch': found.default_branch,
                                  'private': found.private, 'archived': found.archived})
            return forks

        forks = self._with_public_token(app_id, installation_id, read) if candidates else []
        logger.info('engineering GitHub App fork inspected',
                    extra={'app_id': app_id, 'installation_id': installation_id, 'forks': len(forks)})
        return {'account': inspected['account'], 'forks': forks}

    def _public_issues(self, jwt: str, installations: list[int], repositories: list[str]) -> dict[str, Any] | None:
        """One ``PUBLIC_PERMISSIONS`` token for the public ``repositories`` no installation covers (read with it: a
        private or missing one stays uncovered), from the first of ``installations`` that mints one; None for none."""
        for installation in installations:
            try:
                token, expires_at = self._public_token(jwt, installation)
            except InstallationRefused:
                continue
            authorization = f'Bearer {token}'
            try:
                public = [name for name in repositories
                          if (found := self._repository(authorization, name)) is not None and not found.private]
            except Exception:
                self._revoke(token)
                raise
            if not public:
                self._revoke(token)
                return None
            return {'repositories': public, 'token': token, 'expires_at': expires_at}
        return None

    def _installations(self, jwt: str) -> list[int]:
        """The App's installations that are not suspended (one page: the first that mints a token is enough)."""
        data = json_of(self._send('GET', f'/app/installations?{urlencode({"per_page": PAGE_SIZE})}', jwt,
                                  'the installations read'))
        items = data if isinstance(data, list) else []
        return [found for item in items if isinstance(found := dig(item, 'id'), int)
                and dig(item, 'suspended_at') is None]


@lru_cache(maxsize=1)
def app_tokens(prefix: str) -> AppTokens:
    """The container's (one, so a read key stays warm ``CACHE_SECONDS``)."""
    return AppTokens(prefix)


@measure_invocation_cost
def lambda_handler(event: object, context: object) -> dict[str, Any]:
    """voc-engineering-app-tokens' entry: ``inspect_installation``, ``issues_token`` or ``ensure_label``; anything
    else, and a request off its shape, is refused (``AppTokensRefused``) before the key or GitHub is read."""
    try:
        action, request = parse_request(event)
    except AppTokensRefused:
        logger.warning('engineering app tokens: a request refused',
                       extra={'action': str(event.get('action'))[:40] if isinstance(event, Mapping) else ''})
        raise
    tokens = app_tokens(os.environ.get(PARAMETER_PREFIX_ENV, ''))
    with use_scope(request['scope']):
        # (8.00.00, W5b: the App's key is read from its own scope's parameters alone, credentials.py AppKeys)
        return _act(tokens, action, request)


def _act(tokens: AppTokens, action: str, request: Mapping[str, Any]) -> dict[str, Any]:
    """One checked request carried out, in the scope of the App it names."""
    if action == INSPECT:
        return tokens.inspect(request['app_id'], request['installation_id'])
    if action == LABEL_ACTION:
        return tokens.ensure_label(request['app_id'], request['installation_id'], request['repository'])
    if action == SEARCH_ACTION:
        return tokens.public_search(request['app_id'], request['installation_id'], request['query'])
    if action == REPOSITORY_ACTION:
        return tokens.public_repository(request['app_id'], request['installation_id'], request['repository'],
                                        request['details'])
    if action == FORK_ACTION:
        return tokens.inspect_fork(request['app_id'], request['installation_id'], request['upstream'])
    if action == HOOK_ACTION:
        if request['hook_workspace'] != request['scope']:
            raise AppTokensRefused('an App\'s hook moves only to its own workspace\'s webhook')
        return tokens.move_hook(request['app_id'], request['url'])
    if not app_belongs_to(_owners_table(), request['workspace_id'], request['app_id']):
        logger.warning('engineering app tokens: an issues sign-in named another scope\'s GitHub App',
                       extra={'workspace_id': request['workspace_id'] or ''})
        raise AppTokensRefused('the GitHub App is not this workspace\'s: connect it in this workspace first')
    return tokens.issues(request['app_id'], request['repositories'])
