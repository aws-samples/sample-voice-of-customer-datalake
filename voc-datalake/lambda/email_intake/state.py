"""The inbox's own state: caps, daily counters, threads and dedupe markers.

Two tables, no new one (plan, "Dedupe and threading"):

- ``voc-watermarks`` (key ``source``), rows prefixed ``email_intake#``, each with a ``ttl``:
  - ``email_intake#thread#<thread_id>``: ``hashes`` (string set of the content hashes
    seen in the thread), ``messages`` / ``repeats`` / ``no_new_info`` counters, ``last_seen``.
  - ``email_intake#subject#<hash>``: the subject fallback (normalised subject + sender
    domain) -> ``thread_id``, honoured for ``SUBJECT_WINDOW`` only.
  - ``email_intake#content#<hash>``: sender address + content hash -> ``thread_id`` for
    ``SUBJECT_WINDOW``, so a re-sent copy under a new ``Message-ID`` joins its first thread. Since 8.00.00 (G67) an
    erasure of the item deletes it, its key rebuilt from the item's ``metadata.message_hash``.
  - ``email_intake#copies#<address hash>#<day>`` and ``email_intake#rawcopies#<address hash>#<month>`` (8.00.00,
    G66; ``record_copies``): the ``inbound-raw/`` originals (``ttl`` ``COPIES_TTL``) and the raw-lake ``.eml`` copies
    no item may name (no ``ttl``, as the copies) of the emails that named the address, its sender's or a forward's
    original author's: an erasure by email reads them to reach those copies, even for a redacted item.
  - ``email_intake#message#<item_id>``: this Message-ID was already ingested.
  - ``email_intake#forward#<content hash>``: the item made from a forwarded original,
    ``forwarded_by`` (a set of forwarder DOMAINS, never addresses) and ``forwards``.
  - ``email_intake#sender#<sender hash>#<day>``: the per-sender daily count, keyed on the
    address when SPF or DKIM passed, else on ``domain:<sender domain>`` (``intake._sender_bucket``). Its key is
    built by shared/email_intake_keys.py (``sender_tail``), the one source voc-retention's erasure by email reads
    too (jobs/retention/email_senders.py), so an erased address's rows of the last days are found by their key.
- ``voc-aggregates``: the caps row and the day's counters (``shared.email_intake_settings``).

Every counter is an atomic ``ADD``; a cap is a conditional ``ADD``, so concurrent workers
cannot overshoot it.

In a workspace (E2, docs/multi-workspace.md "Email intake per workspace") the same rows are the workspace's own:
``WS#{ws}#email_intake#…`` in voc-watermarks (``ws_repo.watermark_key``), its caps and counters in voc-aggregates
(``workspace_config_key``, ``workspace_stats_key``), every call through the layer (``ws_table``: a key outside the
workspace is refused before DynamoDB). Before each dedupe row is written its directory row is put
(``WS#{ws}#WATERMARK_KEYS`` / ``email_intake#…``; a sender's counter row in its own listing, ``WS#{ws}#EMAIL_SENDER_KEYS``,
since 8.00.00: shared/email_intake_keys.py ``directory_key``), so the workspace's hard
delete finds and deletes every one; it expires ``DIRECTORY_MARGIN`` after its row, so the directory never grows past
the rows that can still exist.
"""
from __future__ import annotations

import time
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any, Final

from botocore.exceptions import ClientError

from shared.aws import is_conditional_check_failure
from shared.email_intake_keys import (
    COPIES_TTL,
    DIRECTORY_MARGIN,
    SENDER_TTL,
    content_tail,
    copies_tail,
    directory_key,
    raw_copies_tail,
    sender_address_of,
    sender_tail,
)
from shared.email_intake_keys import key_hash as _hash
from shared.email_intake_settings import (
    ADDRESS_ENABLED,
    CONFIG_KEY,
    EMAIL_INTAKE_SOURCE,
    caps_from_row,
    stats_key,
    workspace_config_key,
    workspace_stats_key,
)
from shared.timestamps import now_iso
from shared.workspace_routing import RoutedWorkspace, route_inbox
from shared.ws_repo import WATERMARK_PARTITION, WorkspaceScope, watermark_key, ws_table

__all__ = ['IntakeState']

_PREFIX: Final = 'email_intake#'
THREAD_TTL: Final = timedelta(days=90)
SUBJECT_WINDOW: Final = timedelta(days=14)
MESSAGE_TTL: Final = timedelta(days=30)
FORWARD_TTL: Final = timedelta(days=180)
STATS_TTL: Final = timedelta(days=90)
# SENDER_TTL and DIRECTORY_MARGIN are shared/email_intake_keys.py's: the erasure's window of sender rows is built on
# them; ``_hash`` is its ``key_hash``.


def _tail(kind: str, *parts: str) -> str:
    """One inbox row's name after the prefix: ``<kind>#<part>[#<part>]``."""
    return '#'.join((kind, *parts))


def _subject_tail(normalised_subject: str, domain: str) -> str:
    return _tail('subject', _hash(f'{normalised_subject}|{domain}'))


def _content_tail(sender: str, content_hash: str) -> str:
    # (8.00.00, G67) shared/email_intake_keys.py's, which voc-retention rebuilds from an erased item
    return content_tail(sender, content_hash)


class _Rows:
    """One table's reads and writes in a scope: the deployment's table as it is (``Key=``), or the workspace's view
    (``ws_table``), which refuses a key outside the workspace before DynamoDB."""

    def __init__(self, table: Any, workspace: WorkspaceScope | None, key_attribute: str) -> None:
        self._table = table
        self._view = None if workspace is None else ws_table(workspace, table, key_attribute)

    def get(self, key: dict[str, str]) -> dict:
        return self._view.get_item(key) if self._view is not None else self._table.get_item(Key=key)

    def put(self, item: dict[str, Any]) -> None:
        if self._view is not None:
            self._view.put_item(item)
        else:
            self._table.put_item(Item=item)

    def update_row(self, key: dict[str, str], **kwargs: Any) -> None:
        if self._view is not None:
            self._view.update_item(key, **kwargs)
        else:
            self._table.update_item(Key=key, **kwargs)


def _epoch(delta: timedelta) -> int:
    return int(time.time() + delta.total_seconds())


@dataclass(frozen=True)
class ThreadView:
    """What the thread already holds."""

    exists: bool
    hashes: frozenset[str]


class IntakeState:
    """Reads and writes of one worker invocation (tables injected for tests)."""

    def __init__(self, watermarks: Any, aggregates: Any, *, day: str, workspace: WorkspaceScope | None = None) -> None:
        self._tables = (watermarks, aggregates)
        self.workspace = workspace
        self._watermarks = _Rows(watermarks, workspace, WATERMARK_PARTITION)
        self._aggregates = _Rows(aggregates, workspace, 'pk')
        self.day = day
        self._caps: dict[str, int] | None = None
        #: The inbox's settings row (its caps, and in a workspace whether its address answers), read once.
        self._config_row: dict[str, Any] | None = None

    def routed_inbox(self, local: str, workspaces: Any) -> RoutedWorkspace | None:
        """The workspace whose inbox claims ``local`` (``route_inbox``: its claim in voc-aggregates, its status in
        ``workspaces``; ``Unroutable`` for one that routes nowhere), else None."""
        return route_inbox(self._tables[1], local, workspaces)

    def in_workspace(self, workspace: WorkspaceScope) -> IntakeState:
        """The same invocation's state in ``workspace``: its own rows, caps and counters (E2)."""
        return IntakeState(*self._tables, day=self.day, workspace=workspace)

    # -- keys -------------------------------------------------------------------------------

    def _key(self, tail: str) -> dict[str, str]:
        """The watermarks key of one inbox row: ``email_intake#<tail>``, or the workspace's ``WS#{ws}#email_intake#…``."""
        if self.workspace is None:
            return {WATERMARK_PARTITION: f'{_PREFIX}{tail}'}
        return {WATERMARK_PARTITION: watermark_key(self.workspace, EMAIL_INTAKE_SOURCE, tail)}

    def _listed(self, tail: str, ttl: int) -> dict[str, str]:
        """``_key(tail)``, its directory row put first in a workspace (expiring after the row): the hard delete's way to
        it. Nothing for the deployment's rows, as before."""
        if self.workspace is not None:
            self._aggregates.put({**directory_key(self.workspace, tail),
                                  'ttl': ttl + int(DIRECTORY_MARGIN.total_seconds())})
        return self._key(tail)

    def _listed_kept(self, tail: str) -> dict[str, str]:
        """``_key(tail)`` of a row kept with no ``ttl`` (a raw copies row), its directory row put first in a workspace,
        with no ``ttl`` either: the hard delete's way to it."""
        if self.workspace is not None:
            self._aggregates.put(directory_key(self.workspace, tail))
        return self._key(tail)

    def _config_key(self) -> dict[str, str]:
        return dict(CONFIG_KEY) if self.workspace is None else workspace_config_key(self.workspace.ws)

    def _stats_key(self) -> dict[str, str]:
        return stats_key(self.day) if self.workspace is None else workspace_stats_key(self.workspace.ws, self.day)

    def address_on(self) -> bool:
        """Whether the workspace's address answers (its settings row's ``address_enabled``, E1); False for the
        deployment, whose aliases always answer."""
        if self.workspace is None:
            return False
        return self._config().get(ADDRESS_ENABLED) is True

    # -- caps and counters ---------------------------------------------------------------

    def caps(self) -> dict[str, int]:
        if self._caps is None:
            self._caps = caps_from_row(self._config())
        return self._caps

    def _config(self) -> dict[str, Any]:
        """The inbox's settings row (none: ``{}``), read once for ``caps`` and ``address_on`` (E2's commit review)."""
        if self._config_row is None:
            self._config_row = self._aggregates.get(self._config_key()).get('Item') or {}
        return self._config_row

    def count(self, counter: str, amount: int = 1) -> None:
        """``ADD counter :amount`` on today's stats row."""
        self._aggregates.update_row(
            self._stats_key(),
            UpdateExpression='ADD #c :n SET #t = if_not_exists(#t, :ttl)',
            ExpressionAttributeNames={'#c': counter, '#t': 'ttl'},
            ExpressionAttributeValues={':n': amount, ':ttl': _epoch(STATS_TTL)},
        )

    @staticmethod
    def _capped_add(rows: _Rows, key: dict, counter: str, cap: int, ttl: int) -> bool:
        """``ADD counter 1`` unless it already reached ``cap``; False when the cap holds."""
        try:
            rows.update_row(
                key,
                UpdateExpression='ADD #c :one SET #t = if_not_exists(#t, :ttl)',
                ConditionExpression='attribute_not_exists(#c) OR #c < :cap',
                ExpressionAttributeNames={'#c': counter, '#t': 'ttl'},
                ExpressionAttributeValues={':one': 1, ':cap': cap, ':ttl': ttl},
            )
        except ClientError as error:
            if is_conditional_check_failure(error):
                return False
            raise
        return True

    def admit_daily(self) -> bool:
        """Count one more received email today; False past the overall daily cap."""
        return self._capped_add(self._aggregates, self._stats_key(), 'received',
                                self.caps()['daily_cap'], _epoch(STATS_TTL))

    def admit_sender(self, sender_bucket: str) -> bool:
        """Count one more email for ``sender_bucket`` (an address or ``domain:<d>``) today; False past the cap."""
        ttl = _epoch(SENDER_TTL)
        key = self._listed(sender_tail(sender_bucket, self.day), ttl)
        return self._capped_add(self._watermarks, key, 'count', self.caps()['sender_daily_cap'], ttl)

    def spend_model_call(self) -> bool:
        """Take one model call from today's budget; False when it is spent."""
        budget = self.caps()['daily_model_calls']
        if budget <= 0:
            return False
        return self._capped_add(self._aggregates, self._stats_key(), 'model_calls', budget, _epoch(STATS_TTL))

    # -- dedupe markers -------------------------------------------------------------------

    def message_seen(self, item_id: str) -> bool:
        item = self._watermarks.get(self._key(_tail('message', item_id))).get('Item')
        return bool(item) and int(item.get('ttl', 0)) > time.time()

    def mark_message(self, item_id: str) -> None:
        ttl = _epoch(MESSAGE_TTL)
        self._watermarks.put({
            **self._listed(_tail('message', item_id), ttl), 'ttl': ttl,
            'seen_at': now_iso(),
        })

    def subject_thread(self, normalised_subject: str, domain: str) -> str | None:
        """The thread a ``Re:`` without headers belongs to: same subject + domain within 14 days."""
        if not normalised_subject:
            return None
        item = self._watermarks.get(self._key(_subject_tail(normalised_subject, domain))).get('Item') or {}
        last_seen = item.get('last_seen')
        if not isinstance(last_seen, str) or not isinstance(item.get('thread_id'), str):
            return None
        try:
            stale = datetime.fromisoformat(last_seen) < datetime.now(UTC) - SUBJECT_WINDOW
        except (TypeError, ValueError):
            return None
        if stale:
            return None
        return item['thread_id']

    def remember_subject(self, normalised_subject: str, domain: str, thread_id: str) -> None:
        if not normalised_subject:
            return
        ttl = _epoch(SUBJECT_WINDOW)
        self._watermarks.put({
            **self._listed(_subject_tail(normalised_subject, domain), ttl),
            'thread_id': thread_id, 'last_seen': now_iso(), 'ttl': ttl,
        })

    def content_thread(self, sender: str, content_hash: str) -> str | None:
        """The thread a fresh email's text already landed in, from the same sender within 14 days.

        Catches a re-sent copy under a new ``Message-ID`` (a client re-send, a relay that rewrites
        ids, a copy to a second alias) that the Message-ID marker cannot see.
        """
        if not sender or not content_hash:
            return None
        item = self._watermarks.get(self._key(_content_tail(sender, content_hash))).get('Item') or {}
        thread_id = item.get('thread_id')
        if not isinstance(thread_id, str) or int(item.get('ttl', 0)) <= time.time():
            return None
        return thread_id

    def remember_content(self, sender: str, content_hash: str, thread_id: str) -> None:
        if not sender or not content_hash:
            return
        ttl = _epoch(SUBJECT_WINDOW)
        self._watermarks.put({
            **self._listed(_content_tail(sender, content_hash), ttl), 'thread_id': thread_id, 'ttl': ttl,
        })

    # -- copies (8.00.00, G66) ------------------------------------------------------------

    def record_copies(self, people: tuple[str, ...], *, original: str | None = None,
                      raw_key: str | None = None) -> None:
        """Name the email's copies under each address of ``people`` (its sender, a forward's original author; one
        that cannot be a person's, no ``@``, is skipped): ``original`` (the ``inbound-raw/`` folder) in the day's
        copies row, ``raw_key`` (a raw-lake ``.eml`` no item may point at) in the month's raw copies row. One
        ``ADD`` each, so a redelivery adds nothing; written before the email is queued, so no copy is ever unnamed.
        A failed write raises: SQS brings the email back."""
        addresses = dict.fromkeys(address for address in map(sender_address_of, people) if address)
        for address in addresses:
            if original:
                ttl = _epoch(COPIES_TTL)
                self._watermarks.update_row(
                    self._listed(copies_tail(address, self.day), ttl),
                    UpdateExpression='ADD #k :k SET #t = :ttl',
                    ExpressionAttributeNames={'#k': 'keys', '#t': 'ttl'},
                    ExpressionAttributeValues={':k': {original}, ':ttl': ttl})
            if raw_key:
                self._watermarks.update_row(
                    self._listed_kept(raw_copies_tail(address, self.day[:7])),
                    UpdateExpression='ADD #k :k', ExpressionAttributeNames={'#k': 'keys'},
                    ExpressionAttributeValues={':k': {raw_key}})

    # -- threads --------------------------------------------------------------------------

    def thread(self, thread_id: str) -> ThreadView:
        item = self._watermarks.get(self._key(_tail('thread', thread_id))).get('Item')
        if not item:
            return ThreadView(exists=False, hashes=frozenset())
        hashes = item.get('hashes') or set()
        return ThreadView(exists=True, hashes=frozenset(str(value) for value in hashes))

    def bump_thread(self, thread_id: str, counter: str, content_hash: str | None = None) -> None:
        """Count ``counter`` on the thread; with ``content_hash``, record it as seen too."""
        names = {'#c': counter, '#t': 'ttl', '#l': 'last_seen'}
        ttl = _epoch(THREAD_TTL)
        values: dict[str, Any] = {':one': 1, ':ttl': ttl, ':now': now_iso()}
        expression = 'ADD #c :one'
        if content_hash:
            expression += ', hashes :h'
            values[':h'] = {content_hash}
        self._watermarks.update_row(
            self._listed(_tail('thread', thread_id), ttl),
            UpdateExpression=f'{expression} SET #t = :ttl, #l = :now',
            ExpressionAttributeNames=names,
            ExpressionAttributeValues=values,
        )

    # -- forwards -------------------------------------------------------------------------

    def forward_item(self, original_hash: str) -> str | None:
        item = self._watermarks.get(self._key(_tail('forward', original_hash))).get('Item') or {}
        item_id = item.get('item_id')
        return item_id if isinstance(item_id, str) else None

    def record_forward(self, original_hash: str, item_id: str, forwarder_domain: str) -> None:
        """One more forward of the original: its item id, the forwarder's domain, the count."""
        ttl = _epoch(FORWARD_TTL)
        self._watermarks.update_row(
            self._listed(_tail('forward', original_hash), ttl),
            UpdateExpression='ADD forwards :one, forwarded_by :d SET item_id = if_not_exists(item_id, :id), #t = :ttl',
            ExpressionAttributeNames={'#t': 'ttl'},
            ExpressionAttributeValues={':one': 1, ':d': {forwarder_domain or 'unknown'}, ':id': item_id,
                                       ':ttl': ttl},
        )
