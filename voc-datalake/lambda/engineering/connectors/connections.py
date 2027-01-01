"""The repository connections, as administrators store them (docs/autonomous-engineering.md, "Repository connectors":
connections and credentials).

A connection is a row in voc-agents and, while it holds a credential, one SSM Parameter Store SecureString:

* the row, ``CONNECTIONS#<ws>`` / ``CONNECTION#<id>``: the host (``github``, or since 7.06.00 ``gitlab``; a row with
  none is GitHub's), the repository (``owner/name``, or a GitLab project's path), the default branch, the GitHub App's
  ids or the day a GitLab token expires (not secret), whether a credential is set, who created and last changed it,
  and its version (each change is conditioned on the version read, so two administrators never overwrite each
  other unseen). A removed connection keeps its row, marked removed (the table's writers never delete: the
  history stays readable), and is listed no more;
* the credential, ``{prefix}<id>`` (``/[<prefix>-]voc/engineering/<id>``, the name the broker's reader reads:
  ``credentials.py``; since 8.00.00 in a workspace other than the deployment's own engineering scope
  ``{prefix}ws/<ws>/<id>``, so two workspaces' connections of one id never share a credential and one's removal never
  deletes the other's: shared/engineering_parameters.py, the one builder of every engineering credential's name),
  standard tier, encrypted with the stack's customer-managed key, holding the JSON the reader
  parses: ``app_id``, ``installation_id``, ``repository`` and ``private_key``; or, for a connection made through one of
  the deployment's GitHub Apps (7.45.00, ``github_apps.py``), the same ids and repository with ``"key": "app"`` in place
  of the key, which the reader resolves to the App's own key, stored once at ``{prefix}_github-app/<app_id>/key``
  (``AppReference``); or a GitLab project's id and path, its project access token and its expiry, once the token
  passed its check against the connection's GitLab instance (``gitlab_api.check_token``: the project's own, role
  Developer, the scopes, an expiry), and since 8.00.00 that instance when it is a self-managed one (``instance``; the
  row's ``gitlab_host``: ``gitlab_instance.py``, named once at the connection's creation, resolved to public addresses
  only, never changed by a later save: 409). It is written here and read only by the broker and the
  checkout cache's writer: this code never reads it back (its role has no ``ssm:GetParameter``), and the private key
  or the token is never answered, logged, put in an error, or stored anywhere but the parameter;
* every change, a create-only audit row ``LOG#<at>#<hex>`` (D4: who, when, what changed: the fields' old and new
  values, and for the credential only ``replaced`` / ``kept`` / ``removed``; and why, when the administrator says: an
  optional ``reason``, one line of at most ``MAX_REASON`` characters, credential-shaped text redacted), written in the
  same transaction as the row. Since 8.00.00 (stream A2, after the owner's decision #14) in an audit partition of its
  own, ``audit_partition``: the deployment's ``AUDIT#engineering#connections``, a workspace's
  ``WS#<ws>#AUDIT#engineering#connections``, which the audit-row guard covers in voc-agents
  (lib/utils/audit-row-guard.ts: no role changes or removes a row there, only the Agents API puts one). So (stream
  R3A) such a row names the administrator by their Cognito ``sub`` alone, and their typed reason is a note row of the
  connections' partition, ``NOTE#<the audit row's sort key>`` (``{note}``, create-only, in the same transaction;
  ``reason_note``), which the audit row names by ``note_sk``. Rows written before then stay in the connections'
  partition (no migration, D1), their ``by_name`` and ``reason`` inline, and are read, exported and deleted with it as
  before.

Since 7.57.00 a connection is of a kind (the row's ``connection_kind``; none: ``repository``, as before): a public
repository read only (``public_read``: ``public_repos.py``; its parameter names the deployment's App installation whose
read-only token reads it, ``PublicRead``), or a fork of one, its App installed on the fork, with the upstream its runs'
pull request goes to (``fork``: ``forks.py``; ``ForkReference``, the owner's subject's sha256 and their acknowledged
licence). A kind never changes: the generic save refuses a connection of another
kind (409), and a read-only connection takes no CI attestation (nothing is pushed to it).

Since 7.60.00 a public repository connected with a fine-grained token limited to it (``fine_grained``:
``token_connections.py``, ``FineGrainedToken``): its parameter is a public repository's (the App installation whose
read-only token reads it, no token), and its write token goes to a parameter of its own beside the connections' path
and outside it, ``{token_prefix}<id>`` (``/[<prefix>-]voc/engineering-token/<id>``, ``fine_grained.parameter_value``),
which only the broker reads (this role writes and deletes it, never reads it). The row keeps the token's login and
expiry, its owner (the saver's subject's sha256, and their name) and when and how it was saved (``token_saved_at``,
``token_acknowledged``); never the token. A save writes the token before the read parameter and both before the row;
a removal deletes the token first. Its audit row says ``token: replaced`` or ``removed``, never the value.

A connection's CI attestation (7.04.00, ``attestations.py``): an administrator confirms the setup guide's points for
it (``attest``) or withdraws the confirmation (``withdraw``); a repository change and a removal void it. Each is a
create-only version row in the attestation's own partition, written in one transaction with the connection's audit
row (``ci_attested``, ``ci_withdrawn``; a void is a change of the save's or the removal's own audit row) and, for an
attestation or a withdrawal, a bump of the connection row's version, so a change of the connection made meanwhile
refuses one of the two (409). The list answers each connection's newest version (one Query of one row each).

The credential is written before the row and removed before the row is marked removed, so a failure between the two
never leaves a removed connection whose credential the broker could still use. A repository change while a run of
the connection is live is refused (409): the run's agents would otherwise read and push to another repository than
the one it started on. That check reads the runs, then writes: a run started between the two is not seen, so what
guarantees it is the broker's own check, which serves a run only while the connection's credential names the run's
repository (``broker.py`` ``OTHER_REPOSITORY``), failing closed. Removing a connection is not refused: it is the way to cut a connection's access (within five
minutes: a warm broker keeps a credential it read that long, ``credentials.py`` ``CACHE_SECONDS``).

Nothing here imports ``cryptography`` (the Agents API ships without the signing layer): the private key's shape is
checked here, and the broker's reader parses the key itself.
"""
from __future__ import annotations

import base64
import binascii
import json
import re
import secrets
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any, Final, Literal, Protocol

from botocore.exceptions import BotoCoreError, ClientError

from engineering.connectors import attestations
from engineering.connectors.attestations import ATTESTED, POINTS, WITHDRAWN
from engineering.connectors.fine_grained import TokenFacts, days_left, utc_today
from engineering.connectors.fine_grained import parameter_value as token_value
from engineering.connectors.gitlab_api import TOKEN, TokenRefused, check_token, is_project_path
from engineering.connectors.gitlab_api import TokenFacts as GitLabTokenFacts
from engineering.connectors.gitlab_instance import DEFAULT_HOST as GITLAB_DEFAULT
from engineering.connectors.gitlab_instance import HostRefused, is_default, parse_host, require_public, stored_host
from engineering.connectors.hosts import FINE_GRAINED as KIND_FINE_GRAINED
from engineering.connectors.identity import DEFAULT_WORKSPACE, current_ws
from engineering.runtime.outputs import AGENT_BRANCH_PREFIX
from engineering.settings import UNNAMED
from shared.digests import sha256_hex
from shared.dynamo_paging import query_all
from shared.engineering_parameters import RESERVED_CONNECTION_IDS, app_parameter, scoped_prefix
from shared.github_rest import GITHUB_NUMBER
from shared.logging import logger
from shared.model_fallback import error_code

#: The env var with the parameters' prefix (``/voc/engineering/``), the broker's and the Agents API's alike.
PARAMETER_PREFIX_ENV: Final = 'ENGINEERING_PARAMETER_PREFIX'
#: The env var with the stack's customer-managed key (its ARN), which encrypts every connection's parameter.
PARAMETER_KEY_ENV: Final = 'ENGINEERING_PARAMETER_KEY'
#: (7.60.00) The env var with the write tokens' prefix (``/[<prefix>-]voc/engineering-token/``), the broker's and the
#: Agents API's alike: beside the connections' path, never under it.
WRITE_TOKENS_PREFIX_ENV: Final = 'ENGINEERING_TOKEN_PARAMETER_PREFIX'
#: (The GitHub Apps' parameters, ``_github-app/<app id>/key`` and ``…/webhook`` under the connections' path of the App's
#: scope, are named by shared/engineering_parameters.py, the one builder: ``app_key_parameter``, below. A leading ``_``
#: is never a connection id, ``CONNECTION_ID``, so they never collide with a connection's.)
#: What a connection's parameter holds in place of a private key when its key is its App's (``AppReference``).
APP_REFERENCE: Final = 'app'


#: The connections' partition in voc-agents, and the prefixes of its rows.
def partition() -> str:
    """In the current engineering scope (engineering/connectors/identity.py ``current_ws``)."""
    return f'CONNECTIONS#{current_ws()}'


ROW_PREFIX: Final = 'CONNECTION#'
LOG_PREFIX: Final = 'LOG#'
#: (8.00.00) The connections' audit partition in the deployment's engineering scope: an engineering audit partition
#: (``AUDIT#engineering…``, whose rows only the Agents API puts: lib/utils/audit-row-guard.ts).
AUDIT_PARTITION: Final = 'AUDIT#engineering#connections'


def audit_partition() -> str:
    """The connections' audit rows' partition in the current engineering scope: ``AUDIT_PARTITION``, or a workspace's
    ``WS#<ws>#AUDIT#engineering#connections`` (shared/engineering_agents_partitions.py ``connections_audit_pk``, the
    same key, which the workspace's export reads)."""
    ws = current_ws()
    return AUDIT_PARTITION if ws == DEFAULT_WORKSPACE else f'WS#{ws}#{AUDIT_PARTITION}'

#: The most connections a deployment keeps (removed ones do not count).
MAX_CONNECTIONS: Final = 20
#: The label each repository connected through the deployment's App gets (7.50.02: issues_sync.py, the token function's
#: ``ensure_label``), the engineering agents' issue trigger's (shared/agents_store.py DEFAULT_ISSUE_LABEL).
ISSUE_LABEL: Final = 'voc-agent'
#: A standard parameter's largest value (a larger one is an advanced parameter, which has a monthly charge).
MAX_PARAMETER_BYTES: Final = 4096
HOSTS: Final = ('github', 'gitlab')
#: A connection id: what a run's ``connection`` names (runtime/interface.py ``check_id``), lower case.
CONNECTION_ID: Final = re.compile(r'[a-z0-9][a-z0-9-]{0,62}')
#: ``owner/name`` as GitHub spells them (the broker's reader holds a stored value to the same rule).
REPOSITORY: Final = re.compile(r'(?P<owner>[A-Za-z0-9][A-Za-z0-9-]{0,38})/(?P<name>[A-Za-z0-9._-]{1,100})')
#: A GitHub App's id or installation id: digits, no leading zero (the broker's reader holds them to the same rule).
APP_NUMBER: Final = GITHUB_NUMBER
_BRANCH: Final = re.compile(r'[A-Za-z0-9][A-Za-z0-9._/-]{0,254}')
#: An unencrypted RSA private key in PEM, PKCS#1 (as GitHub hands an App's key out) or PKCS#8.
_PEM: Final = re.compile(r'-----BEGIN (RSA |)PRIVATE KEY-----\n(?:[A-Za-z0-9+/=]{1,76}\n)+-----END \1PRIVATE KEY-----')
#: rsaEncryption's object identifier (1.2.840.113549.1.1.1) in DER: what a PKCS#8 RSA key's algorithm names.
_RSA_ENCRYPTION: Final = bytes.fromhex('06092a864886f70d010101')
_FIELDS: Final = frozenset({'host', 'repository', 'default_branch', 'credential', 'reason', 'gitlab_host'})
_CREDENTIAL_FIELDS: Final = frozenset({'app_id', 'installation_id', 'private_key'})
#: The row's fields an audit row records the change of (never the private key or the token).
_AUDITED: Final = ('host', 'repository', 'default_branch', 'app_id', 'installation_id', 'token_expires_at',
                   'credential_kind', 'repository_private', 'connection_kind', 'upstream', 'licence',
                   'upstream_default_branch', 'token_login', 'token_owner', 'token_saved_at', 'token_acknowledged',
                   'gitlab_host')
#: (8.00.00, G256) A save that names another GitLab instance for a stored connection (409): the instance is chosen
#: once, when the connection is created.
OTHER_INSTANCE: Final = ('the GitLab instance of a connection is set when it is created and never changes: remove the '
                         'connection and connect the project again on the other instance')
#: A connection's kinds (7.57.00; hosts.py REPOSITORY_KIND, PUBLIC_READ, FORK): the row's ``connection_kind``, none for ``repository``.
KIND_REPOSITORY: Final = 'repository'
KIND_PUBLIC_READ: Final = 'public_read'
KIND_FORK: Final = 'fork'
#: (7.60.00) A public repository connected with a fine-grained token limited to it is of the kind ``KIND_FINE_GRAINED``
#: (hosts.py ``FINE_GRAINED``, the one spelling), its credential of this kind, as the row and the view name it.
FINE_GRAINED_CREDENTIAL: Final = 'fine_grained_token'
_KINDS: Final = (KIND_PUBLIC_READ, KIND_FORK, KIND_FINE_GRAINED)
#: A read-only connection's refusal of a CI attestation.
READ_ONLY_ATTESTATION: Final = ('a read-only connection: the agents push nothing to this repository, so there is no CI '
                                'to attest (its Contribute card makes a fork, whose CI is attested)')
OTHER_KIND: Final = ('this connection is a {kind} connection, which does not change here: remove it and connect the '
                     'repository again')
_MAX_NAME: Final = 128
#: The longest reason a change takes (one line; longer is refused, never cut).
MAX_REASON: Final = 500
#: A CI attestation or withdrawal of a connection that changed after the administrator reviewed it (409).
_REVIEWED_CHANGED: Final = 'the connection changed meanwhile: reload it, review its repository again and try again'
#: The fields of a row the view answers as text or null.
_OPTIONAL_TEXT: Final = ('app_id', 'installation_id', 'token_expires_at', 'created_at', 'created_by', 'updated_at',
                         'updated_by')

Kind = Literal['invalid', 'not_found', 'conflict', 'unavailable']


class GitLabCheck(Protocol):
    """The save's check of a GitLab token (``gitlab_api.check_token``): the token, the project's path, today, and the
    connection's instance (``host``)."""

    def __call__(self, token: str, project: str, today: date, *, host: str) -> GitLabTokenFacts: ...


def app_key_parameter(prefix: str, app_id: str) -> str:
    """The parameter of a GitHub App's key, ``{"app_id", "slug", "private_key"}``, in the running scope (the App's:
    an App belongs to one scope, ``app_tokens.py`` ``app_belongs_to``; a workspace's under its own segment)."""
    return app_parameter(prefix, app_id, 'key')


def app_webhook_parameter(prefix: str, app_id: str) -> str:
    """The parameter of a GitHub App's webhook secret, ``{"webhook_secret"}`` (only when it has a hook), in the running
    scope, as ``app_key_parameter``."""
    return app_parameter(prefix, app_id, 'webhook')


class ConnectionRefused(Exception):
    """A connection change refused: ``kind`` is the answer's status (400, 404, 409, 503), the message a plain
    sentence that never repeats a credential."""

    def __init__(self, kind: Kind, message: str) -> None:
        super().__init__(message)
        self.kind: Kind = kind


def invalid_request(message: str) -> ConnectionRefused:
    """A request refused for its shape (the route's 400), ``message`` saying why."""
    return ConnectionRefused('invalid', message)


@dataclass(frozen=True)
class AppCredential:
    """A GitHub App's credential as a save sends it: the ids, and the private key (``repr`` leaves it out)."""

    app_id: str
    installation_id: int
    private_key: str

    def __repr__(self) -> str:
        return f'AppCredential(app_id={self.app_id!r}, installation_id={self.installation_id!r})'


@dataclass(frozen=True)
class AppReference:
    """A connection made through one of the deployment's GitHub Apps (7.45.00, ``github_apps.py``): the App's id and
    the installation on the repository. No key: the reader resolves it to the App's own (``app_key_parameter``)."""

    app_id: str
    installation_id: int


@dataclass(frozen=True)
class PublicRead:
    """A public repository read only (7.57.00, ``public_repos.py``): the deployment's App installation whose read-only
    token reads it (the repository is not in it: the broker's client mints ``metadata: read`` alone, naming no
    repository). No key: the reader resolves the App's."""

    app_id: str
    installation_id: int


@dataclass(frozen=True)
class ForkReference:
    """A fork of a public repository (7.57.00, ``forks.py``), its App installed on the fork: the App and that
    installation, the upstream and its default branch, the connection owner (``owner``: their subject's sha256) and the
    licence they acknowledged."""

    app_id: str
    installation_id: int
    upstream: str
    upstream_default_branch: str
    owner: str
    licence: str


@dataclass(frozen=True)
class FineGrainedToken:
    """A public repository connected with a fine-grained token (7.60.00, ``token_connections.py``): the deployment's App
    installation whose read-only token reads it, what the token's check found (``fine_grained.TokenFacts``), its owner
    (the saver's subject's sha256) and the token itself (``repr`` leaves it out)."""

    app_id: str
    installation_id: int
    facts: TokenFacts
    owner: str
    token: str = field(repr=False)


@dataclass(frozen=True)
class ProjectToken:
    """A GitLab project access token as a save sends it (``repr`` leaves it out)."""

    token: str

    def __repr__(self) -> str:
        return 'ProjectToken(<redacted>)'


@dataclass(frozen=True)
class ConnectionRequest:
    """A checked save: the host, the repository, the default branch, when the save replaces it the credential (the
    host's own kind), and the administrator's reason ('' for none); for a save through a GitHub App, whether GitHub
    says the repository is private (``repository_private``; None: not known, the stored value kept)."""

    host: str
    repository: str
    default_branch: str
    credential: AppCredential | AppReference | PublicRead | ForkReference | FineGrainedToken | ProjectToken | None
    reason: str = ''
    repository_private: bool | None = None
    #: The connection's kind (7.57.00) and the row's facts of it (a public repository's stars, licence, archived and
    #: last push; a fork's upstream, owner and licence): never a secret.
    kind: str = KIND_REPOSITORY
    facts: Mapping[str, Any] = field(default_factory=dict)
    #: (8.00.00, G256) A GitLab connection's instance as the save names it (``gitlab_instance.parse_host``): None when
    #: the save names none (a new connection: gitlab.com; a stored one: its own, kept).
    gitlab_host: str | None = None


@dataclass(frozen=True)
class Actor:
    """Who makes a change: their subject (the audit's ``by``) and the name the page shows."""

    subject: str
    name: str


def check_connection_id(connection_id: str) -> str:
    if not CONNECTION_ID.fullmatch(connection_id):
        raise invalid_request('the connection id is 1 to 63 lower-case letters, digits or "-", starting with a letter or digit')
    return connection_id


def check_new_connection_id(connection_id: str) -> str:
    """A new connection's id (``check_connection_id``), never one of ``RESERVED_CONNECTION_IDS`` (``ws``: the segment
    a workspace's credentials sit under, shared/engineering_parameters.py says why); a 400 otherwise."""
    check_connection_id(connection_id)
    if connection_id in RESERVED_CONNECTION_IDS:
        raise invalid_request(f'the connection id "{connection_id}" is reserved (a workspace\'s credentials are stored '
                              'under it): choose another')
    return connection_id


def is_branch_name(branch: str) -> bool:
    """A default branch git takes (check-ref-format's rules on an ASCII name) that is not an agent's branch."""
    components = branch.split('/')
    return (bool(_BRANCH.fullmatch(branch)) and '..' not in branch and '@{' not in branch
            and not branch.endswith(('/', '.')) and not branch.startswith(AGENT_BRANCH_PREFIX)
            and all(part and not part.startswith('.') and not part.endswith('.lock') for part in components))


def _repository(value: object, host: str = 'github') -> str:
    if host == 'gitlab':
        if not isinstance(value, str) or not is_project_path(value):
            raise invalid_request('repository is the GitLab project\'s path, as its address shows it (group/project, or '
                           'group/subgroup/project)')
        return value
    match = REPOSITORY.fullmatch(value) if isinstance(value, str) else None
    if match is None or match.group('name') in {'.', '..'}:
        raise invalid_request('repository is the GitHub repository as owner/name')
    return match.group(0)


def is_repository(value: str) -> bool:
    """A repository either host's connections take: GitHub's ``owner/name`` or a GitLab project's path."""
    match = REPOSITORY.fullmatch(value)
    return (match is not None and match.group('name') not in {'.', '..'}) or is_project_path(value)


def _project_token(value: object) -> ProjectToken:
    """A GitLab project access token's shape (``glpat-`` and its body), or a refusal that never quotes it."""
    token = value.get('token') if isinstance(value, dict) and set(value) == {'token'} else None
    if not isinstance(token, str) or not TOKEN.fullmatch(token.strip()):
        raise invalid_request('credential is {token}: the GitLab project access token (glpat-…), pasted whole')
    return ProjectToken(token=token.strip())


def github_number(value: object) -> str | None:
    """A GitHub App's or installation's id as text (a whole number, or its digits, no leading zero), or None."""
    text = str(value) if isinstance(value, int) and not isinstance(value, bool) else value
    return text if isinstance(text, str) and APP_NUMBER.fullmatch(text) else None


def _digits(value: object, name: str) -> str:
    text = github_number(value)
    if text is None:
        raise invalid_request(f'{name} is the GitHub App\'s number (digits only, as its settings page shows it)')
    return text


def _private_key(value: object) -> str:
    """The key, its line ends made ``\\n``, or a refusal that never quotes it."""
    if not isinstance(value, str) or not value.strip():
        raise invalid_request('private_key is the GitHub App\'s private key (the .pem file\'s whole text)')
    key = value.replace('\r\n', '\n').strip() + '\n'
    pem = _PEM.fullmatch(key.rstrip('\n'))
    if pem is None or not _rsa_der(pem.group(0), pkcs1=bool(pem.group(1))):
        raise invalid_request('private_key is an unencrypted RSA private key in PEM (the .pem file GitHub generates for '
                       'the App, pasted whole)')
    return key


def checked_private_key(value: object) -> str:
    """A GitHub App's private key as a connection's credential takes it (``_private_key``: an unencrypted RSA key in
    PEM, its line ends made ``\\n``), or a refusal that never quotes it: also an App's key from GitHub's manifest
    conversion (``github_apps.py``)."""
    return _private_key(value)


def _rsa_der(pem: str, *, pkcs1: bool) -> bool:
    """The PEM's body is base64 DER, and a PKCS#8 one names the RSA algorithm near its start (an EC or other key is
    refused here; the broker's reader parses the key itself)."""
    try:
        der = base64.b64decode(''.join(pem.split('\n')[1:-1]), validate=True)
    except binascii.Error:
        return False
    return der[:1] == b'\x30' and (pkcs1 or _RSA_ENCRYPTION in der[:32])


def _credential(value: object) -> AppCredential:
    if not isinstance(value, dict) or frozenset(value) != _CREDENTIAL_FIELDS:
        raise invalid_request('credential is {app_id, installation_id, private_key}: the GitHub App\'s')
    return AppCredential(app_id=_digits(value['app_id'], 'app_id'),
                         installation_id=int(_digits(value['installation_id'], 'installation_id')),
                         private_key=_private_key(value['private_key']))


def parse_reason(value: object) -> str:
    """Why the change is made, for its audit row: one line (whitespace collapsed), credential-shaped text redacted
    (a pasted key or token never reaches a row), at most ``MAX_REASON`` characters; '' for none."""
    if value is None:
        return ''
    if not isinstance(value, str):
        raise invalid_request(f'reason is text: why the change is made, at most {MAX_REASON} characters')
    from engineering.quality_gate.text import redact

    text = ' '.join(''.join(char if char.isprintable() else ' ' for char in redact(value)).split())
    if len(text) > MAX_REASON:
        raise invalid_request(f'reason is at most {MAX_REASON} characters')
    return text


def parse_request(body: Mapping[str, object]) -> ConnectionRequest:
    """A save's body, each field checked (``ConnectionRefused('invalid')`` naming the field, never its value)."""
    if not set(body) <= _FIELDS or not {'host', 'repository', 'default_branch'} <= set(body):
        raise invalid_request('the body is {host, repository, default_branch, credential?, gitlab_host?, reason?}')
    host = body['host']
    if host not in HOSTS:
        raise invalid_request('host is github or gitlab (gitlab.com, or the instance gitlab_host names)')
    branch = body['default_branch']
    if not isinstance(branch, str) or not is_branch_name(branch):
        raise invalid_request('default_branch is a branch name git accepts (letters, digits, ".", "_", "-" and "/", at most '
                       '255), not an agent\'s voc-agent/ branch')
    credential = body.get('credential')
    parsed = None if credential is None else (_project_token(credential) if host == 'gitlab' else _credential(credential))
    return ConnectionRequest(host=str(host), repository=_repository(body['repository'], str(host)),
                             default_branch=branch, credential=parsed, reason=parse_reason(body.get('reason')),
                             gitlab_host=_gitlab_host(body.get('gitlab_host'), str(host)))


def _gitlab_host(value: object, host: str) -> str | None:
    """(8.00.00, G256) The GitLab instance a save names (``gitlab_instance.parse_host``), None when it names none; a
    GitHub connection names none."""
    if value is None:
        return None
    if host != 'gitlab':
        raise invalid_request('gitlab_host is a GitLab connection\'s own: a GitHub connection names none')
    try:
        return parse_host(value)
    except HostRefused as refused:
        raise invalid_request(str(refused)) from None


@dataclass(frozen=True)
class AttestationRequest:
    """A checked attestation: the points confirmed, the repository and the connection's version the administrator
    reviewed (what the dialog showed), and their reason ('' for none)."""

    points: tuple[str, ...]
    repository: str
    version: int
    reason: str = ''


def parse_attestation(body: Mapping[str, object]) -> AttestationRequest:
    """An attestation's body, ``{points, repository, version, reason?}``: every point of the setup guide confirmed
    (``attestations.POINTS``), the repository and the connection's version the administrator reviewed, and their
    reason; ``ConnectionRefused('invalid')`` naming what is off, never echoing a value."""
    if not set(body) <= {'points', 'repository', 'version', 'reason'} or not {'points', 'repository', 'version'} <= set(body):
        raise invalid_request('the body is {points, repository, version, reason?}: the setup guide\'s points confirmed for '
                       'the repository and the connection version reviewed')
    repository, version = body['repository'], body['version']
    if not isinstance(repository, str) or not is_repository(repository):
        raise invalid_request('repository is the connection\'s repository (owner/name, or a GitLab project\'s path), as the '
                       'attestation reviewed it')
    if isinstance(version, bool) or not isinstance(version, int) or version < 1:
        raise invalid_request('version is the connection\'s version the attestation reviewed (a positive whole number)')
    points = body['points']
    if not isinstance(points, list) or not all(isinstance(point, str) for point in points):
        raise invalid_request('points is the list of the setup guide\'s points confirmed, each by its id')
    if not set(points) <= set(POINTS):
        raise invalid_request(f'points names a point the setup guide does not have (its points: {", ".join(POINTS)})')
    missing = [point for point in POINTS if point not in points]
    if missing:
        raise invalid_request(f'every point of the setup guide is confirmed: not yet {", ".join(missing)}')
    return AttestationRequest(points=POINTS, repository=repository, version=version,
                              reason=parse_reason(body.get('reason')))


def gitlab_parameter_value(facts: GitLabTokenFacts, token: ProjectToken, host: str = GITLAB_DEFAULT) -> str:
    """A GitLab connection's parameter JSON, as the broker's reader parses it (credentials.py ``parse_stored``): the
    project's id and path and the token's expiry as the save's check found them, the token, and (8.00.00) the
    connection's instance when it is not gitlab.com (``instance``)."""
    return json.dumps({'host': 'gitlab', 'project_id': facts.project_id, 'repository': facts.project,
                       'token': token.token, 'expires_at': facts.expires_at,
                       **({} if is_default(host) else {'instance': host})})


def reference_value(repository: str, reference: AppReference) -> str:
    """A connection's parameter JSON when its key is its App's (``credentials.py`` resolves ``"key": "app"``)."""
    return json.dumps({'app_id': reference.app_id, 'installation_id': reference.installation_id,
                       'repository': repository, 'key': APP_REFERENCE})


def public_read_value(repository: str, reference: PublicRead) -> str:
    """A public repository's parameter JSON (7.57.00): the App installation whose read-only token reads it."""
    return json.dumps({'kind': KIND_PUBLIC_READ, 'app_id': reference.app_id,
                       'installation_id': reference.installation_id, 'repository': repository, 'key': APP_REFERENCE})


def fork_value(repository: str, reference: ForkReference) -> str:
    """A fork's parameter JSON (7.57.00), as the broker's reader parses it (``credentials._fork_facts``)."""
    return json.dumps({'kind': KIND_FORK, 'app_id': reference.app_id, 'installation_id': reference.installation_id,
                       'repository': repository, 'key': APP_REFERENCE, 'upstream': reference.upstream,
                       'upstream_default_branch': reference.upstream_default_branch, 'owner': reference.owner,
                       'licence': reference.licence})


def fine_grained_value(repository: str, credential: FineGrainedToken) -> str:
    """A fine-grained connection's read parameter JSON (7.60.00): a public repository's, its kind its own. No token:
    that is in its own parameter (``fine_grained.parameter_value``)."""
    return json.dumps({'kind': KIND_FINE_GRAINED, 'app_id': credential.app_id,
                       'installation_id': credential.installation_id, 'repository': repository, 'key': APP_REFERENCE})


def _value(repository: str,
           credential: AppCredential | AppReference | PublicRead | ForkReference | FineGrainedToken) -> str:
    if isinstance(credential, AppCredential):
        return parameter_value(repository, credential)
    if isinstance(credential, PublicRead):
        return public_read_value(repository, credential)
    if isinstance(credential, FineGrainedToken):
        return fine_grained_value(repository, credential)
    if isinstance(credential, ForkReference):
        return fork_value(repository, credential)
    return reference_value(repository, credential)


def parameter_value(repository: str, credential: AppCredential) -> str:
    """The parameter's JSON, as the broker's reader parses it (credentials.py ``parse_credential``)."""
    value = json.dumps({'app_id': credential.app_id, 'installation_id': credential.installation_id,
                        'repository': repository, 'private_key': credential.private_key})
    if len(value.encode()) > MAX_PARAMETER_BYTES:
        raise invalid_request('private_key is larger than a credential holds (4 KB with the rest): use the App\'s own '
                       '2048-bit key')
    return value


def _name(text: str) -> str:
    return ''.join(char for char in text if char.isprintable())[:_MAX_NAME] or UNNAMED


def kind_of(item: Mapping[str, Any]) -> str:
    """A stored connection's kind (7.57.00): its row's ``connection_kind``, ``repository`` for none."""
    kind = item.get('connection_kind')
    return kind if kind in _KINDS else KIND_REPOSITORY


def _number(value: object) -> int:
    return int(value) if isinstance(value, (int, Decimal)) and not isinstance(value, bool) else 0


def _public_view(item: Mapping[str, Any]) -> dict[str, Any] | None:
    if kind_of(item) != KIND_PUBLIC_READ:
        return None
    return {'stars': _number(item.get('stars')), 'licence': item.get('licence') or None,
            'archived': item.get('archived') is True, 'pushed_at': item.get('pushed_at') or None}


def _fork_view(item: Mapping[str, Any], viewer: str) -> dict[str, Any] | None:
    """A fork's facts (never its owner's subject: ``owned_by_me`` says whether the viewer is the owner)."""
    if kind_of(item) != KIND_FORK:
        return None
    owner = str(item.get('owner_subject') or '')
    return {'upstream': str(item.get('upstream') or ''), 'upstream_connection': item.get('upstream_connection') or None,
            'upstream_default_branch': str(item.get('upstream_default_branch') or ''),
            'owner': str(item.get('owner_name') or UNNAMED), 'owned_by_me': bool(viewer) and owner == viewer,
            'licence': item.get('licence') or None,
            'account': str(item.get('fork_account') or ''), 'account_type': str(item.get('fork_account_type') or '')}


def _token_view(item: Mapping[str, Any], viewer: str) -> dict[str, Any]:
    """A fine-grained connection's token as the list answers it (7.60.00): its login, whose it is and whether the viewer
    saved it (only they give its runs their go); never the token, nor the owner's subject."""
    if kind_of(item) != KIND_FINE_GRAINED:
        return {'login': None, 'saved_by_you': False, 'owner': None}
    owner = str(item.get('token_owner') or '')
    return {'login': item.get('token_login') if isinstance(item.get('token_login'), str) else None,
            'saved_by_you': bool(viewer) and bool(owner) and sha256_hex(viewer) == owner,
            'owner': str(item.get('token_owner_name') or UNNAMED)}


def view(item: Mapping[str, Any], attestation: Mapping[str, Any] | None = None, viewer: str = '',
         today: date | None = None) -> dict[str, Any]:
    """A stored connection as the API answers it: never a secret, only whether the credential is set; and its CI
    attestation's newest version (``attestation``, None for none); since 7.57.00 its kind and, for a public
    repository or a fork, their facts (``viewer``: the caller's subject, whether they own a fork); since 7.60.00 the
    days a token has left on ``today`` (UTC; ``expires_in_days``, any token's), and a fine-grained one's login, owner
    and whether the viewer saved it."""
    texts = {field: item[field] if isinstance(item.get(field), str) and item[field] else None for field in _OPTIONAL_TEXT}
    host = str(item.get('host', 'github'))
    on = today if today is not None else utc_today()
    return {
        'kind': kind_of(item), 'public': _public_view(item), 'fork': _fork_view(item, viewer),
        'connection_id': str(item.get('connection_id', '')), 'host': host,
        # (8.00.00, G256: a GitLab connection's instance, gitlab.com or the self-managed one it was created on)
        **({'gitlab_host': _row_instance(item)} if host == 'gitlab' else {}),
        'repository': str(item.get('repository', '')), 'default_branch': str(item.get('default_branch', '')),
        # (a GitLab connection's token expires on its own date, at most a year out: the page warns before it does)
        'credential': {'kind': _credential_kind(item), 'set': item.get('credential_set') is True,
                       'app_id': texts['app_id'], 'installation_id': texts['installation_id'],
                       'expires_at': texts['token_expires_at'],
                       'expires_in_days': days_left(texts['token_expires_at'], on), **_token_view(item, viewer)},
        **{field: texts[field] for field in ('created_at', 'created_by', 'updated_at', 'updated_by')},
        # (a connection made through a GitHub App: whether GitHub said the repository is private; null: not known)
        'repository_private': item['repository_private'] if isinstance(item.get('repository_private'), bool) else None,
        # (what an attestation names as the version it reviewed: any change of the connection moves it)
        'version': int(item.get('version', 0)),
        'ci_attestation': attestations.view(attestation),
    }


def _row_instance(item: Mapping[str, Any]) -> str:
    """A GitLab row's instance (``gitlab_host``; none: gitlab.com); a value off its rule is shown as stored, never
    reached (the broker's reader refuses its credential: ``credentials.parse_stored``)."""
    try:
        return stored_host(item.get('gitlab_host'))
    except HostRefused:
        return str(item.get('gitlab_host'))


def _credential_kind(item: Mapping[str, Any]) -> str:
    """``project_token`` (GitLab), ``app_reference`` (a GitHub App of the deployment's: its key stored once) or ``app``
    (a GitHub App's key pasted for this connection)."""
    if str(item.get('host', 'github')) == 'gitlab':
        return 'project_token'
    kind = item.get('credential_kind')
    return kind if kind in ('app_reference', KIND_PUBLIC_READ, FINE_GRAINED_CREDENTIAL) else 'app'


def _stored_instance(request: ConnectionRequest) -> str | None:
    """The row's ``gitlab_host``: a GitLab connection's self-managed instance, None (not written) for gitlab.com and
    for a GitHub connection."""
    host = request.gitlab_host
    return host if request.host == 'gitlab' and host is not None and not is_default(host) else None


def _other_instance(earlier: Mapping[str, Any], request: ConnectionRequest) -> bool:
    """Whether a save of a stored GitLab connection names another GitLab instance than the one it was created on."""
    both = earlier.get('host') == 'gitlab' and request.host == 'gitlab'
    return both and (request.gitlab_host or GITLAB_DEFAULT) != _row_instance(earlier)


def _moved(earlier: Mapping[str, Any], request: ConnectionRequest) -> bool:
    """Whether a save points a stored connection elsewhere: another repository, or another host."""
    return earlier.get('repository') != request.repository or earlier.get('host', 'github') != request.host


def _credential_fields(credential: AppCredential | AppReference | PublicRead | ForkReference | FineGrainedToken
                       | ProjectToken | None, facts: GitLabTokenFacts | None,
                       earlier: Mapping[str, Any]) -> dict[str, Any]:
    """The row's facts of its credential (never the secret): a GitHub App's ids (and, for one of the deployment's
    Apps, ``credential_kind: app_reference``, or ``public_read`` for a public repository read through one), or when a
    GitLab token expires; a save without a credential keeps the stored ones (its host unchanged: ``_check_save``)."""
    if isinstance(credential, AppCredential):
        return {'app_id': credential.app_id, 'installation_id': str(credential.installation_id)}
    if isinstance(credential, (AppReference, ForkReference)):
        return {'app_id': credential.app_id, 'installation_id': str(credential.installation_id),
                'credential_kind': 'app_reference'}
    if isinstance(credential, PublicRead):
        return {'app_id': credential.app_id, 'installation_id': str(credential.installation_id),
                'credential_kind': KIND_PUBLIC_READ}
    if isinstance(credential, FineGrainedToken):
        return {'app_id': credential.app_id, 'installation_id': str(credential.installation_id),
                'credential_kind': FINE_GRAINED_CREDENTIAL, 'token_expires_at': credential.facts.expires_at}
    if credential is not None:
        return {'token_expires_at': facts.expires_at if facts is not None else None}
    return {field: earlier.get(field) for field in ('app_id', 'installation_id', 'token_expires_at', 'credential_kind')}


def _key(connection_id: str) -> dict[str, str]:
    return {'pk': partition(), 'sk': f'{ROW_PREFIX}{connection_id}'}


def _row(table: Any, connection_id: str) -> dict[str, Any] | None:
    try:
        return table.get_item(Key=_key(connection_id), ConsistentRead=True).get('Item')
    except (ClientError, BotoCoreError) as exc:
        raise ConnectionRefused('unavailable', 'the connection could not be read: retry') from exc

# (a run's start reads a stored connection's row through shared/engineering_agent_runs.py connection_row since
# 7.47.00, so the agents' heartbeat, which ships without this package, reads it the same way)


def _canceled(error: ClientError) -> bool:
    return error_code(error) in {'TransactionCanceledException', 'ConditionalCheckFailedException'}


class ConnectionStore:
    """The connections over voc-agents (a boto3 ``Table``), SSM (a client) and the runs' registry (``live_runs``: the
    runs of a connection that have not ended). ``gitlab``: the check of a GitLab token against its project when a save
    carries one (``gitlab_api.check_token``, on the connection's instance, ``host``; tests inject a fake), after
    ``public_host`` (``gitlab_instance.require_public``) found a self-managed instance's name public."""

    def __init__(self, table: Any, ssm: Callable[[], Any], prefix: str, key_id: str,
                 live_runs: Callable[[str], Sequence[str]], clock: Callable[[], datetime] = lambda: datetime.now(UTC),
                 gitlab: GitLabCheck | None = None, token_prefix: str = '',
                 public_host: Callable[[str], None] = require_public) -> None:
        self._table = table
        self._ssm = ssm
        self._prefix = prefix
        self._key_id = key_id
        self._live_runs = live_runs
        self._clock = clock
        self._gitlab: GitLabCheck = gitlab if gitlab is not None else check_token
        self._public_host = public_host
        #: (7.60.00) The write tokens' path ('' where the deployment names none: no token connection is stored).
        self._token_prefix = token_prefix

    def _with_instance(self, connection_id: str, request: ConnectionRequest) -> ConnectionRequest:
        """(8.00.00, G256) A GitLab save with its instance named: as the save names it, else the stored connection's
        own (none stored: gitlab.com). A self-managed instance's name is resolved, every answer public, before the
        token is sent there (``HostRefused``: 400). Any other save is as it came."""
        if request.host != 'gitlab':
            return request
        named = request.gitlab_host
        if named is None:
            before = self._row(connection_id) or {}
            live = before.get('removed') is not True and before.get('host') == 'gitlab'
            named = _row_instance(before) if live else GITLAB_DEFAULT
        if not is_default(named):
            try:
                self._public_host(named)
            except HostRefused as refused:
                raise invalid_request(str(refused)) from None
        return replace(request, gitlab_host=named)

    def _checked_token(self, request: ConnectionRequest) -> tuple[ConnectionRequest, GitLabTokenFacts | None]:
        """A GitLab save's token checked against its project on its instance, once, before anything is stored
        (``ConnectionRefused`` saying what to change, never the token): the request with the project's path as GitLab
        spells it, and what the check found. Any other save is as it came."""
        if not isinstance(request.credential, ProjectToken):
            return request, None
        try:
            facts = self._gitlab(request.credential.token, request.repository, self._clock().astimezone(UTC).date(),
                                 host=request.gitlab_host or GITLAB_DEFAULT)
        except TokenRefused as refused:
            raise ConnectionRefused(refused.kind, str(refused)) from None
        return replace(request, repository=facts.project), facts

    # --- reads ------------------------------------------------------------------------------------------------

    def _rows(self) -> list[dict[str, Any]]:
        return partition_rows(self._table, ROW_PREFIX)

    def list(self, viewer: str = '') -> list[dict[str, Any]]:
        """The stored connections (not the removed ones), by id, each with its CI attestation's newest version (one
        Query of one row per connection: at most ``MAX_CONNECTIONS``); ``viewer``: the caller's subject (whether they
        own a fork)."""
        try:
            today = utc_today(self._clock)
            return [view(item, attestations.newest(self._table, str(item.get('connection_id', ''))), viewer, today)
                    for item in self._rows() if item.get('removed') is not True]
        except (ClientError, BotoCoreError) as exc:
            raise ConnectionRefused('unavailable', 'the connections could not be read: retry') from exc

    def _row(self, connection_id: str) -> dict[str, Any] | None:
        return _row(self._table, connection_id)

    def _newest_attestation(self, connection_id: str) -> dict[str, Any] | None:
        try:
            return attestations.newest(self._table, connection_id)
        except (ClientError, BotoCoreError) as exc:
            raise ConnectionRefused('unavailable', 'the CI attestation could not be read: retry') from exc

    # --- writes -----------------------------------------------------------------------------------------------

    def _parameter(self, connection_id: str) -> str:
        if not (self._prefix and self._key_id):
            raise ConnectionRefused('unavailable', 'connections cannot be stored here: the deployment names no '
                                                   'parameter path or key')
        return f'{scoped_prefix(self._prefix)}{connection_id}'

    def _token_parameter(self, connection_id: str) -> str:
        """A fine-grained connection's write token's parameter (7.60.00), beside the connections' path, in the
        request's scope (8.00.00: a workspace's under its own segment, shared/engineering_parameters.py)."""
        if not (self._token_prefix and self._key_id):
            raise ConnectionRefused('unavailable', 'a token connection cannot be stored here: the deployment names no '
                                                   'token path or key')
        return f'{scoped_prefix(self._token_prefix)}{connection_id}'

    def _put_credential(self, name: str, value: str, connection_id: str) -> None:
        try:
            self._ssm().put_parameter(Name=name, Value=value, Type='SecureString', KeyId=self._key_id,
                                      Overwrite=True, Tier='Standard')
        except (ClientError, BotoCoreError) as error:
            logger.warning('engineering connection credential not stored',
                           extra={'connection_id': connection_id, 'error_code': error_code(error)})
            raise ConnectionRefused('unavailable', 'the credential could not be stored: save again') from None

    def _delete_credential(self, name: str, connection_id: str) -> None:
        delete_parameter(self._ssm(), name, logged='engineering connection credential not removed',
                         about={'connection_id': connection_id},
                         refusal='the credential could not be removed: remove it again')

    def _check_save(self, connection_id: str, request: ConnectionRequest, before: Mapping[str, Any] | None) -> None:
        earlier: Mapping[str, Any] = before or {}
        if before is not None and earlier.get('removed') is not True and kind_of(earlier) != request.kind:
            raise ConnectionRefused('conflict', OTHER_KIND.format(kind=kind_of(earlier).replace('_', ' ')))
        if before is not None and earlier.get('removed') is not True and _other_instance(earlier, request):
            # (8.00.00, G256: the instance is the creation's; a save never moves a connection to another one)
            raise ConnectionRefused('conflict', OTHER_INSTANCE)
        if before is None or earlier.get('removed') is True:
            check_new_connection_id(connection_id)
            if request.credential is None:
                raise invalid_request('credential is needed to add a connection')
            if sum(1 for item in self._rows() if item.get('removed') is not True) >= MAX_CONNECTIONS:
                raise ConnectionRefused('conflict', f'at most {MAX_CONNECTIONS} connections: remove one to add another')
        elif request.credential is None and (earlier.get('credential_set') is not True or _moved(earlier, request)):
            raise invalid_request('credential is needed again: the stored one holds the host and repository it was saved with')
        if before is not None and _moved(earlier, request):
            runs = self._live_runs(connection_id)
            if runs:
                raise ConnectionRefused('conflict', f'{len(runs)} run(s) of this connection are live: the repository '
                                                    'changes once they end (or stop them first)')

    def save(self, connection_id: str, request: ConnectionRequest, actor: Actor) -> tuple[dict[str, Any], bool]:
        """Store the connection (its credential first, when the save carries one), with its audit row; the
        connection as stored and whether it was created."""
        check_connection_id(connection_id)
        name = self._parameter(connection_id)
        request, facts = self._checked_token(self._with_instance(connection_id, request))
        try:
            before = self._row(connection_id)
            self._check_save(connection_id, request, before)
        except (ClientError, BotoCoreError) as exc:
            raise ConnectionRefused('unavailable', 'the connection could not be read: retry') from exc
        earlier: Mapping[str, Any] = before or {}
        live = before is not None and earlier.get('removed') is not True
        moved = live and _moved(earlier, request)
        # (a repository change voids the attestation: it stood for the repository the connection had)
        attestation = self._newest_attestation(connection_id) if live else None
        credential = request.credential
        names = (name,)
        if isinstance(credential, FineGrainedToken):
            # (7.60.00: the write token first, in its own parameter, then the read one: both before the row)
            names = (self._token_parameter(connection_id), name)
            self._put_credential(names[0], token_value(credential.facts, credential.owner, credential.token),
                                 connection_id)
        if isinstance(credential, ProjectToken):
            if facts is not None:
                self._put_credential(name, gitlab_parameter_value(facts, credential,
                                                                  request.gitlab_host or GITLAB_DEFAULT), connection_id)
        elif credential is not None:
            try:
                self._put_credential(name, _value(request.repository, credential), connection_id)
            except ConnectionRefused:
                if len(names) > 1:   # (a write token stored before its read parameter failed: never left behind)
                    self._credential_undo(connection_id, names[:1], live, actor)()
                raise
        at, who = self._clock().astimezone(UTC).isoformat(), _name(actor.name)
        # (a save without a credential is one of a live connection whose credential is set: _check_save)
        item: dict[str, Any] = {
            **_key(connection_id), 'connection_id': connection_id, 'host': request.host,
            'repository': request.repository, 'default_branch': request.default_branch, 'credential_set': True,
            # (8.00.00, G256: a self-managed GitLab's instance, as the connection was created on it; none: gitlab.com)
            'gitlab_host': _stored_instance(request),
            **_credential_fields(credential, facts, earlier),
            # (7.57.00: a public repository's or a fork's kind and facts, as the save names them; never a secret)
            **({'connection_kind': request.kind, **request.facts} if request.kind != KIND_REPOSITORY else {}),
            # (GitHub's word at an App's save; another save keeps it while the repository stays)
            'repository_private': (request.repository_private if request.repository_private is not None
                                   else None if moved else earlier.get('repository_private')),
            'created_at': earlier.get('created_at') if live else at,
            'created_by': earlier.get('created_by') if live else who,
            'updated_at': at, 'updated_by': who, 'version': int(earlier.get('version', 0)) + 1,
        }
        item = {key: value for key, value in item.items() if value is not None}
        changes: dict[str, Any] = {
            field: {'from': earlier.get(field) if live else None, 'to': item.get(field)}
            for field in _AUDITED if (not live or earlier.get(field) != item.get(field))
            and (field in item or (live and earlier.get(field) is not None))}
        changes['credential'] = 'replaced' if credential is not None else 'kept'
        if isinstance(credential, FineGrainedToken):
            changes |= {'token': 'replaced'}   # (never the value)
        void = self._void(attestation if moved else None, attestations.REPOSITORY_CHANGED, actor, at)
        if void is not None:
            changes['ci_attestation'] = attestations.VOIDED
        audit, notes = self._audit(connection_id, 'updated' if live else 'created', changes, actor, at,
                                   item['version'], request.reason)
        undo = self._credential_undo(connection_id, names, live, actor) if credential is not None else None
        self._write(item, before, audit, undo=undo, extra=() if void is None else (void,), notes=notes)
        logger.info('engineering connection saved', extra={'connection_id': connection_id, 'connection_created': not live,
                                                            'credential_replaced': credential is not None,
                                                            'host': request.host})
        return view(item, attestation if void is None else void['Put']['Item'], actor.subject,
                    utc_today(self._clock)), not live

    def _void(self, attestation: Mapping[str, Any] | None, cause: str, actor: Actor, at: str) -> dict[str, Any] | None:
        """The transaction's Put voiding ``attestation`` when it is one (``attestations.void_put``), else None."""
        return attestations.void_put(self._table.name, attestation, cause, by=_name(actor.subject),
                                     by_name=_name(actor.name), at=at)

    def remove(self, connection_id: str, actor: Actor, reason: str = '') -> None:
        """Remove the connection: its credential first (the broker refuses its runs once its cached copy goes), then
        its row is marked removed, with its audit row (``reason``, checked by ``parse_reason``, on it). 404 for a
        connection that is not stored."""
        check_connection_id(connection_id)
        name = self._parameter(connection_id)
        before = self._row(connection_id)
        if before is None or before.get('removed') is True:
            raise ConnectionRefused('not_found', 'Connection not found')
        attestation = self._newest_attestation(connection_id)
        names = (name,)
        if kind_of(before) == KIND_FINE_GRAINED:
            # (7.60.00: the write token goes first, so a failure after it never leaves a token behind a removed row)
            names = (self._token_parameter(connection_id), name)
            self._delete_credential(names[0], connection_id)
        self._delete_credential(name, connection_id)
        at = self._clock().astimezone(UTC).isoformat()
        version = int(before.get('version', 0)) + 1
        item = {**before, 'removed': True, 'credential_set': False, 'removed_at': at,
                'removed_by': _name(actor.name), 'version': version}
        changes = {'repository': {'from': before.get('repository'), 'to': None}, 'credential': 'removed',
                   **({'token': 'removed'} if len(names) > 1 else {})}
        void = self._void(attestation, attestations.CONNECTION_REMOVED, actor, at)
        if void is not None:
            changes['ci_attestation'] = attestations.VOIDED
        audit, notes = self._audit(connection_id, 'removed', changes, actor, at, version, reason)
        self._write(item, before, audit, undo=self._credential_undo(connection_id, names, True, actor),
                    extra=() if void is None else (void,), notes=notes)
        logger.info('engineering connection removed', extra={'connection_id': connection_id})

    # --- the CI attestation ----------------------------------------------------------------------------------------

    def _live_row(self, connection_id: str) -> dict[str, Any]:
        row = self._row(check_connection_id(connection_id))
        if row is None or row.get('removed') is True:
            raise ConnectionRefused('not_found', 'Connection not found')
        return row

    def stored_row(self, connection_id: str) -> dict[str, Any]:
        """A stored connection's row (never a secret: the credential is in SSM), 404 for one not stored: what the
        fork workflow reads of a public repository's or a fork's facts (``forks.py``)."""
        return self._live_row(connection_id)

    def attest(self, connection_id: str, request: AttestationRequest, actor: Actor) -> tuple[dict[str, Any], bool]:
        """Record an administrator's confirmation of the setup guide's points (``parse_attestation``) for the
        repository they reviewed: the new version and True, or the one that already holds and False (nothing
        written). It is the connection's only while the connection still holds that repository at that version:
        409 otherwise (another administrator changed it after the dialog was shown), checked on the row read and
        again in the transaction's own condition, so a change landing in between refuses the write. 404 for a
        connection that is not stored."""
        row = self._live_row(connection_id)
        if kind_of(row) == KIND_PUBLIC_READ:
            raise ConnectionRefused('conflict', READ_ONLY_ATTESTATION)
        if row.get('repository') != request.repository or int(row.get('version', 0)) != request.version:
            raise ConnectionRefused('conflict', _REVIEWED_CHANGED)
        newest = self._newest_attestation(connection_id)
        if attestations.is_attested(newest, request.repository):
            return attestations.view(newest) or {}, False
        at = self._clock().astimezone(UTC).isoformat()
        item = attestations.version_row(connection_id, attestations.version_of(newest) + 1, ATTESTED,
                                        request.repository, by=_name(actor.subject), by_name=_name(actor.name), at=at,
                                        points=request.points, reason=request.reason)
        self._attestation_write(row, item, newest, actor, request.reason)
        logger.info('engineering CI attestation recorded', extra={'connection_id': connection_id,
                                                                   'attestation_version': item['version']})
        return attestations.view(item) or {}, True

    def withdraw(self, connection_id: str, actor: Actor, reason: str = '') -> None:
        """Withdraw the connection's attestation (a new version, ``withdrawn``): the broker refuses every push and pull
        request on it again. 404 when none holds."""
        row = self._live_row(connection_id)
        repository = str(row.get('repository', ''))
        newest = self._newest_attestation(connection_id)
        if not attestations.is_attested(newest, repository):
            raise ConnectionRefused('not_found', 'no CI attestation holds for this connection')
        at = self._clock().astimezone(UTC).isoformat()
        item = attestations.version_row(connection_id, attestations.version_of(newest) + 1, WITHDRAWN, repository,
                                        by=_name(actor.subject), by_name=_name(actor.name), at=at, reason=reason)
        self._attestation_write(row, item, newest, actor, reason)
        logger.info('engineering CI attestation withdrawn', extra={'connection_id': connection_id,
                                                                    'attestation_version': item['version']})

    def _attestation_write(self, row: Mapping[str, Any], item: Mapping[str, Any], newest: Mapping[str, Any] | None,
                           actor: Actor, reason: str) -> None:
        """The version row, the connection's audit row and a bump of the connection row's version, in one transaction.
        The bump is conditioned on the version read and on the row still holding the version row's repository (the one
        reviewed), so a change of the connection made meanwhile, its repository's above all, refuses this (409)."""
        connection_id = str(item['connection_id'])
        version = int(row.get('version', 0)) + 1
        action = 'ci_attested' if item['state'] == ATTESTED else 'ci_withdrawn'
        changes = {'ci_attestation': {'from': None if newest is None else newest.get('state'), 'to': item['state'],
                                      'version': item['version'], 'repository': item['repository']}}
        audit, notes = self._audit(connection_id, action, changes, actor, str(item['at']), version, reason)
        try:
            self._table.meta.client.transact_write_items(TransactItems=[
                {'Update': {'TableName': self._table.name, 'Key': _key(connection_id),
                            'UpdateExpression': 'SET #version = :version',
                            'ConditionExpression': ('#version = :read AND #repository = :reviewed '
                                                    'AND attribute_not_exists(removed)'),
                            'ExpressionAttributeNames': {'#version': 'version', '#repository': 'repository'},
                            'ExpressionAttributeValues': {':version': version, ':read': row.get('version', 0),
                                                          ':reviewed': item['repository']}}},
                {'Put': {'TableName': self._table.name, 'Item': dict(item),
                         'ConditionExpression': 'attribute_not_exists(sk)'}},   # (D1: create-only)
                {'Put': {'TableName': self._table.name, 'Item': audit, 'ConditionExpression': 'attribute_not_exists(sk)'}},
                *_note_puts(self._table.name, notes),
            ])
        except (ClientError, BotoCoreError) as error:
            logger.warning('engineering CI attestation not recorded', extra={
                'connection_id': connection_id, 'error_code': error_code(error)})
            if isinstance(error, ClientError) and _canceled(error):
                raise ConnectionRefused('conflict', _REVIEWED_CHANGED) from None
            raise ConnectionRefused('unavailable', 'the CI attestation could not be recorded: try again') from None

    def _audit(self, connection_id: str, action: str, changes: Mapping[str, Any], actor: Actor, at: str,
               version: int, reason: str = '') -> tuple[dict[str, Any], list[dict[str, Any]]]:
        """The change's create-only audit row (D4): who, when, what; never the private key; and, when given, why, on
        its note row (stream R3A: ``audit_row``, ``reason_note``)."""
        row = audit_row({'connection_id': connection_id}, action, changes, actor, at, version, reason)
        return row, reason_note(row, reason)

    def _credential_undo(self, connection_id: str, names: tuple[str, ...], live: bool,
                         actor: Actor) -> Callable[[], None]:
        """What a changed credential needs when its row is not written: a new connection's parameter is deleted
        again, unless another save stored the connection meanwhile (``_undo_new``); a stored connection's row is
        marked credential not set (its parameter, replaced or deleted, no longer matches the row, so the page says so
        and the next save needs the credential; the broker still refuses a run whose repository the parameter does
        not name)."""
        if not live:
            return lambda: self._undo_new(connection_id, names, actor)
        return lambda: self._mark_unset(connection_id, actor)

    def _undo_new(self, connection_id: str, names: tuple[str, ...], actor: Actor) -> None:
        """A new connection's save whose row was not written: two administrators adding the same id at once both put
        the parameter, and the save that wrote its row first won. The row is read again: with none stored (or a
        removed one) the parameter is deleted; once a save stored one, the parameter is never deleted (it may be the
        winner's), but it may hold this save's credential instead, so the stored row is marked credential not set
        (its next save needs the credential; the broker refuses a run whose repository the parameter does not name).
        After a delete the row is read once more: a save that put its parameter just before the delete and wrote its
        row after it is marked not set too. A row that cannot be read is taken as none: the parameter is deleted,
        failing closed (a winner's runs are refused until its credential is saved again).

        One ordering is not prevented: this save's row write fails for another reason than a conflict, another save
        puts its parameter, this undo (finding no row yet) deletes it, and the other save's row is written after the
        second read. SSM has no conditional delete and this role cannot read a parameter, so the delete cannot be
        held to this save's own version. It fails closed: that row says its credential is set with none behind it,
        so the broker reads no credential and refuses every run on the connection (503) until it is saved again
        with its credential; no run is ever served with another save's credential."""
        try:
            row = self._row(connection_id)
        except ConnectionRefused:
            row = None
        if row is None or row.get('removed') is True:
            for name in names:   # (a fine-grained connection's write token and its read parameter, 7.60.00)
                self._delete_credential(name, connection_id)
            row = self._row(connection_id)
        if row is not None and row.get('removed') is not True and row.get('credential_set') is True:
            self._mark_unset(connection_id, actor)

    def _mark_unset(self, connection_id: str, actor: Actor) -> None:
        at = self._clock().astimezone(UTC).isoformat()
        try:
            row = self._row(connection_id)
            if row is None:
                return
            version = int(row.get('version', 0)) + 1
            audit, _no_note = self._audit(connection_id, 'credential_unset', {'credential': 'not recorded'}, actor, at,
                                          version)
            self._table.meta.client.transact_write_items(TransactItems=[
                {'Update': {'TableName': self._table.name, 'Key': _key(connection_id),
                            'UpdateExpression': 'SET credential_set = :unset, #version = :version',
                            'ConditionExpression': '#version = :read',
                            'ExpressionAttributeNames': {'#version': 'version'},
                            'ExpressionAttributeValues': {':unset': False, ':version': version,
                                                          ':read': row.get('version', 0)}}},
                {'Put': {'TableName': self._table.name, 'Item': audit, 'ConditionExpression': 'attribute_not_exists(sk)'}},
            ])
        except (ClientError, BotoCoreError):
            raise ConnectionRefused('unavailable', 'the connection could not be recorded') from None

    def _write(self, item: Mapping[str, Any], before: Mapping[str, Any] | None, audit: Mapping[str, Any],
               undo: Callable[[], None] | None = None, extra: Sequence[Mapping[str, Any]] = (),
               notes: Sequence[Mapping[str, Any]] = ()) -> None:
        """The row and its audit row in one transaction, the row conditioned on the version read (``extra``: the
        attestation's void, when the change voids it; ``notes``: the audit row's note row, a person's reason)."""
        try:
            put_with_audit(self._table, item, before, audit, extra, notes)
        except (ClientError, BotoCoreError) as error:
            if undo is not None:
                try:
                    undo()   # (the credential changed for a row that was not written: _credential_undo)
                except ConnectionRefused:
                    logger.exception('engineering connection credential and row disagree',
                                 extra={'connection_id': item.get('connection_id')})
            logger.warning('engineering connection not recorded', extra={
                'connection_id': item.get('connection_id'), 'error_code': error_code(error)})
            if isinstance(error, ClientError) and _canceled(error):
                raise ConnectionRefused('conflict', 'the connection changed meanwhile: reload it and save again') \
                    from None
            raise ConnectionRefused('unavailable', 'the connection could not be saved: save again') from None


def partition_rows(table: Any, prefix: str) -> list[dict[str, Any]]:
    """Every row of the connections' partition whose sort key starts with ``prefix`` (``CONNECTION#``, an App's
    ``GITHUB_APP#``, a connection's ``ISSUES#``), read consistently, every page; an AWS error raises as boto3 raised it."""
    return query_all(table, {
        'KeyConditionExpression': 'pk = :pk AND begins_with(sk, :prefix)', 'ConsistentRead': True,
        'ExpressionAttributeValues': {':pk': partition(), ':prefix': prefix}})


def delete_parameter(ssm: Any, name: str, *, logged: str, about: Mapping[str, str], refusal: str) -> None:
    """Delete one SSM parameter (one already gone is fine); a failure is logged as ``logged`` with ``about`` and the
    AWS error code, and refused as ``ConnectionRefused('unavailable', refusal)``."""
    try:
        ssm.delete_parameter(Name=name)
    except ssm.exceptions.ParameterNotFound:
        return   # (already gone)
    except (ClientError, BotoCoreError) as error:
        logger.warning(logged, extra={**about, 'error_code': error_code(error)})
        raise ConnectionRefused('unavailable', refusal) from None


#: (8.00.00, stream R3A) A note row's sort-key prefix, in the connections' partition: what a person typed (a change's
#: reason), beside the audit row that names it by ``note_sk``.
NOTE_PREFIX: Final = 'NOTE#'


def audit_row(about: Mapping[str, str], action: str, changes: Mapping[str, Any], actor: Actor, at: str, version: int,
              reason: str = '') -> dict[str, Any]:
    """A create-only audit row of the connections' audit partition (``audit_partition``, D4): what it is about
    (``{connection_id}``, or a GitHub App's ``{app_id}``: ``github_apps.py``), the action, the changes, who and when;
    never a secret. (Stream R3A) The audit-row guard lets no role change a row there, so no erasure could take anything
    out of one: who is their Cognito ``sub`` alone (the name is read at answer time, never stored there), and a given
    reason, typed by a person, is not on it: it is named by ``note_sk``, the sort key of its note row in the connections'
    partition (``reason_note``), which is no audit partition."""
    row = {'pk': audit_partition(), 'sk': f'{LOG_PREFIX}{at}#{secrets.token_hex(4)}', **about, 'action': action,
           'changes': dict(changes), 'by': _name(actor.subject), 'at': at, 'version': version}
    return {**row, 'note_sk': f'{NOTE_PREFIX}{row["sk"]}'} if reason else row


def reason_note(audit: Mapping[str, Any], reason: str) -> list[dict[str, Any]]:
    """The note row of ``audit``'s ``reason`` (none without one): ``{pk: the connections' partition, sk: its
    note_sk, note}``, create-only, written in the audit row's transaction."""
    if not reason or 'note_sk' not in audit:
        return []
    return [{'pk': partition(), 'sk': str(audit['note_sk']), 'note': reason}]


def _note_puts(table: str, notes: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    return [{'Put': {'TableName': table, 'Item': dict(note), 'ConditionExpression': 'attribute_not_exists(sk)'}}
            for note in notes]


def put_with_audit(table: Any, item: Mapping[str, Any], before: Mapping[str, Any] | None, audit: Mapping[str, Any],
                   extra: Sequence[Mapping[str, Any]] = (), notes: Sequence[Mapping[str, Any]] = ()) -> None:
    """``item`` (a new row when ``before`` is None, else conditioned on the version ``before`` read) and its audit row
    (``audit_row``) in one transaction, with ``extra``'s writes and, last, the audit row's note rows (``reason_note``);
    botocore's errors raised as they come."""
    condition: dict[str, Any] = {'ConditionExpression': 'attribute_not_exists(sk)'} if before is None else {
        'ConditionExpression': '#version = :version', 'ExpressionAttributeNames': {'#version': 'version'},
        'ExpressionAttributeValues': {':version': before.get('version', 0)}}
    table.meta.client.transact_write_items(TransactItems=[
        {'Put': {'TableName': table.name, 'Item': dict(item), **condition}},
        {'Put': {'TableName': table.name, 'Item': dict(audit),
                 'ConditionExpression': 'attribute_not_exists(sk)'}},   # (D1: create-only)
        *(dict(write) for write in extra),
        *_note_puts(table.name, notes),
    ])


def write_audited(table: Any, item: Mapping[str, Any], before: Mapping[str, Any] | None, audit: Mapping[str, Any],
                  *, logged: str, about: Mapping[str, object], changed: str, failed: str,
                  notes: Sequence[Mapping[str, Any]] = ()) -> None:
    """``put_with_audit`` (with ``notes``, the audit row's note rows), a failure logged as ``logged`` (``about`` and
    the AWS error code) and refused: a change made meanwhile as ``changed`` (409), any other as ``failed`` (503)."""
    try:
        put_with_audit(table, item, before, audit, notes=notes)
    except (ClientError, BotoCoreError) as error:
        logger.warning(logged, extra={**about, 'error_code': error_code(error)})
        if isinstance(error, ClientError) and _canceled(error):
            raise ConnectionRefused('conflict', changed) from None
        raise ConnectionRefused('unavailable', failed) from None


def display_name(text: str) -> str:
    """A person's name as a row keeps it (printable, at most 128 characters; ``UNNAMED`` for none)."""
    return _name(text)


def live_runs_of(runs: Any) -> Callable[[str], list[str]]:
    """The runs of a connection that have not ended, from the runs' registry (``runtime/runs.py`` RunStore: the
    runs the supervisor watches, one Query, then each listed run's META, read consistently)."""
    from engineering.runtime.runs import ENDED

    def live(connection_id: str) -> list[str]:
        found = []
        for run_id in runs.listed():
            run = runs.get(run_id)
            if run is not None and run.connection == connection_id and run.status not in ENDED:
                found.append(run_id)
        return found

    return live
