"""A mapper's listing of its package (8.00.00, runtime/listing.py): written once a session, beside its first notes.

``write_listing(context, package, notes_key, record)`` runs right after ``write_notes`` wrote a shard's notes: the
package's files at the commit (``listing.list_package`` on the checkout) as ``listing.json`` in the notes' own folder
(``<package>/attempt-<n>/``), through the tools' create-only ``record``, so the task records it like any output and the
run's end reads it only because the task recorded it (runtime/understand_end.py). Once per package and attempt: a
listing the task recorded already (this session's, or a crashed one's restored with its checkpoint) is not written
again. Best effort: a listing that cannot be made or written leaves the notes as they are (the run's end then checks
no kept citation of that package, as before 8.00.00), and the task's progress says so. The model never sees it.
"""
from __future__ import annotations

from engineering.runtime.harness.coordinator import Built, Record
from engineering.runtime.listing import LISTING_FILE, list_package, listing_body


def listing_key(notes_key: str) -> str:
    """The listing's key: ``LISTING_FILE`` in the folder of the shard's notes key."""
    return f'{notes_key.rsplit("/", 1)[0]}/{LISTING_FILE}'


def write_listing(context: Built, package: str, notes_key: str, record: Record) -> None:
    """The package's listing, once (the module's doc); never raises."""
    key = listing_key(notes_key)
    if key in context.result_keys:
        return
    try:
        record(key, listing_body(list_package(context.workspace.root, package or '.')), "the package's listing")
    except Exception as error:  # noqa: BLE001 - the notes stand without it; the run's end then checks no citation
        context.progress(f'no listing of the package written ({type(error).__name__})')
