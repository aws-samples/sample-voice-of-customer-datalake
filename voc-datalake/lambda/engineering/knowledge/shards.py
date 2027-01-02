"""A map step's shard budget (docs/autonomous-engineering.md, "Map").

The Understand flow's coordinator fans a map step out into shards (``runtime/harness/coordinator.py`` ``fan_out``: by
package, or a page of the history or the pull requests, ``history/<n>``, ``pr_pages/<n>``), and each mapper agent maps
its shard in its own session with its tools (``write_notes``). What a shard may hold is ``Budget``: the host's pages
are ``history_window`` commits and ``pr_page`` pull requests (the broker's ``HISTORY_PAGE_COMMITS`` and
``PULL_REQUEST_PAGE``, held equal by connectors/test/test_host_pages.py), and the harness holds a mapper to
``max_seconds`` on one shard (``runtime/harness/knowledge_tools.py`` ``shard_timed``).

(8.00.00) The one-model-call map step that cut a package here into byte-bounded shards and mapped each cut
(``mapper.py``, ``file_shards``, ``history_shards``, ``pull_request_shards``, a 48 KB byte budget) was removed with
``understand_package``, its last caller: the mapper agents map in their sessions.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Budget:
    history_window: int = 50
    pr_page: int = 20
    #: (large repositories) How long a mapper may take on one shard, in seconds: past it its reads answer that its time
    #: is spent, and it writes the notes it has and finishes (``runtime/harness/knowledge_tools.py`` ``shard_timed``),
    #: so one huge package never holds an Understand run.
    max_seconds: int = 20 * 60

    def __post_init__(self) -> None:
        if self.history_window < 1 or self.pr_page < 1 or self.max_seconds < 1:
            raise ValueError('a budget holds at least one item, for at least one second')
