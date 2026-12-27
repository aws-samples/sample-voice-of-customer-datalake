"""voc-retention: an erasure by email reaches the email inbox's per-sender counters (TENETS.md D5, the D5 row of
7.447.00, fixed in 7.473.00; docs/email-intake.md#erasure-of-the-state-rows, docs/multi-workspace.md "Email intake per
workspace").

What the inbox keeps about a sender (voc-watermarks, keyed on ``source`` alone; email_intake/state.py): its per-sender
daily count, ``email_intake#sender#<hash>#<day>`` (a workspace's ``WS#{ws}#email_intake#sender#…``, listed in
voc-aggregates' ``WS#{ws}#EMAIL_SENDER_KEYS`` / ``email_intake#sender#…``, since 8.00.00; ``WS#{ws}#WATERMARK_KEYS``
before), where ``<hash>`` is the unsalted SHA-256 of
the sender's address (its first 32 hex characters) when SPF or DKIM passed: pseudonymous personal data, a count and a
``ttl`` (``SENDER_TTL``, 2 days). The key is built by shared/email_intake_keys.py, the one source the intake writes it
with, so the address leads to it: the address read as the intake reads a ``From`` header (``sender_address_of``:
``parseaddr``, trimmed, lower-cased, as email_intake/guards.py ``sender_address``; a value with no ``@``, or naming a
``domain:`` bucket, which has no ``@``, reaches nothing), each day of the counter rows' window
(``SENDER_ERASURE_DAYS``: today and the 5 days before, the row's ``ttl`` then ``TTL_SWEEP_ALLOWANCE``, 3 days, for
DynamoDB's TTL sweep, the arithmetic beside the constant) deleted by its exact key, one DeleteItem each (``ReturnValues`` ``ALL_OLD``: the deleted row comes back only to be counted, so only a row that
existed is, ``email_sender_rows_deleted``); no GetItem, Query or Scan of voc-watermarks. DynamoDB documents no bound
on its TTL sweep ("typically within a few days"): a row it has not removed past its window is left, until it does.
Since 8.01.00 (G66) each scope's step first reads the address's copies rows and deletes the copies they name (the
inbox's originals, the raw copies no item names: email_copies.py ``erase_indexed``), and an erasure by email limited to
the source ``email_intake`` walks this phase too (``applies``). A DeleteItem that fails raises: the step, and the job,
fail with it (nothing counted for that row), and the next
erasure of the address deletes what is left (every delete is idempotent). In a workspace each day's directory row
goes too (its exact key, after that day's row: the hard delete's way to a row stays while the row does), counted with
nothing (it holds the same hash), over a window of its own (``DIRECTORY_ERASURE_DAYS``: today and the 8 days before):
it is put again at every count of its day, its ``ttl`` ``SENDER_TTL`` plus ``DIRECTORY_MARGIN`` after that count, so a
directory row of a day older than the counter rows' window can still be there after its row is gone, and is deleted
whether or not the row still exists. Every day of each window is tried, whether or not an earlier day had a row.

Which scopes: the deployment's erasure by email without a source deletes the deployment's rows, then every listed
workspace's (workspaces.py ``listing_page``, its re-walk too: every one, as a former sender's rows stay in a workspace's
inbox): the migrating default is listed, so M2's ``email-intake-dedupe`` copies (``WS#{d}#email_intake#sender#…``,
each listed in default's directory) go as a workspace's. A workspace's own erasure by email deletes its own rows only
(its cursor may name no other, ``workspaces.checked_page``). Without voc-workspaces the deployment's job deletes its own
scope's only. An erasure by email limited to ``email_intake`` walks the same (8.01.00). Every other erasure (by
author, source id, CSV row, by email limited to another source, or of one source) and a retention window do not apply; nor does a build without ``EMAIL_SENDERS_TABLE``.

Not reached, left to their ``ttl`` (TENETS.md D5): the rows no address leads to, because their key is a hash of
something else, so finding them would need a Scan of voc-watermarks: a forward (``forward#<content hash>``, its
``forwarded_by`` the forwarders' domains, 180 days), a subject row (subject and domain, 14 days), a thread and a
message (ids; 90 and 30 days). Nor the ``domain:<domain>`` bucket an unauthenticated sender is counted in: shared by
everyone at the domain, no one person's. A content row (``content#<hash of address|content hash>``, 14 days) is
reached by the items phase since 8.01.00 (G67, email_copies.py ``reach_item``): its key rebuilt from an erased item's
``metadata.message_hash`` and kept address (a source under ``pii: allow``; never a forward's, whose content row is the
forwarder's address); with the default ``redact`` the item keeps no address and the row is left to its ``ttl``.

IAM (lib/stacks/retention-email-senders.ts): the DeleteItem on ``email_intake#sender#*`` reaches every sender's row,
``domain:`` buckets included, and the one on voc-aggregates' ``WS#{ws}#EMAIL_SENDER_KEYS`` every sender's directory
rows of that workspace (8.00.00, G164: listed apart from every other plugin's watermarks); tenet 6's gap, held by this
code to the erased address's keys only. For the upgrade, the role keeps its delete on ``WS#{ws}#WATERMARK_KEYS`` too,
where the directory rows of before 8.00.00 are until they expire (``legacy_sender_directory_key``, at most
``DIRECTORY_ERASURE_DAYS`` plus the TTL sweep): that one still reaches every plugin's listing of the workspace, and
goes in the release after 8.00.00, once no such row can be left.

No tombstone (as the asks' senders, participants.py, record each ask but not the address): a counter row is no item,
it holds a count and a ``ttl``, and its only name is the address's hash, which a record of it would keep; the job and
audit rows carry the count (runs.py, as ``board_ballots_erased``). A workspace's exports are not touched: an export
never carries voc-watermarks (jobs/workspace_export/entities.py ``NOT_EXPORTED``).

The cursor: the workspace walk's own state (workspaces.py) and, the deployment's, ``deployment_done``. One step deletes
one scope's rows (at most ``SENDER_ERASURE_DAYS + 2 * DIRECTORY_ERASURE_DAYS`` DeleteItems: 24, each directory day in
the senders' listing and in the one of before 8.00.00) or reads one page of the listing; a hand-over
resumes at the next workspace (every delete is idempotent).
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from typing import Any, Final

from jobs.retention import email_copies, workspaces
from jobs.retention.members import STORE_MEMBERS
from jobs.retention.runs import email_without_source
from shared.email_intake_keys import (
    DIRECTORY_ERASURE_DAYS,
    erasure_days,
    legacy_sender_directory_key,
    sender_address_of,
    sender_directory_key,
    sender_row_key,
)
from shared.email_intake_settings import EMAIL_INTAKE_SOURCE
from shared.ingest_tables import table_view
from shared.retention import EMAIL_SENDER_ROW_COUNTER
from shared.ws_repo import WATERMARK_PARTITION, WORKSPACE_FIELD, WorkspaceScope, scope_from_message

__all__ = ['STORE_WATERMARKS', 'SenderRowEraser', 'applies']

#: The phase's name (handler.py) and voc-watermarks' key in the walk's tables.
STORE_WATERMARKS: Final = email_copies.STORE_WATERMARKS
DEPLOYMENT_DONE: Final = workspaces.DEPLOYMENT_DONE


def applies(run: Mapping[str, Any], tables: Mapping[str, Any]) -> bool:
    """An erasure by email not limited to a source, or (8.01.00) limited to the inbox's own (``email_intake``: its
    copies index is that source's), the deployment's or a workspace's own, with voc-watermarks configured
    (``EMAIL_SENDERS_TABLE``)."""
    inbox_only = email_without_source({**run, 'source': None}) and run.get('source') == EMAIL_INTAKE_SOURCE
    return (email_without_source(run) or inbox_only) and STORE_WATERMARKS in tables


class SenderRowEraser:
    """One erasure's walk of the inbox's sender rows (the module docstring), one step at a time."""

    def __init__(self, run: dict[str, Any], tables: Mapping[str, Any], value: str, *,
                 clock: Callable[[], datetime] = workspaces.utc_now, s3: Any = None, raw_bucket: str = '') -> None:
        # The address first: None (no '@') makes every step a no-op.
        self._address = sender_address_of(value)
        self._run, self._clock = run, clock
        # (8.01.00, G66) the copies the intake named under the address (email_copies.py ``erase_indexed``); none
        # without an S3 client
        self._copies = None if s3 is None else email_copies.EmailCopies(
            run, s3, tables, inbound=email_copies.inbound_bucket(), raw_bucket=raw_bucket)
        self._watermarks, self._aggregates = tables[STORE_WATERMARKS], tables['aggregates']
        self._workspaces = tables.get(STORE_MEMBERS)

    def step(self, cursor: Mapping[str, Any] | None) -> dict[str, Any] | None:
        """One step from ``cursor`` (None: the start), and the cursor of the next; None once done: the deployment's
        rows (its job's first step), else the next carried workspace's, else the listing's next page, else the end."""
        if self._address is None:
            return None
        only = workspaces.named(self._run)
        if not cursor:
            here = workspaces.start(self._run, self._clock)
            if only is None:
                self._erase_in(None)
                here[DEPLOYMENT_DONE] = True
            return here
        here = dict(cursor)
        if only is None and here.get(DEPLOYMENT_DONE) is not True:
            # A deployment's cursor that does not say its own rows went: walking on would skip them.
            raise ValueError("a deployment's cursor does not say the deployment's sender rows were erased")
        page = workspaces.checked_page(self._run, here)
        if page:
            scope = scope_from_message({WORKSPACE_FIELD: page[0]})
            with workspaces.inside(scope):
                self._erase_in(scope)
            return {**here, 'ws': page[1:]}
        if here.get('listing_done') or self._workspaces is None:
            return None
        return workspaces.listing_page(self._run, self._workspaces, here, self._clock())

    def _erase_in(self, scope: WorkspaceScope | None) -> None:
        """Each day's counter row of the address in ``scope`` deleted by its key over the counter rows' window (counted
        when it existed), and in a workspace each day's directory row after it, over the directory rows' longer window."""
        rows = table_view(scope, self._watermarks, WATERMARK_PARTITION)
        address = str(self._address)
        today = self._clock().astimezone(UTC).date()
        if self._copies is not None:
            # (8.01.00, G66) first the copies the address's rows name, each with its tombstone, then those rows
            self._copies.erase_indexed(address, scope, today)
        counted = set(erasure_days(today))
        for day in erasure_days(today, DIRECTORY_ERASURE_DAYS):
            if day in counted:
                gone = rows.delete_item(sender_row_key(address, day, scope), ReturnValues='ALL_OLD').get('Attributes')
                if gone:
                    workspaces.count(self._run, EMAIL_SENDER_ROW_COUNTER)
            if scope is not None:
                # The senders' own listing since 8.00.00, and where a row of before the upgrade still is until its
                # ``ttl`` (``legacy_sender_directory_key``): a delete of a key that is not there is a no-op.
                view = table_view(scope, self._aggregates)
                view.delete_item(sender_directory_key(address, day, scope))
                view.delete_item(legacy_sender_directory_key(address, day, scope))
