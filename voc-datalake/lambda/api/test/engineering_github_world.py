"""The engineering agents' GitHub in the two-workspace world (engineering_cross_workspace.py ``engineering_world``):
each place's GitHub Apps, installation, connections through them and setup states, the fake GitHub
(engineering_github_fake.py) behind every transport the Agents API opens, and the token function
(engineering/connectors/app_tokens.py) run for real on each invoke, in a context of its own (its own process), over
moto's SSM and that GitHub: it reads an App's key from the scope its request names, so a request that leaves its
workspace's scope reads no key, and GitHub refuses a JWT signed with another place's key.

Each place (A, B, the deployment) holds, in its own scope (``ws/<ws>/…`` parameters, ``CONNECTIONS#<ws>`` rows):

* its App (``app_id``) and a spare one no connection uses (``spare_app``), made through the routes' own code (the
  manifest, then GitHub's code exchanged), their keys in its own parameters;
* its installation of its App (``installation``), covering its three private repositories;
* a connection through its App (``app_connection``), a public repository connected read only (``public_connection``),
  a fork of it (``fork_connection``, owned by ``acting``) and a fine-grained token's connection (``token_connection``);
* a create state and an install state of its App, each minted for ``acting`` (``create_state``, ``install_state``),
  and GitHub's code for a new App (``code``).
"""
from __future__ import annotations

import io
import json
from collections.abc import Callable, Generator
from contextlib import ExitStack, contextmanager
from contextvars import Context
from typing import Any, Final
from unittest.mock import MagicMock, patch

import boto3
from cross_workspace_switch_on_worlds import PLACES, Place
from cross_workspace_worlds import ADA, UNKNOWN
from engineering_case_support import actor_of, inside
from engineering_github_fake import FINE_GRAINED_TOKEN, ORG, FakeGitHub, GitHubApp, Installation

__all__ = [
    'APP_TOKENS_FUNCTION', 'GITHUB_ENV', 'PUBLIC_REPOSITORY', 'TOKEN_REPOSITORY', 'acting', 'app_connection', 'app_id',
    'app_repository', 'code', 'create_state', 'fixed_github_ids', 'fork_connection', 'github_world', 'install_state',
    'installation', 'invoking', 'public_connection', 'spare_app', 'token_connection',
]

#: The token function, as the agents API names it (voc-engineering-app-tokens).
APP_TOKENS_FUNCTION: Final = 'voc-engineering-app-tokens'
PARAMETER_PREFIX: Final = '/voc/engineering/'
WRITE_TOKENS_PATH: Final = '/voc/engineering-token/'
#: What the world adds to the agents API's environment for GitHub.
GITHUB_ENV: Final = {
    'ENGINEERING_APP_TOKENS_FUNCTION': APP_TOKENS_FUNCTION, 'FRONTEND_URL': 'https://app.example.org',
    'GITHUB_APP_WEBHOOK_URL': 'https://api.example.org/v1/webhooks/github_issues',
    'ENGINEERING_TOKEN_PARAMETER_PREFIX': WRITE_TOKENS_PATH}
#: A public repository on GitHub no place has connected (the picker's query, a public connection's): GitHub's, the same
#: for everyone.
PUBLIC_REPOSITORY: Final = f'{ORG}/open-paging'
#: A public repository the pasted fine-grained token may push to, no place's connection yet.
TOKEN_REPOSITORY: Final = f'{ORG}/open-tokens'
_SEEDED: Final = ('A', 'B', 'deployment')
#: Each side's digit: its GitHub numbers (9 digits from a 9, which no epoch of these years holds) carry no word.
_DIGIT: Final = {'A': '1', 'B': '2', 'deployment': '3', UNKNOWN: '4'}


def _number(place: Place, kind: str) -> str:
    """The place's GitHub number of ``kind`` (``app``, ``spare``, ``new``, ``installation``)."""
    d = _DIGIT[place.side]
    return {'app': f'9{d}{d}000001', 'spare': f'9{d}{d}000011', 'new': f'9{d}{d}000111',
            'installation': f'95{d}00000{d}'}[kind]


def app_id(place: Place) -> str:
    """The place's GitHub App, which its connections use."""
    return _number(place, 'app')


def spare_app(place: Place) -> str:
    """The place's second GitHub App, which no connection uses (it can be removed)."""
    return _number(place, 'spare')


def installation(place: Place) -> str:
    """The place's installation of its App (GitHub's number, as text: the route reads it so)."""
    return _number(place, 'installation')


def _code(place: Place, kind: str) -> str:
    """GitHub's code that converts the place's App of ``kind``."""
    return f'code-{place.word}-{kind}'


def code(place: Place) -> str:
    """GitHub's code for the place's new App (the creation's return)."""
    return _code(place, 'new')


def _state(purpose: str, place: Place) -> str:
    return f'{purpose}-{place.word}-'.ljust(43, 'x')


def create_state(place: Place) -> str:
    """The place's create state (the manifest's), minted for ``acting``."""
    return _state('create', place)


def install_state(place: Place) -> str:
    """The place's install state of its App, minted for ``acting``."""
    return _state('install', place)


def acting(place: Place) -> str:
    """Who the place's states and fork are for: B's admin in B; A's admin (whom check 3 sends without the header too)
    in A and the deployment."""
    return PLACES['B'].owner if place.side == 'B' else ADA['sub']


def app_repository(place: Place) -> str:
    return f'{ORG}/{place.word}-app'


def _installed_repository(place: Place) -> str:
    return f'{ORG}/{place.word}-installed'


def _fork_repository(place: Place) -> str:
    return f'{ORG}/{place.word}-fork'


def _upstream(place: Place) -> str:
    return f'{ORG}/open-{place.word}'


def _tokened(place: Place) -> str:
    return f'{ORG}/{place.word}-tokened'


def app_connection(place: Place) -> str:
    return f'{place.word}-app'


def public_connection(place: Place) -> str:
    return f'open-{place.word}'


def fork_connection(place: Place) -> str:
    return f'{place.word}-fork'


def token_connection(place: Place) -> str:
    return f'{place.word}-tokened'


def fixed_github_ids(place: Place) -> frozenset[str]:
    """The place's GitHub numbers, which no mark is written into."""
    return frozenset(_number(place, kind) for kind in ('app', 'spare', 'new', 'installation'))


def _github() -> FakeGitHub:
    places = [PLACES[side] for side in _SEEDED]
    apps = {_number(place, kind): GitHubApp(_number(place, kind), f'voc-agents-{place.word}-{kind}', place.side,
                                            _code(place, kind))
            for place in places for kind in ('app', 'spare', 'new')}
    installations = {int(installation(place)): Installation(int(installation(place)), app_id(place), (
        app_repository(place), _installed_repository(place), _fork_repository(place))) for place in places}
    return FakeGitHub(apps=apps, installations=installations,
                      public=frozenset({PUBLIC_REPOSITORY, TOKEN_REPOSITORY, *map(_upstream, places),
                                        *map(_tokened, places)}),
                      fine_grained=frozenset({TOKEN_REPOSITORY, *map(_tokened, places)}))


def _ssm() -> Any:
    return boto3.client('ssm', region_name='us-east-1')


# ── the token function ──

def _token_function(github: Any) -> Callable[[bytes], dict[str, Any]]:
    """voc-engineering-app-tokens' answer to an invoke's payload, as Lambda gives it: its result, or its refusal as a
    function error (its type and message)."""
    from engineering.connectors import app_tokens
    from engineering.connectors.app_tokens import AppKeyUnavailable, AppTokens, AppTokensRefused, InstallationRefused
    from engineering.connectors.hosts import HostError

    def run(payload: bytes) -> dict[str, Any]:
        event = json.loads(payload)
        tokens = AppTokens(PARAMETER_PREFIX, client=_ssm,
                           transport=github)
        try:
            with patch.object(app_tokens, 'app_tokens', return_value=tokens):
                # (a context of its own: another process, which shares no engineering scope with its caller)
                answer = Context().run(app_tokens.lambda_handler, event, None)
        except (AppTokensRefused, AppKeyUnavailable, InstallationRefused, HostError) as refused:
            error = {'errorType': type(refused).__name__, 'errorMessage': str(refused)}
            return {'StatusCode': 200, 'FunctionError': 'Unhandled', 'Payload': io.BytesIO(json.dumps(error).encode())}
        return {'StatusCode': 200, 'Payload': io.BytesIO(json.dumps(answer).encode())}

    return run


def invoking(github: Any, others: Callable[..., dict[str, Any]]) -> Callable[..., dict[str, Any]]:
    """A direct invoke's answer: the token function's for it, ``others``' for any other function."""
    tokens = _token_function(github)

    def invoke(**request: Any) -> dict[str, Any]:
        if request.get('FunctionName') == APP_TOKENS_FUNCTION:
            return tokens(request['Payload'])
        return others(**request)

    return invoke


# ── the seeding ──

@contextmanager
def _minted_as(raw: str) -> Generator[None]:
    """The next setup state minted is ``raw`` (a fixed value, so a case can name it)."""
    from engineering.connectors import github_apps

    with patch.object(github_apps.secrets, 'token_urlsafe', return_value=raw):
        yield


def _apps(agents: Any, key: str, store: Any, github: Any) -> Any:
    from engineering.connectors.github_apps import GitHubApps

    return GitHubApps(agents, _ssm, PARAMETER_PREFIX, key, store,
                      lambda _request: {}, frontend_url=GITHUB_ENV['FRONTEND_URL'], transport=github)


def _seed_apps(apps: Any, place: Place) -> None:
    """The place's App and spare App, made as an administrator makes them (the manifest, then GitHub's code), and its
    create and install states for ``acting``."""
    from engineering.connectors.github_apps import CREATE, INSTALL

    admin = actor_of(place)
    for kind in ('app', 'spare'):
        manifest = apps.manifest({'account': 'user'}, admin)
        state = manifest['action_url'].rsplit('state=', 1)[1]
        apps.convert({'code': _code(place, kind), 'state': state}, admin)
    person = actor_of(place, acting(place))
    with _minted_as(create_state(place)):
        apps.states.mint(CREATE, person, account='user', webhook=True)
    with _minted_as(install_state(place)):
        apps.states.mint(INSTALL, person, app_id=app_id(place))


def _seed_connections(store: Any, place: Place, github: Any) -> None:
    """The place's connections through its App: one of its own repositories, a public one read only, a fork of that
    one (``acting``'s) and a fine-grained token's."""
    from engineering.connectors.connections import (
        KIND_FORK,
        KIND_PUBLIC_READ,
        AppReference,
        ConnectionRequest,
        ForkReference,
        PublicRead,
    )
    from engineering.connectors.fine_grained import check_token
    from engineering.connectors.token_connections import TokenConnections
    from shared.digests import sha256_hex

    app, number = app_id(place), int(installation(place))
    admin = actor_of(place)
    store.save(app_connection(place), ConnectionRequest(
        host='github', repository=app_repository(place), default_branch='main',
        credential=AppReference(app, number), repository_private=True), admin)
    store.save(public_connection(place), ConnectionRequest(
        host='github', repository=_upstream(place), default_branch='main', credential=PublicRead(app, number),
        repository_private=False, kind=KIND_PUBLIC_READ,
        facts={'stars': 42, 'licence': 'MIT', 'archived': False, 'pushed_at': '2026-12-01T09:00:00Z'}), admin)
    owner = acting(place)
    store.save(fork_connection(place), ConnectionRequest(
        host='github', repository=_fork_repository(place), default_branch='main', repository_private=False,
        credential=ForkReference(app, number, _upstream(place), 'main', sha256_hex(owner), 'MIT'), kind=KIND_FORK,
        facts={'upstream': _upstream(place), 'upstream_connection': public_connection(place),
               'upstream_default_branch': 'main', 'owner_subject': owner, 'owner_name': f'{place.word} admin',
               'licence': 'MIT', 'fork_account': ORG, 'fork_account_type': 'Organization'}), admin)
    TokenConnections(store, check=lambda token, repository, today: check_token(token, repository, today, github)).create(
        {'repository': _tokened(place), 'token': FINE_GRAINED_TOKEN, 'only_this_repository': True,
         'connection_id': token_connection(place)}, actor_of(place, owner))


def github_world(stack: ExitStack, agents: Any, key: str) -> MagicMock:
    """The fake GitHub behind the Agents API's transports and the token function's (its double: every request it was
    sent), and every place's GitHub seeded in its own scope."""
    from engineering.connectors import fine_grained, github_apps
    from engineering.connectors.connections import ConnectionStore

    github = MagicMock(name='github', wraps=_github())
    for module in (github_apps, fine_grained):
        stack.enter_context(patch.object(module, 'HttpsTransport', lambda *_args, **_kwargs: github))
    store = ConnectionStore(agents, _ssm, PARAMETER_PREFIX, key,
                            lambda _connection: [], token_prefix=WRITE_TOKENS_PATH)
    for side in _SEEDED:
        with inside(PLACES[side]):
            _seed_apps(_apps(agents, key, store, github), PLACES[side])
            _seed_connections(store, PLACES[side], github)
    return github
