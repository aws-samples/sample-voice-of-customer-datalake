"""Who a document review link admits (docs/document-review.md -> Share for review).

A review link is ONE row in the projects table, ``DOCSHARE#{share_id}`` / ``META``, written by the
projects API (``shared.document_share``). Two readers apply the same rule from here:

- the board pool's PreSignUp trigger (``auth/board_triggers.py``): a new board account may be
  created for an email that an ACTIVE link (named by the sign-up's ``ClientMetadata.share_id``)
  admits;
- the review routes (``shared.document_review_routes``): every read and comment re-checks the
  link and the verified email of the caller.

A link is active while it is not revoked and ``expires_at_epoch`` lies in the future. Its
``audience`` is ``{mode, domains, emails}``: ``anyone`` (any email that proves its inbox with the
emailed code) or ``list`` (an allowed domain OR an exact address).

A link made in a workspace (docs/multi-workspace.md, the project plan, 3e; made by the link routes since 3h-S5) is that
workspace's own row, ``WS#{ws}#DOCSHARE#{share_id}`` / ``META`` (shared/project_keys.py
``review_link_key``), and its ``DOCSHARE#{share_id}`` row is only a routing row naming the workspace
(``workspace_id``, written by shared/ws_repo.py ``route_share_id``). Both readers resolve an id the same
way: ``routing_of`` the ``DOCSHARE#`` row (a row naming no workspace is the deployment's link, as before;
a routing row names its workspace; a row naming anything but a workspace id is nothing). For a routing
row both read the workspace's status first (``workspace_meta_key``): only while it is ``active`` is the
link read, from that workspace and nothing else (``workspace_link_key``), and kept only when it is the
link of that id (``routed_share``); a workspace being deleted, or gone, admits nobody (3h-S5). A row that
names a workspace is never itself admitted as a link.

A link's id is the secret its URL carries, so since 8.00.00 (G78) it is stored only as a hash: every row of a link
made from then on is keyed by its STORED id, ``shk_`` + the SHA-256 of the id (``share_key_id``): its
``DOCSHARE#{stored}`` row (the link or its routing row), a workspace's ``WS#{ws}#DOCSHARE#{stored}``, the registries'
rows, the reviewers' daily counters and a reviewer's threads; each row's own ``share_id`` field holds that stored id
too. SHA-256, as the platform's other random bearer secrets are kept (a global MCP token's ``secret_hash``, a
participant's ``TOKEN#{sha}``), not the deployment's keyed digest (shared/deployment_digest.py, for addresses, which a
reader could guess): the id is 128 random bits, so no reader of the table can find it from its hash, the board pool's
PreSignUp trigger (this stdlib bundle) computes it with no key to read, and no key's loss could orphan a live link. Only
the series' ``SHARE`` pointer keeps the id itself (``RAW_SHARE_ID_FIELD``), and only while the link is
active (shared/document_share.py). A link made before 8.00.00 keeps its raw id as its stored id, and works until it
expires: a presented id is looked up by its hash first, then as itself (``first_stored``). Its longest expiry is
``LEGACY_WINDOW_DAYS`` (90, the longest a link can be made for), so 90 days after 8.00.00 is deployed no raw-keyed link
admits anyone; its rows go with their ``ttl`` (30 days past expiry, with ``-c enableProjectsTtl=true``), the project's
delete, the workspace's delete or an erasure, which all read both shapes (``is_stored_share_id``). A presented id is
never a stored one: only an ``shr_`` id (``is_share_id``) is ever looked up, so a hash read from the table opens
nothing.

Stdlib only: the trigger bundle ships this file beside ``shared/participants_settings.py``
(core-board-auth.ts ``BOARD_TRIGGER_FILES``). Never logs an address.
"""
from __future__ import annotations

import hashlib
import hmac
import re
from collections.abc import Callable, Mapping
from decimal import Decimal
from typing import Any, Final, TypeGuard

SHARE_PK_PREFIX: Final = 'DOCSHARE#'
SHARE_SK: Final = 'META'
SHARE_ID_RE: Final = re.compile(r'^shr_[0-9a-f]{32}\Z')
#: (8.00.00, G78) A link's stored id: ``shk_`` + the 64 hex characters of the SHA-256 of its id (``share_key_id``).
SHARE_KEY_ID_PREFIX: Final = 'shk_'
SHARE_KEY_ID_RE: Final = re.compile(r'^shk_[0-9a-f]{64}\Z')
#: The series' ``SHARE`` pointer's field holding the link's id itself, while the link is active (since 8.00.00); the
#: pointer's ``share_id`` is the stored id, as every other row's.
RAW_SHARE_ID_FIELD: Final = 'raw_share_id'
#: How many hex characters of the id's SHA-256 name a link in an audit or erasure record (``link_digest``).
LINK_DIGEST_CHARS: Final = 24
#: The legacy window (8.00.00): a link made before 8.00.00 keeps its raw id in its keys, and is found by it
#: (``first_stored``) until it expires, at most this many days after it was made: shared/document_share.py
#: ``MAX_EXPIRY_DAYS``, the longest expiry (a test holds the two equal). 90 days after 8.00.00 is deployed no raw-keyed
#: link admits anyone, and a later release can drop the raw lookup.
LEGACY_WINDOW_DAYS: Final = 90
MODE_ANYONE: Final = 'anyone'
MODE_LIST: Final = 'list'
MODES: Final = (MODE_ANYONE, MODE_LIST)
#: The field a routing row names its workspace in (shared/ws_repo.py ``WORKSPACE_FIELD``).
ROUTE_WORKSPACE_FIELD: Final = 'workspace_id'
#: ``ws_`` + a ULID: shared/workspace_ids.py's rule, spelled here for the stdlib-only bundle (a test pins the two).
WORKSPACE_ID_RE: Final = re.compile(r'ws_[0-7][0-9A-HJKMNP-TV-Z]{25}')
#: A workspace's ``META`` in voc-workspaces, and the status it holds while the workspace may be read and written:
#: shared/ws_repo.py ``control_partition`` / ``LOOKUP_SORT_KEY`` and shared/workspace_ids.py ``ACTIVE``, spelled here
#: for the stdlib-only bundle (a test pins them equal).
WORKSPACE_META_SK: Final = 'META'
WORKSPACE_ACTIVE: Final = 'active'
#: What the status read projects (shared/ws_repo.py ``STATUS_READ_ATTRIBUTES``, the trigger role's grant).
WORKSPACE_STATUS_ATTRIBUTES: Final = ('pk', 'sk', 'status')


def workspace_meta_key(workspace_id: str) -> dict[str, str]:
    """``WS#{ws}`` / ``META``: the row whose ``status`` says whether the workspace is ``active``."""
    return {'pk': f'WS#{workspace_id}', 'sk': WORKSPACE_META_SK}


def workspace_link_key(share_id: str, workspace_id: str) -> dict[str, str]:
    """``WS#{ws}#DOCSHARE#{share_id}`` / ``META``: a link kept in a workspace (shared/project_keys.py
    ``review_link_key`` with that workspace, which a test holds equal)."""
    return {'pk': f'WS#{workspace_id}#{SHARE_PK_PREFIX}{share_id}', 'sk': SHARE_SK}


def is_share_id(value: object) -> TypeGuard[str]:
    return isinstance(value, str) and SHARE_ID_RE.match(value) is not None


def share_key_id(share_id: str) -> str:
    """The stored id of the link whose id is ``share_id`` (8.00.00): ``shk_`` + the SHA-256 of the id, hex."""
    return f'{SHARE_KEY_ID_PREFIX}{hashlib.sha256(share_id.encode("utf-8")).hexdigest()}'


def is_share_key_id(value: object) -> TypeGuard[str]:
    """A stored id of the hashed shape (``share_key_id``'s)."""
    return isinstance(value, str) and SHARE_KEY_ID_RE.match(value) is not None


def is_stored_share_id(value: object) -> TypeGuard[str]:
    """An id a link's rows are keyed by: a hash (``shk_``, every link made since 8.00.00) or, for a link made before,
    its raw id (``shr_``, the legacy window). For reading stored keys only: a presented id must be ``is_share_id``."""
    return is_share_key_id(value) or is_share_id(value)


def link_digest(stored_id: str) -> str:
    """The link as an audit or erasure record names it: the first ``LINK_DIGEST_CHARS`` hex characters of its id's
    SHA-256, the same for both shapes of one link (a hashed stored id holds that SHA-256 already)."""
    if is_share_key_id(stored_id):
        return stored_id[len(SHARE_KEY_ID_PREFIX):][:LINK_DIGEST_CHARS]
    return hashlib.sha256(stored_id.encode('utf-8')).hexdigest()[:LINK_DIGEST_CHARS]


def share_key(share_id: str) -> dict[str, str]:
    """``DOCSHARE#{id}`` / ``META``, for a STORED id (``is_stored_share_id``)."""
    return {'pk': f'{SHARE_PK_PREFIX}{share_id}', 'sk': SHARE_SK}


def first_stored(share_id: str, read: Callable[[dict[str, str]], object]) -> tuple[str, object]:
    """The ``DOCSHARE#`` row of a presented id ``share_id`` (``is_share_id``, checked by the caller) and the stored id
    it was found under: ``read`` of the hashed key first (every link since 8.00.00), then, only when there is no row,
    of the id itself (a link made before: the legacy window, ``LEGACY_WINDOW_DAYS``). ``(the hashed id, None)`` when
    neither holds a row. Both are point reads of the key, so no stored value is compared here."""
    hashed = share_key_id(share_id)
    item = read(share_key(hashed))
    if item is not None:
        return hashed, item
    legacy = read(share_key(share_id))
    return (share_id, legacy) if legacy is not None else (hashed, None)


def routing_of(item: object) -> tuple[dict[str, Any] | None, str | None]:
    """How a stored ``DOCSHARE#{id}`` row routes: ``(the row, None)`` for a row naming no workspace (the deployment's
    link); ``(None, workspace id)`` for a routing row; ``(None, None)`` for no row, or a row whose workspace field holds
    anything but a workspace id (refused, never read as the deployment's link)."""
    if not isinstance(item, dict):
        return None, None
    if ROUTE_WORKSPACE_FIELD not in item:
        return item, None
    workspace_id = item.get(ROUTE_WORKSPACE_FIELD)
    if isinstance(workspace_id, str) and WORKSPACE_ID_RE.fullmatch(workspace_id):
        return None, workspace_id
    return None, None


def routed_share(share_id: str, item: object) -> dict[str, Any] | None:
    """The row read from the routing row's workspace, only when it is the link of the stored id ``share_id`` (its
    ``share_id`` field, compared in constant time) and names no workspace itself; None otherwise (missing, another
    link's, or a routing row's shape)."""
    if not isinstance(item, dict) or ROUTE_WORKSPACE_FIELD in item:
        return None
    stored = item.get('share_id')
    if not isinstance(stored, str) or not hmac.compare_digest(stored.encode('utf-8'), share_id.encode('utf-8')):
        return None
    return item


def _epoch(value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int | Decimal):
        return 0
    return int(value)


def is_active(item: Mapping[str, Any] | None, now_epoch: int) -> bool:
    """A stored link that is neither revoked nor expired."""
    if not item or item.get('revoked') is True:
        return False
    return _epoch(item.get('expires_at_epoch')) > now_epoch


def _strings(value: object) -> frozenset[str]:
    if not isinstance(value, list | set | frozenset | tuple):
        return frozenset()
    return frozenset(entry.lower() for entry in value if isinstance(entry, str))


def audience_admits(audience: object, email_lc: str) -> bool:
    """Does ``audience`` admit the (lower-cased, verified) ``email_lc``? Unreadable = nobody."""
    if not isinstance(audience, Mapping) or email_lc.count('@') != 1:
        return False
    mode = audience.get('mode')
    if mode == MODE_ANYONE:
        return True
    if mode != MODE_LIST:
        return False
    domain = email_lc.rsplit('@', 1)[-1]
    return email_lc in _strings(audience.get('emails')) or domain in _strings(audience.get('domains'))


def share_admits(item: Mapping[str, Any] | None, email_lc: str, now_epoch: int) -> bool:
    """An active link whose audience admits ``email_lc``."""
    return is_active(item, now_epoch) and item is not None and audience_admits(item.get('audience'), email_lc)
