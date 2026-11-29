"""A refresh's draft: what the Understand flow's mapper (``knowledge/understand.py``, in the agent's session) and an
Understand run's end (``runtime/understand_end.py``, in voc-engineering-runtime, 7.114.00) share.

Kept apart from ``understand.py`` so the runtime's Lambda imports only this: never the map step's model call or the
shard cutter, which run in the agent's session alone.
"""
from __future__ import annotations

from collections.abc import Sequence

from engineering.knowledge.notes import Note
from engineering.knowledge.reduce import reduce_package
from engineering.knowledge.store import Actor, PackStore, PackVersion
from engineering.knowledge.workspaces import Package


def publish_refresh(store: PackStore, ws: str, connection: str, package: str, notes: Sequence[Note],
                    packages: Sequence[Package], *, author: Actor, built_from: str) -> PackVersion:
    """``package``'s notes reduced on its latest approved version (its people's edits kept) and published as a draft
    refresh built from ``built_from`` and based on that version (the Understand flow's tail, and an Understand run's
    end's)."""
    previous = store.latest_approved(ws, connection, package)
    pack = reduce_package(package, notes, previous.pack if previous else None, packages)
    return store.publish(ws, connection, pack, author=author, reason='refresh', built_from=built_from,
                         base_version=previous.version.version if previous else 0)
