"""A GitLab connection's instance (8.00.00, G256; docs/autonomous-engineering.md, "Repository connectors": GitLab).

``gitlab.com`` (``DEFAULT_HOST``), or a self-managed GitLab's own public DNS name, which an administrator names once,
when they create the connection (``gitlab_host``). It is stored on the connection's row and in its credential, and
every GitLab call of that connection reaches it: the Agents API's check of the token, the broker's GitLab client, the
checkout cache's git fetch, the run's issue and merge request links, and the dependency step of the connection's run
(runtime/egress.py, for that run only). Nothing an agent or a later request says changes it: a save that names another
instance for a stored connection is refused (connections.py).

The rule (``parse_host``), the outbound URL policy's (shared/url_policy.py) for this one kind of address:

* https only, on port 443, a name and nothing else: no userinfo (``user@``), no path, query or fragment;
* a DNS name of letters, digits and ``-`` (an international name in its ``xn--`` form), at least two labels, the last
  starting with a letter, at most ``MAX_HOST`` characters: never an IP address (``10.0.0.1``, ``[::1]``,
  ``2130706433``), nor a name under a special-use or private top-level domain (``localhost``, ``local``, ``internal``,
  ``test``…) or an AWS or Kiro service domain (``RESERVED_SUFFIXES``: a session's own endpoints are never a GitLab);
* resolved (``require_public``): every address the name answers is public unicast (url_policy's ``is_blocked_ip``:
  private, loopback, link-local, shared, reserved and multicast refused, IPv6 spellings of IPv4 judged by what they
  reach). A save is refused (400) when one answer is not.

At call time the GitLab client connects only through ``PinnedHTTPSConnection``: the name resolved once per request,
every answer judged again and the socket's peer checked (url_policy's ``connect_to_validated_address``), TLS verified
against the name, so a name moved to a private address after the save is never reached. Standard library and
shared/url_policy.py only: the Agents API, the broker and the cache image all ship it.
"""
from __future__ import annotations

import http.client
import ipaddress
import re
from collections.abc import Callable
from typing import Any, Final
from urllib.parse import urlsplit

from shared.url_policy import BlockedDestinationError, connect_to_validated_address, public_addresses

#: The instance a connection that names none reaches (every connection saved before 8.00.00).
DEFAULT_HOST: Final = 'gitlab.com'
#: The only port an instance is reached on.
HTTPS_PORT: Final = 443
#: A DNS name's longest (RFC 1035).
MAX_HOST: Final = 253
_LABEL: Final = re.compile(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?')
#: The last label starts with a letter: so no all-digit name (an IPv4 address spelled as a number) is ever a host.
_TOP_LABEL: Final = re.compile(r'[a-z](?:[a-z0-9-]{0,61}[a-z0-9])?')
#: Names refused with everything under them: special-use and private-use top-level domains (RFC 6761, 6762, 7686,
#: 8375, ICANN's ``internal``), and the AWS and Kiro service domains a session reaches on its own (runtime/egress.py:
#: an instance shaped like one of them would land on the agent's own proxy).
RESERVED_SUFFIXES: Final = ('localhost', 'localdomain', 'local', 'internal', 'test', 'invalid', 'example', 'arpa',
                            'onion', 'amazonaws.com', 'on.aws', 'api.aws', 'kiro.dev')
_FIELD: Final = 'gitlab_host'


class HostRefused(ValueError):
    """A GitLab instance the connections never reach: its message names what is wrong (the API's 400)."""


def _refused(why: str) -> HostRefused:
    return HostRefused(f'{_FIELD} {why}: name the GitLab instance by its public DNS name, as in '
                       'https://gitlab.example.com (https on port 443, no path), or leave it out for gitlab.com')


def _address_of(text: str) -> str:
    """The name ``text`` gives (a bare name, ``name:443``, or ``https://name[:443][/]``), lower case, its one trailing
    dot dropped; ``HostRefused`` for any other scheme, a userinfo, another port, a path, a query or a fragment."""
    if '?' in text or '#' in text:
        raise _refused('has a query or a fragment')
    url = text if '://' in text else f'https://{text}'
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        raise _refused('is not an address') from None
    if parts.scheme != 'https':
        raise _refused('is reached over https only')
    if '@' in parts.netloc:
        raise _refused('holds a user name or a password')
    if port not in (None, HTTPS_PORT):
        raise _refused(f'is reached on port {HTTPS_PORT} only')
    if parts.path not in ('', '/'):
        raise _refused('has a path')
    name = (parts.hostname or '').removesuffix('.')
    if not name:
        raise _refused('names no host')
    return name


def _is_ip_address(name: str) -> bool:
    try:
        ipaddress.ip_address(name)
    except ValueError:
        return False
    return True


def parse_host(value: object) -> str:
    """The instance ``value`` names, as stored (a lower-case DNS name), or ``HostRefused`` saying why it is not one
    (the module's rule, without the resolution: ``require_public``)."""
    if not isinstance(value, str) or not value.strip():
        raise _refused('is text')
    name = _address_of(value.strip().lower())
    if _is_ip_address(name):
        raise _refused('is an IP address')
    # (a special-use name is named so even with one label: ``localhost``)
    if any(name == suffix or name.endswith(f'.{suffix}') for suffix in RESERVED_SUFFIXES):
        raise _refused('is under a reserved, private or service domain')
    labels = name.split('.')
    if not name.isascii() or len(name) > MAX_HOST or len(labels) < 2 \
            or not all(_LABEL.fullmatch(label) for label in labels) or not _TOP_LABEL.fullmatch(labels[-1]):
        raise _refused('is not a DNS name')
    return name


def stored_host(value: object) -> str:
    """The instance a stored row or credential names: ``DEFAULT_HOST`` for none ('' or absent), else the value held to
    ``parse_host``'s rule (``HostRefused`` for one off it: a reader fails closed)."""
    if value is None or value == '':
        return DEFAULT_HOST
    return parse_host(value)


def is_default(host: str) -> bool:
    return host == DEFAULT_HOST


def web_url(host: str = DEFAULT_HOST) -> str:
    """The instance's web address, where its projects are (``https://<host>/``): a fetch's remote, a link's start."""
    return f'https://{host}/'


def require_public(host: str,
                   addresses: Callable[[str, int | None], list[Any]] = public_addresses) -> None:
    """``host`` resolves, and every address it answers is public unicast (url_policy's rule); ``HostRefused``
    otherwise (a name that does not resolve too: no connection is stored against it)."""
    try:
        addresses(host, HTTPS_PORT)
    except BlockedDestinationError:
        raise HostRefused(f'{_FIELD} {host} resolves to an address that is not public (private, loopback, link-local '
                          'or reserved): the GitLab instance must be reachable on the internet') from None
    except (OSError, ValueError):
        raise HostRefused(f'{_FIELD} {host} could not be resolved: check its name') from None


class PinnedHTTPSConnection(http.client.HTTPSConnection):
    """``http.client``'s HTTPS connection whose socket goes through url_policy's ``connect_to_validated_address``: one
    lookup, every answer public, the peer checked. ``self.host`` stays the name, so the ``Host`` header, SNI and the
    certificate's check use it (api/scrapers_handler.py's pin, for one host)."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._create_connection = connect_to_validated_address
