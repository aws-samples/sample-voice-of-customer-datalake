"""Access-token verification (shared/mcp_oauth_jwt.py): every refusal the MCP server relies on."""
from __future__ import annotations

import time

import pytest
import time_machine

from shared.mcp_oauth_config import oauth_config
from shared.mcp_oauth_jwt import (
    InvalidToken,
    JwksCache,
    JwksUnavailable,
    public_key_from_jwk,
    verify_access_token,
)
from shared.mcp_oauth_jwt_parts import unverified_claims
from shared.test.mcp_oauth_fixtures import (
    CLIENTS,
    KID,
    RESOURCE,
    access_claims,
    jwk,
    jwks_cache,
    oauth_env,
    sign,
    signing_key,
    unsigned,
)


@pytest.fixture
def config():
    with oauth_env():
        loaded = oauth_config()
        assert loaded is not None
        yield loaded


def _verify(token, config, cache=None):
    return verify_access_token(token, config, now=time.time(), cache=cache or jwks_cache())


def test_a_valid_token_yields_its_claims(config):
    claims = _verify(sign(access_claims()), config)
    assert claims.sub == 'sub-alice'
    assert claims.username == 'alice'
    assert claims.client_id == CLIENTS['kiro']
    assert claims.origin_jti == 'chain-1'
    assert f'{RESOURCE}/write' in claims.scopes


REFUSED = [
    ({'iss': 'https://cognito-idp.us-east-1.amazonaws.com/other_pool'}, 'wrong issuer'),
    ({'token_use': 'id'}, 'not an access token'),
    ({'client_id': 'the-web-app-client'}, 'not an MCP client'),
    ({'exp': lambda now: now - 1}, 'expired'),
    ({'iat': lambda now: now + 3600}, 'issued in the future'),
    ({'aud': 'https://elsewhere.example.com/mcp'}, 'wrong audience'),
    ({'aud': [RESOURCE, 'https://elsewhere.example.com']}, 'wrong audience'),
    ({'origin_jti': None}, 'no origin_jti'),
    ({'sub': None}, 'no sub'),
    ({'username': None}, 'no username'),
    ({'exp': True}, 'no exp'),
]


def _claims(overrides):
    """The case's claims, a time (a function of now) taken when the test runs, never when it was collected."""
    now = int(time.time())
    return access_claims(**{name: value(now) if callable(value) else value for name, value in overrides.items()})


@pytest.mark.parametrize(('overrides', 'reason'), REFUSED, ids=[reason for _overrides, reason in REFUSED])
def test_claims_that_fail_are_refused(config, overrides, reason):
    with pytest.raises(InvalidToken, match=reason):
        _verify(sign(_claims(overrides)), config)


#: The cases whose times are functions of now (taken when the test runs): the two the clock decides.
CLOCK_CASES = [case for case in REFUSED if any(callable(value) for value in case[0].values())]
assert [reason for _overrides, reason in CLOCK_CASES] == ['expired', 'issued in the future']


@pytest.mark.parametrize(('overrides', 'reason'), CLOCK_CASES, ids=[reason for _overrides, reason in CLOCK_CASES])
def test_the_clock_cases_hold_when_the_test_runs_hours_after_collection(config, overrides, reason):
    """A full run reaches these tests an hour or more after it collected them: each time is taken when the test runs
    (an iat built at collection falls behind the clock and is accepted; an exp built then only ages further)."""
    with time_machine.travel(time.time() + 2 * 3600, tick=False), pytest.raises(InvalidToken, match=reason):
        _verify(sign(_claims(overrides)), config)


def test_a_matching_audience_is_accepted_canonically(config):
    claims = _verify(sign(access_claims(aud='HTTPS://ABC123.execute-api.us-east-1.amazonaws.com/v1/mcp/global/')), config)
    assert claims.sub == 'sub-alice'


@pytest.mark.parametrize('alg', ['none', 'HS256', 'RS512', 'ES256'])
def test_any_algorithm_but_rs256_is_refused(config, alg):
    with pytest.raises(InvalidToken, match='unsupported algorithm'):
        _verify(unsigned(access_claims(), alg=alg), config)


def test_an_hs256_token_keyed_with_the_public_key_is_refused(config):
    header = {'alg': 'HS256', 'kid': KID}
    with pytest.raises(InvalidToken, match='unsupported algorithm'):
        _verify(sign(access_claims(), header=header), config)


def test_a_signature_by_another_key_is_refused(config):
    with pytest.raises(InvalidToken, match='bad signature'):
        _verify(sign(access_claims(), key=signing_key('attacker')), config)


def test_a_tampered_payload_is_refused(config):
    head, _payload, signature = sign(access_claims()).split('.')
    forged = sign(access_claims(sub='sub-root')).split('.')[1]
    with pytest.raises(InvalidToken, match='bad signature'):
        _verify(f'{head}.{forged}.{signature}', config)


def test_an_unknown_kid_is_refused(config):
    with pytest.raises(InvalidToken, match='unknown key id'):
        _verify(sign(access_claims(), header={'alg': 'RS256', 'kid': 'other'}), config)


@pytest.mark.parametrize('token', ['', 'abc', 'a.b', 'a.b.c.d', 'eyJ.eyJ.', 'x' * 9000])
def test_garbage_is_refused(config, token):
    with pytest.raises(InvalidToken):
        _verify(token, config)


def test_a_jwks_fault_is_unavailable_not_invalid(config):
    def broken(_url):
        raise JwksUnavailable('down')
    with pytest.raises(JwksUnavailable):
        _verify(sign(access_claims()), config, JwksCache(fetch=broken))


def test_the_jwks_is_cached_and_reread_only_for_an_unknown_kid_after_the_floor(config):
    calls: list[str] = []
    clock = [0.0]

    def fetch(url):
        calls.append(url)
        return {'keys': [jwk()]}

    cache = JwksCache(fetch=fetch, clock=lambda: clock[0])
    token = sign(access_claims())
    _verify(token, config, cache)
    _verify(token, config, cache)
    assert len(calls) == 1
    assert calls[0] == 'https://cognito-idp.us-east-1.amazonaws.com/us-east-1_e2e/.well-known/jwks.json'
    unknown = sign(access_claims(), header={'alg': 'RS256', 'kid': 'rotated'})
    with pytest.raises(InvalidToken):
        _verify(unknown, config, cache)
    assert len(calls) == 1  # within the refresh floor
    clock[0] = 61
    with pytest.raises(InvalidToken):
        _verify(unknown, config, cache)
    assert len(calls) == 2
    clock[0] = 61 + 3600
    _verify(token, config, cache)
    assert len(calls) == 3  # TTL


@pytest.mark.parametrize('overrides', [
    {'kty': 'EC'}, {'use': 'enc'}, {'alg': 'RS512'}, {'n': 'AQAB'}, {'e': 7},
])
def test_jwks_entries_that_are_not_rs256_signing_keys_are_ignored(overrides):
    assert public_key_from_jwk({**jwk(), **overrides}) is None


def test_unverified_claims_only_decodes():
    decoded = unverified_claims(sign(access_claims()))
    assert decoded is not None
    assert decoded['sub'] == 'sub-alice'
    assert unverified_claims('not-a-jwt') is None
    assert unverified_claims(None) is None


def _verified_or_refused(token, config):
    """``(the caller's sub, None)`` for a token the verifier accepts, ``(None, its reason)`` for one it refuses: a
    boundary case compares its outcome: an accepted case fails at the assert, never by a raise."""
    try:
        return _verify(token, config).sub, None
    except InvalidToken as error:
        return None, str(error)


#: A fixed instant for the boundary cases: the token's times and the verifier's ``now`` read one clock, unmoving.
BOUNDARY_NOW = 1_900_000_000


@pytest.mark.parametrize(('overrides', 'refused'), [
    ({'exp': lambda now: now}, True),
    ({'exp': lambda now: now + 1}, False),
], ids=['exp-now', 'exp-a-second-on'])
def test_a_token_is_expired_from_its_exp_second(config, overrides, refused):
    """(7.613.00, the flaky-test item; after 00f44d936) ``exp`` is the first second the token is refused
    (``exp <= now``), pinned on a clock the test holds."""
    with time_machine.travel(BOUNDARY_NOW, tick=False):
        outcome = _verified_or_refused(sign(_claims(overrides)), config)
    assert outcome == ((None, 'expired') if refused else ('sub-alice', None))


@pytest.mark.parametrize(('overrides', 'refused'), [
    ({'iat': lambda now: now + 60}, False),
    ({'iat': lambda now: now + 61}, True),
], ids=['iat-at-the-leeway', 'iat-a-second-past'])
def test_an_iat_is_accepted_up_to_the_leeway_and_refused_past_it(config, overrides, refused):
    """(7.613.00) A token issued up to 60 s ahead of the verifier's clock (``IAT_LEEWAY_SECONDS``, written out so a
    change to the leeway fails here) is clock skew, accepted; a second past it is "issued in the future"."""
    with time_machine.travel(BOUNDARY_NOW, tick=False):
        outcome = _verified_or_refused(sign(_claims(overrides)), config)
    assert outcome == ((None, 'issued in the future') if refused else ('sub-alice', None))
