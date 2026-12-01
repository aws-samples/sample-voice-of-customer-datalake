"""A refresh's draft: what the Understand flow's mapper (``knowledge/understand.py``, in the agent's session) and an
Understand run's end (``runtime/understand_end.py``, in voc-engineering-runtime, 7.114.00) share.

Kept apart from ``understand.py`` so the runtime's Lambda imports only this: never the map step's model call or the
shard cutter, which run in the agent's session alone.
"""
from __future__ import annotations

from collections.abc import Callable, Sequence

from engineering.knowledge.notes import Note
from engineering.knowledge.reduce import Origin, reduce_package
from engineering.knowledge.store import Actor, PackStore, PackVersion
from engineering.knowledge.workspaces import Package


def publish_refresh(store: PackStore, ws: str, connection: str, package: str, notes: Sequence[Note],
                    packages: Sequence[Package], *, author: Actor, built_from: str,
                    check: Callable[[str], bool | None] | None = None) -> PackVersion:
    """``package``'s notes reduced on its latest approved version (its people's edits kept; 7.210.00: what it kept
    and dropped marked against that version, ``check`` the kept citations, when given) and published as a draft
    refresh built from ``built_from`` and based on that version (the Understand flow's tail, and an Understand run's
    end's)."""
    previous = store.latest_approved(ws, connection, package)
    base = Origin(previous.version.version, previous.version.built_from) if previous else None
    pack = reduce_package(package, notes, previous.pack if previous else None, packages, base=base, check=check)
    return store.publish(ws, connection, pack, author=author, reason='refresh', built_from=built_from,
                         base_version=previous.version.version if previous else 0)
