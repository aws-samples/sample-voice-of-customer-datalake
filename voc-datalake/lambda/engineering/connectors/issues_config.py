"""voc-engineering-issues-config (7.50.02; docs/github-issues.md, "Configured by your GitHub connection"): the one
function that reads and writes a GitHub Issues source's settings for the repository connections, so the Agents API
holds no grant on the shared API-credentials secret, a workspace's credentials parameters or the source's schedule rule
(lib/stacks/engineering-issues-config.ts: its own role, no function URL, no resource policy, no table, no bucket).

It takes three actions, each a direct invoke by the Agents API (issues_sync.py ``IssuesFollow``), and refuses every
other, and any request off its shape (another key, a value off its pattern), before anything is read
(``IssuesConfigRefused``, the Agents API's 400):

* ``follow`` ``{connection_id, repository, app_id}``: the repository added as issues_sync.py ``plan`` allows (an
  administrator's entries never removed or claimed, a token source untouched, another App's source kept, at most
  ``MAX_REPOS``); when it added it or signed the source in with the App, the schedule rule turned on if it was off
  (the deployment's source only: below);
* ``unfollow`` ``{connection_id, repositories}``: those repositories taken out, only the ones ``repos_managed`` names;
* ``status`` ``{}``: the source as it stands.

**Whose source** (8.00.00, every workspace's own engineering agents): each action may carry ``workspace_id`` (a
workspace id, else refused), which the Agents API sets from the request's own engineering scope, never from a client's
field. Without it, the deployment's source: the github_issues keys of the shared secret, as before. With it, that
workspace's source: its own credentials parameter of the plugin, ``{prefix}/{ws}/credentials/github_issues``
(issues_settings_store.py ``ParameterStore``), what the github_issues ingestor reads there; the deployment's secret is
never read for it. The schedule rule is one per deployment and serves every workspace (the tick fans out to each
workspace that enabled the plugin), so a workspace's follow never turns it on (as the Integrations API refuses a
workspace's enable): its answer says the rule's state, and the workspace's own plugin settings say whether it runs there.

It writes ``github_issues_repos``, ``github_issues_repos_managed`` and ``github_issues_github_app_id`` only
(``WRITABLE_KEYS``: every other key of the secret, other plugins' included, is written back as read). The settings are
read and written whole, so a concurrent save of the Integrations API must not be lost: the version read (the secret's
``AWSCURRENT`` ``VersionId``, the parameter's ``Version``) is checked again just before the write (changed: read
again, up to ``ATTEMPTS``), and after it the version before the one written (``AWSPREVIOUS``, the parameter's
``Version - 1``) must be the version read; when another save landed between the check and the write, the change is
applied again on top of that save, so both stand.

Every answer is ``{repos, repos_managed, github_app_id, sign_in, token_set, schedule_enabled}`` (``answer``): never
the token, the webhook secret or any other plugin's key, and no log line carries a value of the settings. A failed
read or write is ``IssuesSettingsUnavailable`` (try again), settings too large to store ``IssuesSettingsFull``.
"""
from __future__ import annotations

import os
import uuid
from collections.abc import Callable, Mapping
from functools import lru_cache
from typing import Any, Final

from botocore.exceptions import BotoCoreError, ClientError

from engineering.connectors.connections import CONNECTION_ID, REPOSITORY
from engineering.connectors.issues_settings_store import (
    CURRENT,
    PREVIOUS,
    ParameterStore,
    SecretStore,
    SettingsReadFailed,
    SettingsStore,
    SettingsWriteFailed,
)
from engineering.connectors.issues_sync import (
    MAX_REPOS,
    WORKSPACE_FIELD,
    WRITABLE_KEYS,
    Plan,
    SourceState,
    merged,
    plan,
)
from shared.github_rest import GITHUB_NUMBER
from shared.invocation_cost import measure_invocation_cost
from shared.logging import logger
from shared.model_fallback import error_code
from shared.workspace_ids import is_workspace_id

FOLLOW: Final = 'follow'
UNFOLLOW: Final = 'unfollow'
STATUS: Final = 'status'
#: Each action's exact keys (``action`` included): anything else is refused before anything is read.
FIELDS: Final = {FOLLOW: frozenset({'action', 'connection_id', 'repository', 'app_id'}),
                 UNFOLLOW: frozenset({'action', 'connection_id', 'repositories'}),
                 STATUS: frozenset({'action'})}
#: (8.00.00) ``WORKSPACE_FIELD`` (issues_sync.py): the one key any action may add, the workspace whose source it is
#: (none: the deployment's).
#: The function's environment (engineering-issues-config.ts): the shared secret's ARN and the schedule rule's name;
#: and (8.00.00) the workspaces' parameter prefix and the key their parameters are written under.
SETTINGS_ARN_ENV: Final = 'ISSUES_SETTINGS_ARN'
RULE_ENV: Final = 'ISSUES_SCHEDULE_RULE'
PARAMETER_PREFIX_ENV: Final = 'WORKSPACE_PARAMETER_PREFIX'
PARAMETER_KEY_ENV: Final = 'WORKSPACE_PARAMETER_KEY_ARN'
#: How many times a write is tried when the settings changed between their read and their write.
ATTEMPTS: Final = 3
_AWS_ERRORS: Final = (ClientError, BotoCoreError)


class IssuesConfigRefused(Exception):
    """A request this function does not take: another action, a key off its shape. Raised before anything is read."""


class IssuesSettingsUnavailable(Exception):
    """The settings could not be read or written (or kept changing meanwhile): try again. Never quotes a value."""


class IssuesSettingsFull(Exception):
    """The settings would pass their store's size limit."""


#: Each argument's pattern and what it is: a value off it refuses the request (``repositories``: a list of 1 to
#: ``MAX_REPOS`` of ``repository``).
ARGUMENTS: Final = {'connection_id': (CONNECTION_ID, 'a connection\'s id'), 'repository': (REPOSITORY, 'owner/name'),
                    'app_id': (GITHUB_NUMBER, 'a GitHub App\'s id (digits)')}


def _matches(key: str, value: object) -> bool:
    return isinstance(value, str) and ARGUMENTS[key][0].fullmatch(value) is not None


def request_workspace(event: Mapping[str, Any]) -> str | None:
    """The workspace a request names (``WORKSPACE_FIELD``), None for the deployment's; refused when it is not a
    workspace id."""
    if WORKSPACE_FIELD not in event:
        return None
    value = event[WORKSPACE_FIELD]
    if not (isinstance(value, str) and is_workspace_id(value)):
        raise IssuesConfigRefused(f'{WORKSPACE_FIELD} is a workspace id')
    return value


def parse_request(event: object) -> tuple[str, dict[str, Any]]:
    """The action and its checked arguments (``WORKSPACE_FIELD`` left out: ``request_workspace``), or
    ``IssuesConfigRefused`` (nothing read yet)."""
    action = event.get('action') if isinstance(event, Mapping) else None
    if not isinstance(event, Mapping) or not isinstance(action, str) or action not in FIELDS:
        raise IssuesConfigRefused(f'this function takes {FOLLOW!r}, {UNFOLLOW!r} or {STATUS!r} only')
    if frozenset(event) - {WORKSPACE_FIELD} != FIELDS[action]:
        raise IssuesConfigRefused(f'the request is {{{", ".join(sorted(FIELDS[action]))}}}')
    request_workspace(event)
    arguments = {key: event[key] for key in sorted(FIELDS[action] - {'action'})}
    for key, value in arguments.items():
        if key != 'repositories' and not _matches(key, value):
            raise IssuesConfigRefused(f'{key} is {ARGUMENTS[key][1]}')
    if 'repositories' in arguments:
        listed = arguments['repositories']
        if not (isinstance(listed, list) and 1 <= len(listed) <= MAX_REPOS
                and all(_matches('repository', item) for item in listed)):
            raise IssuesConfigRefused(f'repositories is a list of 1 to {MAX_REPOS} owner/name')
        arguments['repositories'] = list(dict.fromkeys(listed))
    return action, arguments


def answer(secrets: Mapping[str, Any], schedule: bool | None) -> dict[str, Any]:
    """The source as this function answers it: its repositories, those the connections added, its App, how it signs
    in, whether a token is set (never the token) and whether its schedule is on (None: not known)."""
    state = SourceState.of(secrets)
    return {'repos': list(state.repositories), 'repos_managed': list(state.managed), 'github_app_id': state.app_id,
            'sign_in': state.signs_in, 'token_set': state.token, 'schedule_enabled': schedule}


class IssuesConfig:
    """The three actions over one source's settings (``store``: the deployment's shared secret or a workspace's
    parameter) and the schedule rule ``rule`` (EventBridge through ``events``), which only the deployment's source
    turns on (``enables_schedule``)."""

    def __init__(self, store: SettingsStore, rule: str, events: Callable[[], Any], *,
                 enables_schedule: bool = True) -> None:
        self._store = store
        self._rule = rule
        self._events = events
        self._enables_schedule = enables_schedule

    # --- the settings -----------------------------------------------------------------------------------------------

    def _read(self, stage: str = CURRENT) -> tuple[str, dict[str, Any]]:
        """(the version's id, the whole settings) of ``stage``."""
        try:
            return self._store.read(stage)
        except SettingsReadFailed as failed:
            logger.warning('engineering issues settings not read', extra={'stage': stage, 'error_code': failed.code})
            raise IssuesSettingsUnavailable('the GitHub Issues source could not be read: try again') from None

    def _write(self, secrets: Mapping[str, Any]) -> None:
        if len(self._store.encoded(secrets)) > self._store.max_bytes:
            raise IssuesSettingsFull(self._store.full)
        try:
            self._store.write(secrets)
        except SettingsWriteFailed as failed:
            logger.warning('engineering issues settings not written', extra={'error_code': failed.code})
            raise IssuesSettingsUnavailable('the GitHub Issues source could not be saved: try again') from None

    def _apply(self, change: Callable[[SourceState], Plan]) -> tuple[dict[str, Any], Plan]:
        """``change`` applied to the stored settings and written (only ``WRITABLE_KEYS``), never over another save
        (the module's concurrency rule): the settings after, and the plan."""
        version, secrets = self._read()
        restoring = False
        for _ in range(ATTEMPTS):
            planned = change(SourceState.of(secrets))
            if not set(planned.changes) <= WRITABLE_KEYS:
                raise IssuesSettingsUnavailable('the change names a key the connections may not write')
            if not planned.changes and not restoring:
                return secrets, planned
            if self._read()[0] != version:
                version, secrets = self._read()   # (saved meanwhile: plan again on what is stored now)
                restoring = False
                continue
            after = merged(secrets, planned.changes)
            self._write(after)
            previous, landed = self._read(PREVIOUS)
            if previous == version:
                return after, planned
            # Another save landed between the check and the write: it is the previous version now, and the version
            # just written lacks it. Apply the change again on top of it, so both stand.
            logger.warning('engineering issues settings saved meanwhile: the change is applied again on top of it')
            version, secrets, restoring = self._read()[0], landed, True
        raise IssuesSettingsUnavailable('the GitHub Issues source kept changing meanwhile: try again')

    # --- the schedule -----------------------------------------------------------------------------------------------

    def _schedule(self) -> bool | None:
        try:
            state = self._events().describe_rule(Name=self._rule).get('State')
        except _AWS_ERRORS as error:
            logger.warning('engineering issues schedule not read', extra={'error_code': error_code(error)})
            return None
        return state == 'ENABLED' if isinstance(state, str) else None

    def _enable(self) -> bool:
        try:
            self._events().enable_rule(Name=self._rule)
        except _AWS_ERRORS as error:
            logger.warning('engineering issues schedule not enabled', extra={'error_code': error_code(error)})
            return False
        return True

    # --- the actions ------------------------------------------------------------------------------------------------

    def follow(self, connection_id: str, repository: str, app_id: str) -> dict[str, Any]:
        after, planned = self._apply(lambda state: plan(state, app_id, add=[repository]))
        schedule = self._schedule()
        if (self._enables_schedule and (planned.added or planned.app_set) and schedule is not True
                and self._enable()):
            schedule = True
        logger.info('engineering issues source followed a connection', extra={
            'connection_id': connection_id, 'added': len(planned.added), 'app_set': planned.app_set,
            'skipped': [reason for _, reason in planned.skipped]})
        return answer(after, schedule)

    def unfollow(self, connection_id: str, repositories: list[str]) -> dict[str, Any]:
        after, planned = self._apply(lambda state: plan(state, '', remove=repositories))
        logger.info('engineering issues source unfollowed a connection',
                    extra={'connection_id': connection_id, 'removed': len(planned.removed)})
        return answer(after, self._schedule())

    def status(self) -> dict[str, Any]:
        return answer(self._read()[1], self._schedule())


@lru_cache(maxsize=1)
def _secrets_client() -> Any:
    import boto3

    return boto3.client('secretsmanager')


@lru_cache(maxsize=1)
def _events_client() -> Any:
    import boto3

    return boto3.client('events')


@lru_cache(maxsize=1)
def _ssm_client() -> Any:
    import boto3

    return boto3.client('ssm')


def issues_config(workspace: str | None = None) -> IssuesConfig:
    """The function's, over its environment, for the deployment's source (``workspace`` None) or that workspace's
    (``IssuesSettingsUnavailable`` when the environment names no secret, rule, prefix or key it needs)."""
    rule = os.environ.get(RULE_ENV, '')
    if workspace is None:
        secret_id = os.environ.get(SETTINGS_ARN_ENV, '')
        if not (secret_id and rule):
            raise IssuesSettingsUnavailable('the deployment names no GitHub Issues settings or schedule to this function')
        return IssuesConfig(SecretStore(secret_id, _secrets_client, lambda: uuid.uuid4().hex), rule, _events_client)
    prefix, key = os.environ.get(PARAMETER_PREFIX_ENV, ''), os.environ.get(PARAMETER_KEY_ENV, '')
    if not (prefix and key and rule):
        raise IssuesSettingsUnavailable("the deployment names no workspaces' GitHub Issues settings to this function")
    return IssuesConfig(ParameterStore(prefix, workspace, _ssm_client, key), rule, _events_client,
                        enables_schedule=False)


@measure_invocation_cost
def lambda_handler(event: object, context: object) -> dict[str, Any]:
    """voc-engineering-issues-config's entry: ``follow``, ``unfollow`` or ``status``, in the workspace the request
    names or the deployment's; anything else, and a request off its shape, is refused (``IssuesConfigRefused``) before
    the settings or the rule are read."""
    del context
    try:
        action, request = parse_request(event)
    except IssuesConfigRefused:
        logger.warning('engineering issues config: a request refused',
                       extra={'action': str(event.get('action'))[:40] if isinstance(event, Mapping) else ''})
        raise
    workspace = request_workspace(event) if isinstance(event, Mapping) else None   # (parse_request took a Mapping)
    return dispatch(issues_config(workspace), action, request)


def dispatch(config: IssuesConfig, action: str, request: dict[str, Any]) -> dict[str, Any]:
    """``action`` (``parse_request``'s) on ``config``."""
    if action == FOLLOW:
        return config.follow(**request)
    if action == UNFOLLOW:
        return config.unfollow(**request)
    return config.status()
