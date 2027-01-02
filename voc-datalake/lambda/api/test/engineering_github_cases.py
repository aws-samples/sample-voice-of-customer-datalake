"""The two-workspace cases of the engineering routes that call GitHub (8.00.00, W7c): a GitHub App's manifest, its
code's exchange, its installation's return, its install link, its check and its removal; a public repository's search
and connection, a fork's start and its upstream's licence; a fine-grained token's connection and its renewal. Each runs
against the fake GitHub of engineering_github_world.py, which gives every place its own Apps, keys, installation and
connections (merged into engineering_cross_workspace.py ``ENGINEERING_CASES``).

A public repository on GitHub and the token an administrator pastes are no place's: each is the same value in every
place (a literal), and each place connects it in its own scope."""
from __future__ import annotations

from typing import Final

from cross_workspace_worlds import RouteCase
from engineering_case_support import HANDLER, case
from engineering_github_fake import FINE_GRAINED_TOKEN
from engineering_github_world import (
    PUBLIC_REPOSITORY,
    TOKEN_REPOSITORY,
    app_id,
    code,
    create_state,
    fork_connection,
    install_state,
    installation,
    public_connection,
    spare_app,
    token_connection,
)

__all__ = ['GITHUB_CASES']

_APPS: Final = '/agents/engineering/github-apps'
_CONNECTION: Final = '/agents/engineering/connections/<connection_id>'
_PAT_ROUTES: Final = 'agents_engineering_token_routes.py'
_USER: Final = {'user': "the account the App or fork is made in (the administrator's own)"}
_MIT: Final = {'MIT': "the upstream's licence as the page showed it (its SPDX id)"}
_PUBLIC: Final = {PUBLIC_REPOSITORY: "a public repository on GitHub, anyone's to read: no place's id"}
_PASTED: Final = {FINE_GRAINED_TOKEN: 'the fine-grained token the administrator pastes (typed: no stored id)'}
_STATE_REFUSED: Final = 400   # (github_apps.STATE_REFUSED: a state not the caller's place's is one uniform 400)

GITHUB_CASES: Final[dict[tuple[str, str], RouteCase]] = {
    (HANDLER, f'POST {_APPS}/manifest'): case(
        no_ids="a new GitHub App of the header's workspace (its hook on the workspace's own address)",
        body={'account': 'user'}, literals=_USER),
    (HANDLER, f'POST {_APPS}/conversions'): case(
        {'code': code, 'state': create_state}, body={'code': '{code}', 'state': '{state}'}, ok_status=201,
        refused_status=_STATE_REFUSED),
    (HANDLER, f'POST {_APPS}/installations'): case(
        {'installation_id': installation, 'state': install_state},
        body={'installation_id': '{installation_id}', 'setup_action': 'install', 'state': '{state}'},
        refused_status=_STATE_REFUSED, literals={'install': "GitHub's setup action"}),
    (HANDLER, f'POST {_APPS}/<app_id>/install'): case({'app_id': spare_app}, body={}),
    (HANDLER, f'POST {_APPS}/<app_id>/check'): case({'app_id': app_id}, body={}),
    (HANDLER, f'DELETE {_APPS}/<app_id>'): case({'app_id': spare_app}),
    (HANDLER, 'GET /agents/engineering/public-repositories'): case(
        no_ids="the header's workspace's App installation reads the public repository",
        query={'q': PUBLIC_REPOSITORY}, literals=_PUBLIC),
    (HANDLER, 'POST /agents/engineering/public-connections'): case(
        no_ids="the public repository connected in the header's workspace, read through its own App installation",
        body={'repository': PUBLIC_REPOSITORY}, ok_status=201, literals=_PUBLIC),
    (HANDLER, f'POST {_CONNECTION}/fork'): case(
        {'connection_id': public_connection}, body={'account': 'user', 'licence': 'MIT'}, literals={**_USER, **_MIT}),
    (HANDLER, f'PUT {_CONNECTION}/upstream'): case(
        {'connection_id': fork_connection}, body={'licence': 'MIT'}, literals=_MIT),
    (_PAT_ROUTES, 'POST /agents/engineering/token-connections'): case(
        no_ids="the repository connected in the header's workspace with the pasted token",
        body={'repository': TOKEN_REPOSITORY, 'token': FINE_GRAINED_TOKEN, 'only_this_repository': True},
        ok_status=201, literals={**_PASTED, TOKEN_REPOSITORY: "a public repository on GitHub: no place's id"}),
    (_PAT_ROUTES, f'PUT {_CONNECTION}/token'): case(
        {'connection_id': token_connection}, body={'token': FINE_GRAINED_TOKEN, 'only_this_repository': True},
        literals=_PASTED),
}
