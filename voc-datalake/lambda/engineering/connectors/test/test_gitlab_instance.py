"""A GitLab connection's instance (8.00.00, G256, ``gitlab_instance.py``): the shapes a self-managed instance's name is
taken in, every shape refused (an IP address, a private or service domain, a userinfo, a path, another scheme or
port), the resolution's refusal of a name that answers a private, loopback or link-local address (shared/url_policy.py's
rule), and the GitLab transport's connection pinned to the vetted addresses."""
from __future__ import annotations

import ipaddress
import socket
from typing import Any

import pytest

from engineering.connectors import gitlab_instance
from engineering.connectors.gitlab_api import GITLAB_HOST, gitlab_transport, transports_by_host
from engineering.connectors.gitlab_instance import (
    DEFAULT_HOST,
    HostRefused,
    PinnedHTTPSConnection,
    is_default,
    parse_host,
    require_public,
    stored_host,
    web_url,
)
from engineering.connectors.transport import HttpsTransport
from shared import url_policy
from shared.url_policy import BlockedDestinationError, connect_to_validated_address

INSTANCE = 'gitlab.example.com'


@pytest.mark.parametrize('value', [
    INSTANCE, 'https://gitlab.example.com', 'https://gitlab.example.com/', 'HTTPS://GitLab.Example.COM',
    'gitlab.example.com:443', 'https://gitlab.example.com:443/', 'gitlab.example.com.', '  gitlab.example.com  ',
])
def test_an_instance_is_taken_by_its_name_or_its_https_address(value: str) -> None:
    assert parse_host(value) == INSTANCE


def test_an_international_name_is_taken_in_its_ascii_form() -> None:
    assert parse_host('git.xn--bcher-kva.ch') == 'git.xn--bcher-kva.ch'


@pytest.mark.parametrize(('value', 'why'), [
    # (another scheme, a userinfo, another port, a path, a query, a fragment)
    ('http://gitlab.example.com', 'https only'),
    ('ftp://gitlab.example.com', 'https only'),
    ('ssh://git@gitlab.example.com', 'https only'),
    ('https://admin@gitlab.example.com', 'user name or a password'),
    ('https://admin:secret@gitlab.example.com', 'user name or a password'),
    ('admin@gitlab.example.com', 'user name or a password'),
    ('https://gitlab.example.com:8443', 'port 443 only'),
    ('gitlab.example.com:80', 'port 443 only'),
    ('gitlab.example.com:not-a-port', 'not an address'),
    ('https://gitlab.example.com/group/project', 'has a path'),
    ('gitlab.example.com/api/v4', 'has a path'),
    ('https://gitlab.example.com/?next=x', 'query or a fragment'),
    ('https://gitlab.example.com/#top', 'query or a fragment'),
    # (an IP address, whatever its spelling: the address an instance is reached on is the name's)
    ('10.0.0.5', 'IP address'),
    ('203.0.113.7', 'IP address'),
    ('https://169.254.169.254', 'IP address'),
    ('[::1]', 'IP address'),
    ('https://[fd00::1]', 'IP address'),
    ('2130706433', 'not a DNS name'),
    ('0x7f.1', 'not a DNS name'),
    ('127.1', 'not a DNS name'),
    # (not a DNS name)
    ('gitlab', 'not a DNS name'),
    ('git_lab.example.com', 'not a DNS name'),
    ('-gitlab.example.com', 'not a DNS name'),
    ('gitlab..example.com', 'not a DNS name'),
    ('gitläb.example.com', 'not a DNS name'),
    (f'{"a" * 64}.example.com', 'not a DNS name'),
    (f'{"a." * 127}com', 'not a DNS name'),
    # (a special-use, private or service domain)
    ('localhost', 'reserved, private or service'),
    ('gitlab.localhost', 'reserved, private or service'),
    ('gitlab.local', 'reserved, private or service'),
    ('gitlab.internal', 'reserved, private or service'),
    ('gitlab.corp.internal', 'reserved, private or service'),
    ('gitlab.test', 'reserved, private or service'),
    ('gitlab.invalid', 'reserved, private or service'),
    ('1.0.0.10.in-addr.arpa', 'reserved, private or service'),
    ('gitlab.home.arpa', 'reserved, private or service'),
    ('gitlab.onion', 'reserved, private or service'),
    ('bedrock-runtime.us-east-1.amazonaws.com', 'reserved, private or service'),
    ('my-bucket.s3.us-east-1.amazonaws.com', 'reserved, private or service'),
    ('abc123.lambda-url.us-east-1.on.aws', 'reserved, private or service'),
    ('runtime.us-east-1.kiro.dev', 'reserved, private or service'),
])
def test_every_other_shape_is_refused_saying_why(value: str, why: str) -> None:
    with pytest.raises(HostRefused, match=why) as refused:
        parse_host(value)
    assert str(refused.value).startswith('gitlab_host ')


@pytest.mark.parametrize('value', [None, '', '   ', 42, ['gitlab.example.com'], {'host': INSTANCE}])
def test_an_instance_is_text(value: Any) -> None:
    with pytest.raises(HostRefused, match='is text'):
        parse_host(value)


def test_a_stored_instance_is_gitlab_com_when_none_is_named_and_held_to_the_rule_otherwise() -> None:
    assert (stored_host(None), stored_host(''), stored_host(INSTANCE)) == (DEFAULT_HOST, DEFAULT_HOST, INSTANCE)
    assert DEFAULT_HOST == GITLAB_HOST == 'gitlab.com'
    assert (is_default(DEFAULT_HOST), is_default(INSTANCE)) == (True, False)
    with pytest.raises(HostRefused):
        stored_host('10.0.0.5')
    assert web_url(INSTANCE) == 'https://gitlab.example.com/'


def _answers(*addresses: str) -> Any:
    """``socket.getaddrinfo``'s answer for ``addresses`` (each one TCP stream record)."""
    def resolve(_host: str, port: Any, *_args: Any) -> list[Any]:
        return [(socket.AF_INET6 if ':' in address else socket.AF_INET, socket.SOCK_STREAM, 6, '', (address, port))
                for address in addresses]
    return resolve


@pytest.mark.parametrize('addresses', [
    ('10.0.0.5',), ('172.16.4.4',), ('192.168.1.10',), ('127.0.0.1',), ('169.254.169.254',), ('100.64.0.1',),
    (str(ipaddress.IPv4Address(0)),), ('::1',),   # (the first: 0.0.0.0, the unspecified address)
    ('fe80::1',), ('fd12:3456::1',), ('::ffff:127.0.0.1',), ('64:ff9b::a9fe:a9fe',),
    # (one private answer among public ones refuses the name: a client may fall back to it)
    ('203.0.113.7', '10.0.0.5'),
])
def test_a_name_that_resolves_to_any_address_that_is_not_public_is_refused(
        monkeypatch: pytest.MonkeyPatch, addresses: tuple[str, ...]) -> None:
    monkeypatch.setattr(url_policy.socket, 'getaddrinfo', _answers(*addresses))
    with pytest.raises(HostRefused, match='not public'):
        require_public(INSTANCE)


def test_a_name_that_resolves_to_public_addresses_only_is_taken(monkeypatch: pytest.MonkeyPatch) -> None:
    asked: list[tuple[str, Any]] = []

    def resolve(host: str, port: Any, *args: Any) -> list[Any]:
        asked.append((host, port))
        return _answers('8.8.8.8', '2001:4860:4860::8888')(host, port, *args)

    monkeypatch.setattr(url_policy.socket, 'getaddrinfo', resolve)
    require_public(INSTANCE)
    assert asked == [(INSTANCE, 443)]


def test_a_name_that_does_not_resolve_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    def missing(*_args: Any) -> list[Any]:
        raise socket.gaierror(socket.EAI_NONAME, 'Name or service not known')

    monkeypatch.setattr(url_policy.socket, 'getaddrinfo', missing)
    with pytest.raises(HostRefused, match='could not be resolved'):
        require_public(INSTANCE)


def test_a_resolver_s_refusal_is_said_in_the_instance_s_words() -> None:
    def blocked(_host: str, _port: int | None) -> list[Any]:
        raise BlockedDestinationError

    with pytest.raises(HostRefused, match=f'gitlab_host {INSTANCE} resolves to an address that is not public'):
        require_public(INSTANCE, blocked)


def test_the_gitlab_transport_connects_only_to_the_vetted_addresses_of_its_instance() -> None:
    made = gitlab_transport(host=INSTANCE)
    assert isinstance(made, HttpsTransport)
    assert (made._host, made._connect) == (INSTANCE, PinnedHTTPSConnection)
    default = gitlab_transport()
    assert isinstance(default, HttpsTransport)
    assert default._host == GITLAB_HOST
    connection = PinnedHTTPSConnection(INSTANCE, timeout=1.0)
    assert connection._create_connection is connect_to_validated_address
    assert connection.host == INSTANCE   # (the Host header, SNI and the certificate's check stay on the name)


def test_each_instance_has_its_own_transport_made_once() -> None:
    transport_for = transports_by_host()
    first, again, other = transport_for(INSTANCE), transport_for(INSTANCE), transport_for(DEFAULT_HOST)
    assert first is again
    assert isinstance(first, HttpsTransport)
    assert isinstance(other, HttpsTransport)
    assert (first._host, other._host) == (INSTANCE, DEFAULT_HOST)


def test_the_module_reaches_nothing_but_shared_url_policy() -> None:
    # (the Agents API, the broker and the cache's image each ship lambda/shared: the rule is the scrapers' own)
    assert gitlab_instance.public_addresses is url_policy.public_addresses
    assert gitlab_instance.connect_to_validated_address is url_policy.connect_to_validated_address
