"""The full SHA-256 hex digest of a text, decided once.

Used wherever the platform stores a hash instead of a value: erasure jobs (the erased value), participant rows
(``EMAIL#<hash>``, emailed tokens), briefing endpoints and MCP token secrets. ``lambda/shared`` ships in every
Python bundle, so every module can import it.
"""
from __future__ import annotations

import base64
import hashlib
import re
from typing import Final

#: What ``sha256_hex`` returns: 64 lowercase hex characters (a stored token's hash, a write's fingerprint).
SHA256_HEX_RE: Final = re.compile(r'[0-9a-f]{64}')


def sha256_hex(text: str) -> str:
    """The 64-character lowercase hex SHA-256 of ``text`` encoded as UTF-8."""
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def address_sha256(address: str) -> str:
    """An email address's digest as the platform keys it: ``sha256_hex`` of the address trimmed and lower-cased (a
    briefing endpoint's hash, an erased address's key: the same address, however it was typed, the same digest)."""
    return sha256_hex(address.strip().lower())


def checksum_header(sha256: str) -> str:
    """A SHA-256 as hex (what an upload declares) as S3 takes it in ``x-amz-checksum-sha256``: its 32 bytes, base64."""
    return base64.b64encode(bytes.fromhex(sha256)).decode('ascii')
