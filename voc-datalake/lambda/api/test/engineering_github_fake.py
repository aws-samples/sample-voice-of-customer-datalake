"""api.github.com for the engineering agents' two-workspace world (engineering_github_world.py), behind the connectors'
transport seam (engineering/connectors/transport.py ``Transport``): every place (A, B, the deployment) has its own
GitHub Apps, each with its own RSA key, and its own installation of its App, which covers its own private repositories;
the public repositories are GitHub's, the same for everyone.

It answers what the Agents API and the token function (engineering/connectors/app_tokens.py, run for real in the world)
send: an App's code exchanged (no authentication), a call with an App's JWT (verified against that App's own public
key, so a key read from another scope's parameters is refused as GitHub refuses it), a call with an installation token
it minted (bound to its installation: another installation's private repository is a 404), and a fine-grained token's
check (``fine_grained.check_token``). Anything else is a ``AssertionError``: a request the world does not know."""
from __future__ import annotations

import base64
import json
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from functools import cache
from typing import Any, Final
from urllib.parse import unquote, urlsplit

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

from engineering.connectors.transport import Response

__all__ = ['FINE_GRAINED_TOKEN', 'ORG', 'FakeGitHub', 'GitHubApp', 'Installation', 'app_pem', 'public_facts']

#: Every repository's owner on GitHub (a fictional organization).
ORG: Final = 'example-org'
#: The fine-grained token an administrator pastes (fine_grained.TOKEN's shape; the same in every place: they type it).
FINE_GRAINED_TOKEN: Final = 'github_pat_11ABCDEFG0' + 'w' * 40
#: The login GitHub answers for that token.
PAT_LOGIN: Final = 'example-dev'
_MINTED_PREFIX: Final = 'ghs_'


@cache
def _private_key(side: str) -> rsa.RSAPrivateKey:
    """The place's GitHub Apps' RSA key (one per place, made once per process: no key is ever committed)."""
    del side   # (the cache key: each place its own)
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


def app_pem(side: str) -> str:
    """The place's Apps' private key as GitHub hands it out with a conversion (PKCS#8 PEM)."""
    return _private_key(side).private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                            serialization.NoEncryption()).decode()


@dataclass(frozen=True)
class GitHubApp:
    """One App on GitHub: its id, slug, the place whose key it holds and the code that converts it."""

    app_id: str
    slug: str
    side: str
    code: str


@dataclass(frozen=True)
class Installation:
    """One installation of an App on an account, and the private repositories it covers."""

    installation_id: int
    app_id: str
    repositories: tuple[str, ...]


def _answer(status: int, data: object = None, headers: dict[str, str] | None = None) -> Response:
    return Response(status=status, headers=headers or {}, body=json.dumps(data).encode())


def _not_found() -> Response:
    return _answer(404, {'message': 'Not Found'})


def public_facts(name: str, *, private: bool = False) -> dict[str, Any]:
    """GitHub's ``GET /repos/{owner}/{name}`` answer for a repository (its search item and listing too)."""
    return {'full_name': name, 'private': private, 'archived': False, 'fork': False, 'default_branch': 'main',
            'description': f'{name} on GitHub', 'stargazers_count': 42, 'topics': [],
            'license': {'spdx_id': 'MIT', 'name': 'MIT License'}, 'pushed_at': '2026-12-01T09:00:00Z',
            'html_url': f'https://github.com/{name}'}


def _claims(jwt: str) -> dict[str, Any]:
    part = jwt.split('.')[1]
    loaded = json.loads(base64.urlsafe_b64decode(part + '=' * (-len(part) % 4)))
    return loaded if isinstance(loaded, dict) else {}


@dataclass
class FakeGitHub:
    """GitHub over ``apps``, ``installations`` and the ``public`` repositories, and the ``fine_grained`` repositories
    the pasted token may push to."""

    apps: dict[str, GitHubApp]
    installations: dict[int, Installation]
    public: frozenset[str]
    fine_grained: frozenset[str]
    minted: dict[str, int] = field(default_factory=dict)

    # --- who is asking ----------------------------------------------------------------------------------------------

    def _app_of(self, authorization: str) -> GitHubApp | None:
        """The App whose JWT this is, once its signature is that App's own key's; None for anything else."""
        jwt = authorization.removeprefix('Bearer ')
        if jwt.count('.') != 2:
            return None
        app = self.apps.get(str(_claims(jwt).get('iss', '')))
        if app is None:
            return None
        header, claims, signature = jwt.split('.')
        try:
            _private_key(app.side).public_key().verify(
                base64.urlsafe_b64decode(signature + '=' * (-len(signature) % 4)), f'{header}.{claims}'.encode(),
                padding.PKCS1v15(), hashes.SHA256())
        except InvalidSignature:
            return None
        return app

    def _installation_of(self, authorization: str) -> Installation | None:
        return self.installations.get(self.minted.get(authorization.removeprefix('Bearer '), 0))

    # --- the requests -------------------------------------------------------------------------------------------------

    def request(self, method: str, path: str, headers: Any, body: bytes | None) -> Response:
        authorization = str(dict(headers).get('Authorization', ''))
        route, _, _query = path.partition('?')
        route = unquote(route)
        if method == 'POST' and route.startswith('/app-manifests/') and route.endswith('/conversions'):
            return self._conversion(route.split('/')[2])
        if authorization == f'Bearer {FINE_GRAINED_TOKEN}':
            return self._fine_grained(route)
        app = self._app_of(authorization)
        if app is not None:
            return self._as_app(app, method, route, body)
        installation = self._installation_of(authorization)
        if installation is not None:
            return self._as_installation(installation, method, route)
        raise AssertionError(f'GitHub was sent {method} {urlsplit(path).path} with no credential it knows')

    def _conversion(self, code: str) -> Response:
        app = next((app for app in self.apps.values() if app.code == code), None)
        if app is None:
            return _not_found()
        return _answer(201, {'id': int(app.app_id), 'slug': app.slug, 'node_id': f'A_{app.app_id}',
                             'owner': {'login': ORG, 'type': 'Organization'},
                             'html_url': f'https://github.com/apps/{app.slug}', 'pem': app_pem(app.side),
                             'client_id': 'Iv1.example', 'client_secret': 'client-secret-' + 'c' * 30,
                             'webhook_secret': None})

    def _installation_view(self, installation: Installation) -> dict[str, Any]:
        return {'id': installation.installation_id, 'app_id': int(installation.app_id),
                'app_slug': self.apps[installation.app_id].slug, 'suspended_at': None,
                'account': {'login': ORG, 'type': 'Organization'}}

    def _as_app(self, app: GitHubApp, method: str, route: str, body: bytes | None) -> Response:
        own = [found for found in self.installations.values() if found.app_id == app.app_id]
        parts = route.strip('/').split('/')
        if (method, route) == ('GET', '/app/installations'):
            return _answer(200, [self._installation_view(found) for found in own])
        if parts[:2] == ['app', 'installations'] and len(parts) >= 3 and parts[2].isdigit():
            installation = next((found for found in own if found.installation_id == int(parts[2])), None)
            if installation is None:
                return _not_found()
            if method == 'GET' and len(parts) == 3:
                return _answer(200, self._installation_view(installation))
            if method == 'POST' and parts[3:] == ['access_tokens']:
                return self._mint(installation, body)
        if method == 'GET' and parts[0] == 'repos' and parts[3:] == ['installation']:
            name = '/'.join(parts[1:3])
            covering = next((found for found in own if name in found.repositories), None)
            return (_not_found() if covering is None
                    else _answer(200, self._installation_view(covering)))
        raise AssertionError(f'GitHub was sent {method} {route} with an App JWT')

    def _mint(self, installation: Installation, body: bytes | None) -> Response:
        asked = json.loads(body or b'{}')
        named = asked.get('repositories') if isinstance(asked, dict) else None
        if isinstance(named, list) and any(f'{ORG}/{name}' not in installation.repositories for name in named):
            return _answer(422, {'message': 'There is at least one repository that does not exist or is not '
                                            'accessible to the parent installation.'})
        token = f'{_MINTED_PREFIX}{installation.installation_id}x{len(self.minted) + 1}'
        self.minted[token] = installation.installation_id
        expires = (datetime.now(UTC) + timedelta(hours=1)).strftime('%Y-%m-%dT%H:%M:%SZ')
        return _answer(201, {'token': token, 'expires_at': expires})

    def _as_installation(self, installation: Installation, method: str, route: str) -> Response:
        parts = route.strip('/').split('/')
        if (method, route) == ('GET', '/installation/repositories'):
            listed = [public_facts(name, private=True) for name in installation.repositories]
            return _answer(200, {'total_count': len(listed), 'repositories': listed})
        if (method, route) == ('DELETE', '/installation/token'):
            return Response(status=204, headers={}, body=b'')
        if parts[0] == 'repos' and len(parts) >= 3:
            return self._repository(installation, method, '/'.join(parts[1:3]), parts[3:])
        if method == 'GET' and parts[:2] == ['search', 'repositories']:
            return _answer(200, {'total_count': 0, 'items': []})
        raise AssertionError(f'GitHub was sent {method} {route} with an installation token')

    def _repository(self, installation: Installation, method: str, name: str, rest: list[str]) -> Response:
        """A repository's reads (and the label's create) with an installation's token: a public one for anyone, a
        private one for the installation that covers it alone."""
        covered = name in installation.repositories
        if not (covered or name in self.public):
            return _not_found()
        if method == 'GET' and not rest:
            return _answer(200, public_facts(name, private=covered))
        if method == 'GET' and rest[:1] in (['labels'], ['contents']):
            return _not_found()
        if method == 'POST' and rest == ['labels'] and covered:
            return _answer(201, {'name': 'voc-agent'})
        raise AssertionError(f'GitHub was sent {method} /repos/{name}/{"/".join(rest)} with an installation token')

    def _fine_grained(self, route: str) -> Response:
        """The pasted token's check: the repositories it may push to (each public), its login, no private one."""
        if route == '/user':
            return _answer(200, {'login': PAT_LOGIN})
        if route == '/user/repos':
            return _answer(200, [])
        name = route.removeprefix('/repos/')
        if name not in self.fine_grained:
            return _not_found()
        expires = (datetime.now(UTC) + timedelta(days=30)).strftime('%Y-%m-%d 09:00:00 UTC')
        return _answer(200, {**public_facts(name), 'permissions': {'push': True}},
                       {'github-authentication-token-expiration': expires})
