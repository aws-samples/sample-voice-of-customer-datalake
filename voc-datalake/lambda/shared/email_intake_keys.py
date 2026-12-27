"""The email inbox's per-sender counter row, one source for its key: the intake worker writes it
(email_intake/state.py ``admit_sender``) and voc-retention's erasure by email deletes it
(jobs/retention/email_senders.py), so the two can never hash an address differently (TENETS.md D5).

The row (voc-watermarks, keyed on ``source`` alone): ``email_intake#sender#<hash>#<day>``, a workspace's
``WS#{ws}#email_intake#sender#<hash>#<day>`` (shared/ws_repo.py ``watermark_key``), listed in voc-aggregates'
``WS#{ws}#EMAIL_SENDER_KEYS`` / ``email_intake#sender#<hash>#<day>`` (``sender_directory_key``; since 8.00.00, G164: in
``WS#{ws}#WATERMARK_KEYS`` before, ``legacy_sender_directory_key``). ``<hash>`` is
``key_hash`` of the sender's bucket (the first 32 hex characters of its unsalted SHA-256), ``<day>`` the UTC day
(``YYYY-MM-DD``) the email was counted on. The bucket is the sender's address, lower-cased and trimmed
(email_intake/guards.py ``sender_address``), when SPF or DKIM passed, else ``domain:<sender domain>``
(email_intake/intake.py ``_sender_bucket``), which everyone at that domain shares.

Imports nothing that needs AWS: plain keys, as the intake and the retention bundle (which carries ``shared/``, not
``email_intake/``) both read them.
"""
from __future__ import annotations

import hashlib
from datetime import date, timedelta
from email.utils import parseaddr
from typing import Final

from shared.email_intake_settings import EMAIL_INTAKE_SOURCE
from shared.ws_repo import WorkspaceScope, sender_directory_row_key, watermark_directory_key, watermark_key

#: The shared bucket of an unauthenticated sender's domain (email_intake/intake.py ``_sender_bucket``): never one
#: person's, so an erasure by email never names it.
DOMAIN_BUCKET_PREFIX: Final = 'domain:'

__all__ = [
    'DIRECTORY_ERASURE_DAYS',
    'DIRECTORY_MARGIN',
    'DOMAIN_BUCKET_PREFIX',
    'SENDER_TTL',
    'directory_key',
    'erasure_days',
    'key_hash',
    'legacy_sender_directory_key',
    'sender_address_of',
    'sender_directory_key',
    'sender_row_key',
    'sender_tail',
]

#: A sender row's ``ttl``: this long after the day's first count (set once a day, ``if_not_exists``).
SENDER_TTL: Final = timedelta(days=2)
#: How long a workspace's directory row's ``ttl`` outlives its dedupe row's (DynamoDB's TTL deletes within about two
#: days).
DIRECTORY_MARGIN: Final = timedelta(days=3)
#: How long after its ``ttl`` an expired row is allowed to still be there: DynamoDB's TTL sweep deletes an expired item
#: only later ("typically within a few days", about two in practice), and until then the item is there and readable.
#: Three days, the margin the directory rows are kept for (``DIRECTORY_MARGIN``). DynamoDB documents no bound on the
#: sweep: a row it has not removed past a window below is left, and stays until the sweep removes it.
TTL_SWEEP_ALLOWANCE: Final = timedelta(days=3)
#: The UTC days whose counter rows an erasure by email deletes: today and the 5 days before. A counter row of day D
#: gets its ``ttl`` once, at the day's first count (``if_not_exists``), so before the end of D (the start of D + 1 day)
#: plus ``SENDER_TTL``; it can still be there up to ``TTL_SWEEP_ALLOWANCE`` past that. On day T a row of day D can
#: exist only while T is before that bound, so the window holds ``1 day + SENDER_TTL + TTL_SWEEP_ALLOWANCE`` days.
SENDER_ERASURE_DAYS: Final = (timedelta(days=1) + SENDER_TTL + TTL_SWEEP_ALLOWANCE).days
#: The UTC days whose directory rows (a workspace's ``WS#{ws}#WATERMARK_KEYS`` / ``email_intake#sender#…``) an
#: erasure by email deletes: today and the 8 days before. A directory row is put again at every count of the day, its
#: ``ttl`` that count's ``SENDER_TTL`` plus ``DIRECTORY_MARGIN`` (email_intake/state.py ``_listed``), so the last count
#: of day D sets it before the end of D plus ``SENDER_TTL + DIRECTORY_MARGIN``; then the same ``TTL_SWEEP_ALLOWANCE``,
#: so the window holds ``1 day + SENDER_TTL + DIRECTORY_MARGIN + TTL_SWEEP_ALLOWANCE`` days. So a directory row of a day older than the counter window can still exist after its counter
#: row is gone.
DIRECTORY_ERASURE_DAYS: Final = (timedelta(days=1) + SENDER_TTL + DIRECTORY_MARGIN + TTL_SWEEP_ALLOWANCE).days
_SENDER_KIND: Final = 'sender'


def key_hash(value: str) -> str:
    """The inbox rows' hash of a value: the first 32 hex characters of its SHA-256 (UTF-8, unsalted)."""
    return hashlib.sha256(value.encode('utf-8')).hexdigest()[:32]


def sender_tail(bucket: str, day: str) -> str:
    """A sender row's name after ``email_intake#``: ``sender#<key_hash(bucket)>#<day>``."""
    return f'{_SENDER_KIND}#{key_hash(bucket)}#{day}'


def sender_row_key(bucket: str, day: str, scope: WorkspaceScope | None = None) -> dict[str, str]:
    """The voc-watermarks key of ``bucket``'s row of ``day``: the deployment's ``email_intake#sender#…``, or
    ``scope``'s ``WS#{ws}#email_intake#sender#…``."""
    tail = sender_tail(bucket, day)
    source = f'{EMAIL_INTAKE_SOURCE}#{tail}' if scope is None else watermark_key(scope, EMAIL_INTAKE_SOURCE, tail)
    return {'source': source}


def sender_directory_key(bucket: str, day: str, scope: WorkspaceScope) -> dict[str, str]:
    """The voc-aggregates directory row of ``scope``'s sender row of ``bucket`` and ``day`` (8.00.00, G164):
    ``WS#{ws}#EMAIL_SENDER_KEYS`` / ``email_intake#sender#…``, a partition of its own, so an erasure's delete there
    reaches no other plugin's watermark listing."""
    return sender_directory_row_key(scope, EMAIL_INTAKE_SOURCE, sender_tail(bucket, day))


def legacy_sender_directory_key(bucket: str, day: str, scope: WorkspaceScope) -> dict[str, str]:
    """Where a sender row of ``bucket`` and ``day`` was listed before 8.00.00: ``WS#{ws}#WATERMARK_KEYS`` /
    ``email_intake#sender#…``. Nothing writes one any more; one written before the upgrade expires by its ``ttl``
    within ``DIRECTORY_ERASURE_DAYS`` (plus the TTL sweep), and until then an erasure deletes it too."""
    return watermark_directory_key(scope, EMAIL_INTAKE_SOURCE, sender_tail(bucket, day))


def directory_key(scope: WorkspaceScope, tail: str) -> dict[str, str]:
    """The directory row of one inbox row of ``scope`` named ``email_intake#<tail>``: a sender row's in the senders'
    own listing (``sender_directory_key``), every other row's (threads, messages, subjects, contents, forwards) in the
    workspace's watermark listing, as before (``watermark_directory_key``)."""
    if tail.startswith(f'{_SENDER_KIND}#'):
        return sender_directory_row_key(scope, EMAIL_INTAKE_SOURCE, tail)
    return watermark_directory_key(scope, EMAIL_INTAKE_SOURCE, tail)


def sender_address_of(value: str) -> str | None:
    """An erased address as the intake counts it (email_intake/guards.py ``sender_address``: the address
    ``parseaddr`` reads, as from a ``From`` header, trimmed, lower-cased: ``Name <A@Example.com>`` is
    ``a@example.com``), or None when it cannot be one person's bucket: nothing left, or no ``@``. The intake's shared
    ``domain:<domain>`` bucket (everyone at a domain whose mail failed SPF and DKIM) has no ``@``, so it never names a
    sender here (``parseaddr`` reads ``domain:a@x`` as ``a@x``, the address the intake would count)."""
    address = parseaddr(value)[1].strip().lower()
    if '@' not in address:
        return None
    return address


def erasure_days(today: date, days: int = SENDER_ERASURE_DAYS) -> list[str]:
    """The ``days`` UTC days ending ``today`` (the counter rows' window by default), newest first, as the rows name
    them."""
    return [(today - timedelta(days=back)).isoformat() for back in range(days)]
