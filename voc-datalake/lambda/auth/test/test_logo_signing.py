"""The invitation's logo link (auth/logo_signing.py): CloudFront-signed for as long as the invitation, or nothing."""
from __future__ import annotations

import base64
import json
from collections.abc import Generator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qs, urlsplit

import boto3
import pytest
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, padding, rsa
from moto import mock_aws

from auth import logo_signing

SITE = 'https://d111.cloudfront.net'
KEY = 'company-context/design/logo_0123456789ab.png'
WS = 'ws_01HZY3K8QW2V7T9N4B6M5C1D0E'
OTHER_WS = 'ws_01HZY3K8QW2V7T9N4B6M5C1D0F'
WS_KEY = f'ws/{WS}/{KEY}'
PARAMETER = '/voc/cdn/signing-key'
NOW = datetime(2026, 11, 14, 12, 0, tzinfo=UTC)


def _pem(private_key) -> str:
    return private_key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                     serialization.NoEncryption()).decode()


@pytest.fixture
def rsa_key():
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


@contextmanager
def _signing_parameter(monkeypatch, private_key) -> Generator[None]:
    """``private_key`` as the signing key pair's SecureString in (moto) SSM (8.00.00: core-cdn-signing.ts), the two
    env vars the trigger gets set, and the module's caches empty."""
    monkeypatch.setattr(logo_signing, '_signer_cache', [])
    monkeypatch.setattr(logo_signing, '_ssm', None)
    with mock_aws():
        boto3.client('ssm', region_name='us-east-1').put_parameter(
            Name=PARAMETER, Type='SecureString', Value=json.dumps({'privateKeyPem': _pem(private_key)}))
        monkeypatch.setenv('CDN_SIGNING_PARAMETER', PARAMETER)
        monkeypatch.setenv('CDN_SIGNING_KEY_PAIR_ID', 'K2EXAMPLE')
        yield


@pytest.fixture
def signing(monkeypatch, rsa_key):
    """A signing key pair in (moto) SSM and the two env vars the trigger gets."""
    with _signing_parameter(monkeypatch, rsa_key):
        yield rsa_key
    monkeypatch.setattr(logo_signing, '_signer_cache', [])
    monkeypatch.setattr(logo_signing, '_ssm', None)


def _cloudfront_b64decode(value: str) -> bytes:
    return base64.b64decode(value.replace('-', '+').replace('_', '=').replace('~', '/'))


def _signed(key=KEY, site=SITE) -> tuple[str, dict[str, str]]:
    """A signed logo URL (required to exist) and its single-valued query parameters."""
    url = logo_signing.signed_logo_url(key, site, 7, now=NOW)
    assert url is not None
    return url, {name: values[0] for name, values in parse_qs(urlsplit(url).query).items()}


def _canned_policy(resource: str, expires: int | str) -> bytes:
    """CloudFront's canned policy, exactly as botocore's CloudFrontSigner serialises it."""
    condition = '{"DateLessThan":{"AWS:EpochTime":' + str(expires) + '}}'
    return ('{"Statement":[{"Resource":"' + resource + '","Condition":' + condition + '}]}').encode()


@pytest.mark.usefixtures('signing')
def test_signs_the_logo_url_for_as_long_as_the_invitation():
    url, query = _signed(site=SITE + '/')
    parts = urlsplit(url)
    assert f'{parts.scheme}://{parts.netloc}{parts.path}' == f'{SITE}/{KEY}'
    assert query['Key-Pair-Id'] == 'K2EXAMPLE'
    assert int(query['Expires']) == int((NOW + timedelta(days=7)).timestamp())


def test_the_signature_verifies_with_the_distribution_public_key(signing):
    _, query = _signed()
    policy = _canned_policy(f'{SITE}/{KEY}', query['Expires'])
    signing.public_key().verify(_cloudfront_b64decode(query['Signature']), policy, padding.PKCS1v15(),
                                hashes.SHA1())  # noqa: S303 - CloudFront's format


def test_a_signature_for_another_object_does_not_verify(signing):
    _, query = _signed()
    other = _canned_policy(f'{SITE}/avatars/x.png', query['Expires'])
    with pytest.raises(InvalidSignature):
        signing.public_key().verify(_cloudfront_b64decode(query['Signature']), other, padding.PKCS1v15(),
                                    hashes.SHA1())  # noqa: S303


@pytest.mark.usefixtures('signing')
@pytest.mark.parametrize('key', [
    None, '', 'company-context/design/logo_preview_0123456789ab.png', 'company-context/design/logo_0123.png',
    'avatars/p/x.png', 'company-context/design/logo_0123456789ab.svg',
    '../company-context/design/logo_0123456789ab.png',
])
def test_signs_nothing_but_an_uploaded_logo_key(key):
    assert logo_signing.signed_logo_url(key, SITE, 7, now=NOW) is None


@pytest.mark.usefixtures('signing')
@pytest.mark.parametrize(('site', 'days'), [('http://d111.cloudfront.net', 7), ('', 7), (SITE, 0), (SITE, -1)])
def test_signs_only_https_and_a_positive_lifetime(site, days):
    assert logo_signing.signed_logo_url(KEY, site, days, now=NOW) is None


def test_fails_closed_without_signing_configuration(monkeypatch):
    monkeypatch.setattr(logo_signing, '_signer_cache', [])
    monkeypatch.setattr(logo_signing, '_ssm', None)
    monkeypatch.delenv('CDN_SIGNING_PARAMETER', raising=False)
    monkeypatch.delenv('CDN_SIGNING_KEY_PAIR_ID', raising=False)
    assert logo_signing.signed_logo_url(KEY, SITE, 7, now=NOW) is None


def test_fails_closed_when_the_parameter_cannot_be_read(monkeypatch):
    monkeypatch.setattr(logo_signing, '_signer_cache', [])
    monkeypatch.setattr(logo_signing, '_ssm', None)
    with mock_aws():
        monkeypatch.setenv('CDN_SIGNING_PARAMETER', '/voc/cdn/missing')
        monkeypatch.setenv('CDN_SIGNING_KEY_PAIR_ID', 'K2EXAMPLE')
        assert logo_signing.signed_logo_url(KEY, SITE, 7, now=NOW) is None
        assert logo_signing._signer_cache == []  # not cached: the next invitation tries again


def test_fails_closed_for_a_key_that_is_not_rsa(monkeypatch):
    with _signing_parameter(monkeypatch, ec.generate_private_key(ec.SECP256R1())):
        assert logo_signing.signed_logo_url(KEY, SITE, 7, now=NOW) is None


@pytest.mark.usefixtures('signing')
def test_reads_the_parameter_once_per_container(monkeypatch):
    logo_signing.signed_logo_url(KEY, SITE, 7, now=NOW)
    monkeypatch.setenv('CDN_SIGNING_PARAMETER', '/voc/cdn/gone')
    assert logo_signing.signed_logo_url(KEY, SITE, 7, now=NOW) is not None


def test_the_trigger_calls_aws_with_timeouts_inside_cognitos_5_s_budget():
    # Worst case of one call: (retries + 1) attempts x (connect + read) timeout, at most 3 s of the 5 s budget.
    per_attempt = logo_signing.AWS_CONNECT_TIMEOUT_SECONDS + logo_signing.AWS_READ_TIMEOUT_SECONDS
    assert (logo_signing.AWS_MAX_RETRIES + 1) * per_attempt <= 3


@pytest.mark.usefixtures('signing')
def test_a_signing_error_costs_the_logo_not_the_invitation(monkeypatch):
    def broken(*_args, **_kwargs):
        raise ValueError('bad key')
    monkeypatch.setattr(logo_signing.CloudFrontSigner, 'generate_presigned_url', broken)
    assert logo_signing.signed_logo_url(KEY, SITE, 7, now=NOW) is None


@pytest.mark.usefixtures('signing')
def test_signs_on_the_site_origin_only_whatever_the_setting_carries():
    url, _ = _signed(site=SITE + '/login?next=/x#frag')
    assert url.startswith(f'{SITE}/{KEY}?')


def test_the_ssm_client_is_built_with_the_short_timeouts(monkeypatch):
    built = []
    monkeypatch.setattr(logo_signing, '_ssm', None)
    monkeypatch.setattr(logo_signing.boto3, 'client', lambda service, **kwargs: built.append((service, kwargs)))
    logo_signing._ssm_client()
    assert built == [('ssm', {'config': logo_signing.AWS_CALL_CONFIG})]


@pytest.mark.usefixtures('signing')
def test_signs_the_invited_workspaces_own_logo():
    url = logo_signing.signed_logo_url(WS_KEY, SITE, 7, workspace_id=WS, now=NOW)
    assert url is not None
    assert url.startswith(f'{SITE}/{WS_KEY}?')


@pytest.mark.usefixtures('signing')
@pytest.mark.parametrize(('key', 'workspace_id'), [
    (KEY, WS),  # the deployment's logo is never a workspace's invitation's (TENETS.md D8)
    (WS_KEY, None),  # a workspace's logo is never the deployment's invitation's
    (WS_KEY, OTHER_WS),  # nor another workspace's
    (f'ws/{WS}/company-context/design/logo_preview_0123456789ab.png', WS),
    (WS_KEY, 'ws_*'),
])
def test_signs_only_a_logo_of_the_invitations_own_scope(key, workspace_id):
    assert logo_signing.signed_logo_url(key, SITE, 7, workspace_id=workspace_id, now=NOW) is None


@pytest.mark.usefixtures('signing')
@pytest.mark.parametrize('site', [
    'https:///x', 'https://user:pw@d111.cloudfront.net', 'https://d111.cloudfront.net:8443',
    # Ports urlsplit cannot parse: `.port` raises ValueError, which must cost only the logo.
    'https://d111.cloudfront.net:99999', 'https://d111.cloudfront.net:abc', 'https://[::1',
])
def test_refuses_a_site_setting_that_is_not_a_plain_origin(site):
    assert logo_signing.signed_logo_url(KEY, site, 7, now=NOW) is None
