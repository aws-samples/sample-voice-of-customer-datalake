"""The deployment's digest key and the keyed digest of an address (shared/deployment_digest.py, 8.00.00, G79).

The suite's autouse fixture (lambda/conftest.py) pins the key; these tests take the real reader back and run it against
moto's SSM, as a deployed Lambda reads the parameter the ``CdnSigningKeys`` custom resource minted.
"""
from __future__ import annotations

import hashlib
import hmac

import boto3
import pytest
from moto import mock_aws

from shared import aws, deployment_digest
from shared.exceptions import ConfigurationError

NAME = '/voc/digest/key'
KEY_HEX = '0f' * 32


@pytest.fixture
def real_reader(monkeypatch):
    """The module's real reader in place of the suite's pinned key (uncached, so each test reads its own parameter),
    with a fresh SSM client made inside moto."""
    monkeypatch.setattr(deployment_digest, '_key', deployment_digest.read_key)
    monkeypatch.setattr(aws, '_ssm_client', None)


def _put(value: str) -> None:
    boto3.client('ssm', region_name='us-east-1').put_parameter(Name=NAME, Value=value, Type='SecureString')


@mock_aws
@pytest.mark.usefixtures('real_reader')
def test_the_digest_is_the_hmac_of_the_trimmed_lower_cased_address_under_the_parameters_key(monkeypatch):
    monkeypatch.setenv(deployment_digest.DIGEST_KEY_PARAMETER_ENV, NAME)
    _put(KEY_HEX)
    expected = hmac.new(bytes.fromhex(KEY_HEX), b'ann@x.example', hashlib.sha256).hexdigest()
    assert deployment_digest.address_digest('  Ann@X.example ') == expected
    assert deployment_digest.address_digest('ann@x.example', length=24) == expected[:24]
    assert expected != hashlib.sha256(b'ann@x.example').hexdigest()


@mock_aws
@pytest.mark.usefixtures('real_reader')
def test_an_unset_name_refuses(monkeypatch):
    monkeypatch.delenv(deployment_digest.DIGEST_KEY_PARAMETER_ENV, raising=False)
    with pytest.raises(ConfigurationError):
        deployment_digest.address_digest('ann@x.example')


@pytest.mark.parametrize('value', ['not hex', 'ab' * 16])
@mock_aws
@pytest.mark.usefixtures('real_reader')
def test_a_key_that_is_not_32_hex_bytes_refuses(monkeypatch, value):
    monkeypatch.setenv(deployment_digest.DIGEST_KEY_PARAMETER_ENV, NAME)
    _put(value)
    with pytest.raises(ConfigurationError):
        deployment_digest.address_digest('ann@x.example')


def test_the_suites_pinned_key_keys_every_digest_alike():
    """The autouse fixture's key: a digest is stable within a run, and differs from the bare sha256."""
    assert deployment_digest.address_digest('a@x.example') == deployment_digest.address_digest('A@X.example')
    assert deployment_digest.address_digest('a@x.example') != hashlib.sha256(b'a@x.example').hexdigest()
