"""Where voc-engineering-issues-config reads and writes a GitHub Issues source's settings (issues_config.py), by scope
(8.00.00: every workspace's own engineering agents follow that workspace's own source).

* ``SecretStore``: the deployment's source, the github_issues plugin's ``github_issues_<key>`` keys in the shared
  API-credentials secret, read and written whole, as before. ``AWSCURRENT`` and ``AWSPREVIOUS`` are its two stages.
* ``ParameterStore``: a workspace's source, its own credentials parameter of the plugin, ``{prefix}/{ws}/credentials/
  github_issues`` (decision 19, shared/workspace_credentials.py: one SecureString of the plugin's bare keys under the
  deployment's customer-managed key, standard tier, 4096 bytes), what the github_issues ingestor reads in that
  workspace. Its keys are handed to the rule prefixed as the shared secret's are (``github_issues_repos``), so one rule
  serves both, and written back bare. The parameter's version is the stage: the current one, and after a write the
  version before it (``Version - 1``, read as ``name:version``), which must be the one read, as ``AWSPREVIOUS`` must.
  A parameter that does not exist reads as nothing saved (version ``0``).

The workspace is the request's ``workspace_id``, which the Agents API sets from the request's own engineering scope
(issues_sync.py ``IssuesFollow``), never a field a client sent; a store never reads or writes another workspace's
parameter or the shared secret for a workspace. A failed read or write raises ``SettingsReadFailed`` /
``SettingsWriteFailed`` (issues_config.py answers them as ``IssuesSettingsUnavailable``), never quoting a value.
"""
from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from typing import Any, ClassVar, Final, Protocol

from botocore.exceptions import BotoCoreError, ClientError

from engineering.connectors.issues_sync import PLUGIN
from shared.workspace_ids import credentials_parameter_name

CURRENT: Final = 'AWSCURRENT'
PREVIOUS: Final = 'AWSPREVIOUS'
#: The shared secret's limit (shared/aws.py SECRET_STRING_MAX_BYTES) and a standard-tier parameter's.
SECRET_MAX_BYTES: Final = 65536
PARAMETER_MAX_BYTES: Final = 4096
#: A workspace's parameter's keys are the plugin's bare keys; the rule reads them under this prefix.
KEY_PREFIX: Final = f'{PLUGIN}_'
_AWS_ERRORS: Final = (ClientError, BotoCoreError)


class SettingsReadFailed(Exception):
    """The settings could not be read, or are not a JSON object. ``stage`` and the AWS error code only."""

    def __init__(self, stage: str, code: str) -> None:
        super().__init__(stage)
        self.stage = stage
        self.code = code


class SettingsWriteFailed(Exception):
    """The settings could not be written. The AWS error code only."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


class SettingsStore(Protocol):
    """What issues_config.py ``IssuesConfig`` reads and writes a source's settings through (either store below)."""

    max_bytes: ClassVar[int]
    full: ClassVar[str]

    def read(self, stage: str = CURRENT) -> tuple[str, dict[str, Any]]: ...

    def write(self, secrets: Mapping[str, Any]) -> None: ...

    def encoded(self, secrets: Mapping[str, Any]) -> bytes: ...


def _code(error: Exception) -> str:
    if isinstance(error, ClientError):
        return str(error.response.get('Error', {}).get('Code') or 'ClientError')
    return type(error).__name__


def _object(text: str | None, stage: str) -> dict[str, Any]:
    try:
        found = json.loads(text or '{}')
    except ValueError:
        raise SettingsReadFailed(stage, 'not_json') from None
    if not isinstance(found, dict):
        raise SettingsReadFailed(stage, 'not_an_object')
    return found


class SecretStore:
    """The deployment's source: the shared secret ``secret_id`` (Secrets Manager through ``secrets``)."""

    max_bytes: ClassVar[int] = SECRET_MAX_BYTES
    #: The shared secret holds every plugin's settings: the message a full one answers names where to make room.
    full: ClassVar[str] = ("the data sources' settings are full: remove some entries under Administration → Sources → Source "
                   'settings')

    def __init__(self, secret_id: str, secrets: Callable[[], Any], request_token: Callable[[], str]) -> None:
        self._secret_id = secret_id
        self._secrets = secrets
        self._request_token = request_token

    def read(self, stage: str = CURRENT) -> tuple[str, dict[str, Any]]:
        try:
            found = self._secrets().get_secret_value(SecretId=self._secret_id, VersionStage=stage)
        except _AWS_ERRORS as error:
            raise SettingsReadFailed(stage, _code(error)) from None
        return str(found.get('VersionId') or ''), _object(found.get('SecretString'), stage)

    def write(self, secrets: Mapping[str, Any]) -> None:
        try:
            self._secrets().put_secret_value(SecretId=self._secret_id, SecretString=self._text(secrets),
                                             ClientRequestToken=self._request_token())
        except _AWS_ERRORS as error:
            raise SettingsWriteFailed(_code(error)) from None

    @staticmethod
    def _text(secrets: Mapping[str, Any]) -> str:
        """The secret's value: every plugin's keys as one JSON object (the text both written and measured)."""
        return json.dumps(dict(secrets))

    def encoded(self, secrets: Mapping[str, Any]) -> bytes:
        return self._text(secrets).encode()


def _not_found(error: Exception) -> bool:
    return isinstance(error, ClientError) and error.response.get('Error', {}).get('Code') == 'ParameterNotFound'


class ParameterStore:
    """A workspace's source: its credentials parameter of the plugin (SSM through ``ssm``), written under ``key_id``."""

    max_bytes: ClassVar[int] = PARAMETER_MAX_BYTES
    full: ClassVar[str] = ("this workspace's GitHub Issues settings are full: remove some repositories under the workspace's "
                   'Sources → GitHub Issues')

    def __init__(self, prefix: str, ws: str, ssm: Callable[[], Any], key_id: str) -> None:
        self._name = credentials_parameter_name(prefix, ws, PLUGIN)   # (a ValueError for a bad prefix or id)
        self._ssm = ssm
        self._key_id = key_id
        self._written: int | None = None

    def _get(self, name: str, stage: str) -> tuple[str, dict[str, Any]]:
        try:
            found = self._ssm().get_parameter(Name=name, WithDecryption=True)['Parameter']
        except _AWS_ERRORS as error:
            if _not_found(error):
                return '0', {}
            raise SettingsReadFailed(stage, _code(error)) from None
        keys = _object(found.get('Value'), stage)
        return str(found.get('Version') or 0), {f'{KEY_PREFIX}{key}': value for key, value in keys.items()}

    def read(self, stage: str = CURRENT) -> tuple[str, dict[str, Any]]:
        """The current version (``CURRENT``), or the one before the last write (``PREVIOUS``: ``0``, nothing, before
        the first)."""
        if stage == CURRENT:
            return self._get(self._name, stage)
        before = (self._written or 1) - 1
        return ('0', {}) if before < 1 else self._get(f'{self._name}:{before}', stage)

    @staticmethod
    def _text(secrets: Mapping[str, Any]) -> str:
        """The parameter's value: the plugin's bare keys as one JSON object (the text both written and measured)."""
        bare = {key.removeprefix(KEY_PREFIX): value for key, value in secrets.items() if key.startswith(KEY_PREFIX)}
        return json.dumps(bare, ensure_ascii=False)

    def write(self, secrets: Mapping[str, Any]) -> None:
        """Overwrite the parameter whole; the version written is kept for ``read(PREVIOUS)`` (none when SSM answers
        none: the previous then reads as ``0``, never the version read, so the change is applied again)."""
        try:
            answer = self._ssm().put_parameter(Name=self._name, Value=self._text(secrets), Type='SecureString',
                                               KeyId=self._key_id, Overwrite=True, Tier='Standard')
        except _AWS_ERRORS as error:
            raise SettingsWriteFailed(_code(error)) from None
        version = answer.get('Version')
        self._written = version if isinstance(version, int) and not isinstance(version, bool) else None

    def encoded(self, secrets: Mapping[str, Any]) -> bytes:
        return self._text(secrets).encode('utf-8')
