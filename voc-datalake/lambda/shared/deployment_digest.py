"""A keyed digest of a person's address, decided once (8.00.00, G79; TENETS.md D5; docs/deployment.md "The digest key").

Where the platform keys a short-lived row by a person's address without storing it (a review link's daily write
counters, ``DCRATE#{share}#{digest}``; a public board's daily counters, ``RATE#{board}#{digest}#{day}``), a bare SHA-256
of the address lets anyone who reads the table and knows an address tell whether that person reviewed or posted. Since
8.00.00 those keys hold an HMAC-SHA256 of the address under the deployment's own digest key instead: 32 random bytes,
hex, in the SSM SecureString ``/[<prefix>-]voc/digest/key`` (standard tier, no monthly fee, the deployment's
customer-managed key), minted once at deploy by the ``CdnSigningKeys`` custom resource (lib/stacks/core-cdn-signing.ts)
and never rotated by the platform (a new key starts every counter again, which is harmless). Its readers name it in
``DIGEST_KEY_PARAMETER`` and read it with ``ssm:GetParameter`` on that one name (lib/utils/deployment-parameters.ts).

Read once a warm container (``_key``: a failure raises, and is not cached); the address is trimmed and lower-cased
first, so every spelling of one address keys alike.
"""
from __future__ import annotations

import hashlib
import hmac
import os
from functools import lru_cache
from typing import Final

from shared.aws import get_ssm_client
from shared.exceptions import ConfigurationError

__all__ = ['DIGEST_KEY_PARAMETER_ENV', 'KEY_BYTES', 'address_digest', 'keyed_digest', 'read_key']

DIGEST_KEY_PARAMETER_ENV: Final = 'DIGEST_KEY_PARAMETER'
#: The key's length, in bytes (``crypto.randomBytes(32)`` in the custom resource).
KEY_BYTES: Final = 32


def read_key() -> bytes:
    """The digest key, read from its parameter now (``_key`` keeps it for the warm container)."""
    name = os.environ.get(DIGEST_KEY_PARAMETER_ENV, '')
    if not name:
        raise ConfigurationError('The deployment digest key is not configured')
    raw = get_ssm_client().get_parameter(Name=name, WithDecryption=True)['Parameter']['Value']
    try:
        key = bytes.fromhex(raw.strip())
    except ValueError as exc:
        raise ConfigurationError('The deployment digest key is not hex') from exc
    if len(key) != KEY_BYTES:
        raise ConfigurationError('The deployment digest key is not 32 bytes')
    return key


#: The key, read once a warm container (a failure raises and is not cached; the test suite pins it, lambda/conftest.py).
_key = lru_cache(maxsize=1)(read_key)


def keyed_digest(text: str, *, length: int = 64) -> str:
    """The first ``length`` hex characters of HMAC-SHA256(the digest key, ``text`` as given): an id that derives from an
    address (a +1's ``support_id_for``) kept in a record without letting a reader recompute it."""
    return hmac.new(_key(), text.encode('utf-8'), hashlib.sha256).hexdigest()[:length]


def address_digest(address: str, *, length: int = 64) -> str:
    """The first ``length`` hex characters of HMAC-SHA256(the digest key, the address trimmed and lower-cased)."""
    return keyed_digest(address.strip().lower(), length=length)
