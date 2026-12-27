"""Backfill across runs: where a target's read stopped early, so the next run continues there.

A target whose read stopped because the run ran out of time (``time``), reached
its review cap (``reviews``, while the target's own review limit was not reached)
or met a page that failed (``failed``: that page is the one read next), with a page
left to read, gets a cursor watermark ``{prefix}_resume`` = ``{"url", "page",
"reviews"}``: the page to read next, the pages read so far and the reviews taken so
far by this backfill. The next run (manual or scheduled) starts the target at the
cursor, counts pages and reviews from it, treats every review as new and does not
stop on a page with nothing new. A resumed read that fails at its own page keeps the
cursor, counting the reads in a row that do so (``failed_runs``, stored only above
zero), and gives it up after ``MAX_FAILED_RUNS``: one page that always fails cannot
hold a target's new reviews back for good. Since 8.00.00 the backfill then goes on at the
page after it when the listing numbers its pages (``?page=N``) and that page is within the
target's pages, so the pages after it are still read; a listing that only links its next
page cannot be stepped over (a page that never loads gives no link), and its next read
starts at the first page, as before. A read that fails there because the browser
connection closed (``session_lost``: most often not the page's doing) counts toward a
bound of its own instead (``lost_runs``, ``MAX_LOST_RUNS``), never toward the first, so
a session lost alone does not give a place up after three reads; a page that closes the
browser on every read is still given up, after six. Any other ending (a limit reached, no
next page, blocked, off-host, an error outside a page's read) clears the cursor. A
one-page step (Bedrock web search, the snippets) never touches it: it reads the
page's newest reviews, the cursor is the browser's backfill of the older pages.
"""

import json
from collections.abc import Callable
from dataclasses import asdict, dataclass
from typing import Final

from page_reader import page_parameter_successor, same_origin
from target_reader import TargetResult
from web_items import WebTarget

from shared.llm_json import json_object_or_none
from shared.web_review_targets import TargetError, checked_url

#: The stops a later run may continue from.
RESUMABLE_STOPS: Final = frozenset({'time', 'reviews', 'failed'})
#: The runs in a row a resumed read may fail at its own page before its place is given up.
MAX_FAILED_RUNS: Final = 3
#: The runs in a row a resumed read may lose the browser at its own page before its place is given up.
MAX_LOST_RUNS: Final = 6


@dataclass(frozen=True)
class ResumeCursor:
    url: str
    page: int
    reviews: int
    #: The runs in a row that resumed here and failed at once (stored only above zero).
    failed_runs: int = 0
    #: The resumed reads the browser connection closed on, counted apart from the failed ones (``MAX_LOST_RUNS``;
    #: stored only above zero; a read that moves on starts both again).
    lost_runs: int = 0


def _count(value: object) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) and value >= 0 else None


def parsed_cursor(stored: str | None, target: WebTarget) -> ResumeCursor | None:
    """The stored cursor when it is well formed and still applies to *target*, else ``None``.

    It must name a URL on the target's origin the outbound policy allows, and the
    target's limits (perhaps lowered since) must not be reached already.
    """
    data = json_object_or_none(stored) if stored else None
    if data is None:
        return None
    url, page, reviews = data.get('url'), _count(data.get('page')), _count(data.get('reviews'))
    failed_runs = _count(data.get('failed_runs', 0)) or 0
    lost_runs = _count(data.get('lost_runs', 0)) or 0
    if not isinstance(url, str) or page is None or reviews is None or not same_origin(url, target.url):
        return None
    try:
        checked_url(url)
    except TargetError:
        return None
    limit = target.review_limit
    if page >= target.page_limit or (limit is not None and reviews >= limit):
        return None
    return ResumeCursor(url=url, page=page, reviews=reviews, failed_runs=failed_runs, lost_runs=lost_runs)


def next_cursor(cursor: ResumeCursor | None, result: TargetResult, *, target_limit_left: int | None,
                page_limit: int | None = None) -> ResumeCursor | None:
    """Where the next run continues the target, or ``None`` when its read is finished.

    *target_limit_left* is what the target's own review limit allowed this read (``None``:
    no limit); reaching it ends the backfill, while the run's cap does not. A resumed read
    that failed at its own page (it moved on from none) counts one more failed run, and the
    last of ``MAX_FAILED_RUNS`` gives the page up; one that lost the browser there counts one
    more lost read instead, the last of ``MAX_LOST_RUNS`` giving it up; one that moved on
    first starts both counts again. A page given up is stepped over when the listing numbers
    its pages and the next one is within *page_limit* (the target's pages; ``None``: no
    limit), else the place is given up (``None``: the next read starts at the first page).
    """
    if result.stop not in RESUMABLE_STOPS or result.resume_url is None:
        return None
    if result.stop == 'reviews' and target_limit_left is not None and len(result.reviews) >= target_limit_left:
        return None
    failed_runs = lost_runs = 0
    if result.stop == 'failed' and cursor is not None and result.resume_page == cursor.page:
        failed_runs, lost_runs = cursor.failed_runs, cursor.lost_runs
        if result.session_lost:
            lost_runs += 1
        else:
            failed_runs += 1
        if failed_runs >= MAX_FAILED_RUNS or lost_runs >= MAX_LOST_RUNS:
            within = page_limit is None or result.resume_page + 1 < page_limit
            carried_on = cursor.reviews + len(result.reviews)
            return _past_given_up(result.resume_url, result.resume_page, carried_on) if within else None
    carried = cursor.reviews if cursor else 0
    return ResumeCursor(url=result.resume_url, page=result.resume_page, reviews=carried + len(result.reviews),
                        failed_runs=failed_runs, lost_runs=lost_runs)


def _past_given_up(failed_url: str, failed_page: int, reviews: int) -> ResumeCursor | None:
    """Where the backfill goes on once its page is given up (8.00.00): the page after it, when the listing numbers its
    pages (``page_parameter_successor``, the query alone changed: a page that never loads gives no next link), so the
    pages after a page that always fails are still read; ``None`` (the next read starts at the first page, as before)
    when it cannot be stepped over. *reviews*: the backfill's so far, this read's included."""
    url = page_parameter_successor(failed_url)
    if url is None:
        return None
    try:
        checked_url(url)
    except TargetError:
        return None
    return ResumeCursor(url=url, page=failed_page + 1, reviews=reviews)


#: The cursor's counts, each stored only above zero.
_COUNTS: Final = frozenset({'failed_runs', 'lost_runs'})


class ResumeStore:
    """Every target's cursor, read through *get* and written through *put* (the watermarks).

    A cursor is written only when it changes; clearing writes ``''`` only over a stored value.
    """

    def __init__(self, get: Callable[[str], str | None], put: Callable[[str, str], None]):
        self._get = get
        self._put = put
        self._stored: dict[str, str] = {}

    @staticmethod
    def key(target: WebTarget) -> str:
        return f'{target.watermark_prefix}_resume'

    def load(self, target: WebTarget) -> ResumeCursor | None:
        key = self.key(target)
        stored = self._get(key) or ''
        self._stored[key] = stored
        return parsed_cursor(stored, target)

    def save(self, target: WebTarget, cursor: ResumeCursor | None) -> None:
        key = self.key(target)
        fields = {name: value for name, value in asdict(cursor).items()
                  if name not in _COUNTS or value} if cursor else {}  # (the counts stored only above zero)
        value = json.dumps(fields, separators=(',', ':')) if cursor else ''
        if self._stored.get(key, '') != value:
            self._put(key, value)
            self._stored[key] = value
