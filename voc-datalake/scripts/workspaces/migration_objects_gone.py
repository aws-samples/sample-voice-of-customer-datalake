"""3h-M3, the delta's object half of ``delta-gone`` (7.603.00; voc-lead's ruling of 12-15 01:04, a trust bug: TENETS.md
D5): the copies in default of the prefix walks' objects whose source is gone from the deployment since they were copied.

M2's object walks (migrate_copy.py ``RAW_PLAN``, ``MEMORY_IMPORTS_PLAN``, ``PROCESSED_PLAN``, ``ENGINEERING_PLAN``) copy
each listed source object to a key below default's prefix, the source's key with its prefix swapped
(migration_objects.py ``copy_key``, ``memory_import_key``, ``processed_key``; migration_engineering_objects.py
``moved_key``). M3's delta walks them again and copies what is new, but nothing removed the copy of a source deleted
since: an erasure or a retention window that removed the deployment's object without its copy (the erasure's reach
failing), a hand delete. Such a copy defeats the erasure, so M3 stops on it, naming each one by its family (the
prefix walk it came from) and its source's key, never its content. Nothing is deleted here: a raw-data delete is only
the two deleters' (D1, D5), and the owner decides each one.

**Found by listing alone** (``gone_on_page``): default's copies of a family a ``ListObjectsV2`` page at a time, each
mapped to its source's key (``GoneWalk.source_of``: the prefix swapped back; the order is kept, both prefixes fixed),
and the source prefix listed beside them (``sources_present``): a page of sources from just below the first copy's
source not yet matched (``_below``), so a range the walk never copied (the S3 import originals, ``raw/s3_import/``) is
jumped, never listed through. A source is there when its current version is listed (a delete marker over it, or an
archived object a HEAD finds gone, is not). The source listing a copy page may take is capped (``MAX_SOURCE_PAGES``):
past it the page stops by name (``SourceWalkTooLong``), never guessed.

**The import bucket's archived files expire by their own rule** (lib/stacks/ingestion-stack.ts, 90 days): a
``processed/`` copy whose source is gone and that its source's date says is due (migration_processed_expiry.py
``judge``: ``due``, by the copy's own HEAD) is ``expired``, the expiry runner's (expire_processed.py) to delete, and
counted as a note, never a stop. Any other gone source's copy, in any family, is ``gone``."""
from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Final

import migration_engineering_objects as eng_objects  # this folder: the engineering objects' source prefix
import migration_objects as objects  # this folder: the walks' prefixes and the listing's entry
import migration_processed_expiry as expiry  # this folder: a processed copy's due date

GONE: Final = 'gone'
EXPIRED: Final = 'expired'
#: The source pages one copy page may list (``PAGE_KEYS`` each): a million keys, far past any gap a copied prefix
#: leaves between two copies but the left-behind S3 import originals, which the jump skips.
MAX_SOURCE_PAGES: Final = 1000


class SourceWalkTooLong(RuntimeError):
    """A copy page's source listing passed ``MAX_SOURCE_PAGES`` without reaching its last copy's source."""

    def __init__(self, family: str) -> None:
        super().__init__(family)
        self.family = family


@dataclass(frozen=True)
class GoneWalk:
    """One prefix walk's copies judged: its ``family`` (the report's name for it, the prefix walk the copies came
    from), which bucket it is in (``bucket``: ``RAW_BUCKET``, ``IMPORT_BUCKET`` or ``ENGINEERING_BUCKET``, the store
    reader migrate_copy.py's ``walk_bucket`` names it by), the source prefix and default's prefix of its copies
    (``copies``, by default's id), and whether a gone source's due copy is the expiry runner's (``expires``: the import
    bucket's ``processed/``)."""

    family: str
    bucket: str
    source: str
    copies: Callable[[str], str]
    expires: bool = False

    def source_of(self, ws: str, copy_key: str) -> str:
        """The source key a copy of this walk was made from (its prefix swapped back); ValueError for a key outside
        default's prefix of this walk."""
        prefix = self.copies(ws)
        if not copy_key.startswith(prefix):
            raise ValueError("a key outside the walk's copies")
        return f'{self.source}{copy_key[len(prefix):]}'


#: Which store reader names each walk's bucket (``Store.raw_bucket_name``, ``import_bucket_name``,
#: ``engineering_bucket``).
RAW_BUCKET: Final = 'raw'
IMPORT_BUCKET: Final = 'import'
ENGINEERING_BUCKET: Final = 'engineering'
#: The engineering objects' family (migrate_copy.py ``ENGINEERING_FAMILY``, the engineering step's one prefix).
ENGINEERING: Final = 'engineering'

#: Every prefix walk M2 copies and M3's delta copies again, in the order the object half judges them.
WALKS: Final[tuple[GoneWalk, ...]] = (
    *(GoneWalk(family, RAW_BUCKET, prefix, lambda ws, prefix=prefix: f'ws/{ws}/{prefix}')
      for family, prefix in objects.COPY_PREFIXES.items()),
    *(GoneWalk(family, RAW_BUCKET, prefix, lambda ws, prefix=prefix: f'ws/{ws}/{prefix}')
      for family, prefix in objects.MEMORY_IMPORTS_PREFIXES.items()),
    *(GoneWalk(family, IMPORT_BUCKET, prefix, lambda ws, prefix=prefix: f'ws/{ws}/{prefix}', expires=True)
      for family, prefix in objects.PROCESSED_PREFIXES.items()),
    GoneWalk(ENGINEERING, ENGINEERING_BUCKET, eng_objects.SOURCE_PREFIX, lambda ws: f'ws/{ws}/'),
)

Page = Callable[[str | None], tuple[Sequence[objects.Listed], str | None]]


def _below(key: str) -> str:
    """A ``StartAfter`` just below ``key``: every key from ``key`` on is listed after it, and only the few that share
    all of ``key`` but its last character and sort before it come first."""
    return key[:-1]


def sources_present(needed: Sequence[str], page: Page, family: str, max_pages: int = MAX_SOURCE_PAGES) -> set[str]:
    """Which of ``needed`` (sorted source keys) the source prefix lists (``page``: one listing page after a key, and
    its last key when more follow), listing from just below the first key not yet matched whenever the listing is
    behind it. SourceWalkTooLong past ``max_pages``."""
    present: set[str] = set()
    wanted = list(needed)
    index = 0
    cursor: str | None = None
    for _page in range(max_pages):
        if index >= len(wanted):
            return present
        start = _below(wanted[index])
        listed, last = page(start if cursor is None or cursor < start else cursor)
        for entry in listed:
            while index < len(wanted) and wanted[index] < entry.key:
                index += 1   # listed past it: not there
            if index < len(wanted) and wanted[index] == entry.key:
                present.add(entry.key)
                index += 1
        if last is None or index >= len(wanted):   # the prefix's end (every key still wanted is not there), or done
            return present
        cursor = last
    raise SourceWalkTooLong(family)


@dataclass(frozen=True)
class Judged:
    """One copy page judged: the source keys of the copies whose source is gone (``gone``), how many of those are
    the expiry runner's (``expired``, a note), the copies read and the walk's next cursor (None at its end)."""

    gone: list[str]
    expired: int
    read: int
    after: str | None


def gone_on_page(walk: GoneWalk, ws: str, after: str | None, *, copies: Page, sources: Page,
                 head: Callable[[str], Mapping[str, Any] | None], now: datetime) -> Judged:
    """One page of default's copies of ``walk`` after the copy key ``after``, each judged against the source listing
    (the module docstring); ``head`` reads a gone source's copy's HEAD for the expiry's rule (None: gone since the
    listing, so not judged)."""
    listed, last = copies(after)
    keys = [entry.key for entry in listed]
    wanted = [walk.source_of(ws, key) for key in keys]
    present = sources_present(wanted, sources, walk.family) if wanted else set()
    gone: list[str] = []
    expired = 0
    for key, source in zip(keys, wanted, strict=True):
        if source in present:
            continue
        if walk.expires:
            found = head(key)
            if found is None:
                continue   # the copy itself gone since the listing
            if expiry.judge(key, found, now).verdict == expiry.DUE:
                expired += 1
                continue
        gone.append(source)
    return Judged(gone, expired, len(keys), last)
