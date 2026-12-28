"""voc-retention: an erasure by email takes the address out of a project's product rows (8.00.00, G99; TENETS.md D5;
the projects walk's product parts, project_people.py).

A project's product documents' records (``PRODUCT_DOC#``: a file's ``filename``, a link's ``url``, ``final_url`` and
``title``), its product proposals (``PRODUCT_PROPOSAL#``: each field's ``value``, ``seen``, ``note`` and citations'
``quote``, each question, each source's name, the sources the extract left out) and its product context
(``PRODUCT_CONTEXT``: its text fields, shared/product_fields.py ``STRING_FIELDS``) are the team's words, and copies of
the sources'. An erasure by email keeps each row and takes the address out of its text (shared/erasure_redact.py: the
literal address, case-insensitive, becomes ``[removed]``; a name or the words around it stay; a product context field
is cut to its own length). Before 8.00.00 these rows were only listed for review.

The writes, for one row (``ProductTextEraser.erase``), the projects walk's rule (project_people.py "The writes"): its
change is worked out from the row as read (``PRODUCT_TEXT_ATTRIBUTES`` of its kind, each one ``redacted``); the
workspace's exports, which copy it, are closed (exports.py ``note_workspace``); a record of the attempt is put
(``AUDIT#tombstone#workspace_projects`` / ``…#deployment_projects``, ``kind`` ``product_<kind>``, the project and row
ids: never the address; ``action`` ``deidentifying``, then ``deidentified``, as every de-identification's,
so its time is ``started_at`` / ``deidentified_at``, never ``deleted_at``: the row stays); ONE UpdateItem sets every
changed attribute, conditioned on each being as read; on success
the outcome is put beside it (``#done``) and the row counts once (``product_texts_redacted``). A row that changed
meanwhile is read again, whole, at most ``MAX_TRIES`` times; past that the job fails (``RowKeptChanging``) and an
admin runs it again (every step is idempotent: a redacted row holds the address no more).

What is not changed: the uploaded files and their extracted text (objects under ``product_docs/``). A document whose
text holds the address is still listed in ``files_needing_review`` (project_people.py ``_product_doc``): a person
decides what to do with a file the team uploaded.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any, Final

from botocore.exceptions import ClientError

from jobs.retention import exports, workspaces
from jobs.retention.deidentify import MAX_TRIES, RowKeptChanging
from shared.aws import is_conditional_check_failure
from shared.erasure_redact import LiteralRedactor
from shared.ingest_tables import table_view
from shared.product_fields import STRING_FIELDS
from shared.project_walk import merged, query_page, sort_key
from shared.retention import PRODUCT_TEXT_COUNTER
from shared.scoped_query import SK_EQUALS
from shared.ws_repo import WORKSPACE_KEY_PREFIX, OutOfScopeError, WorkspaceScope

__all__ = ['PRODUCT_TEXT_ATTRIBUTES', 'PRODUCT_TEXT_UPDATE_ATTRIBUTES', 'ProductTextEraser']

#: The attributes of each product row kind whose text an erasure rewrites (the module docstring).
PRODUCT_TEXT_ATTRIBUTES: Final = {
    'product_doc': ('filename', 'url', 'final_url', 'title'),
    'proposal': ('fields', 'questions', 'sources', 'skipped_sources'),
    'context': tuple(STRING_FIELDS),
}
#: The attributes this module's UpdateItems name on voc-projects, with the key: lib/stacks/retention-worker.ts grants
#: them in a statement of their own (``PRODUCT_TEXT_UPDATE_ATTRIBUTES``), on the deployment's and one workspace id's
#: ``PROJECT#`` partitions only. A test holds the two lists equal.
PRODUCT_TEXT_UPDATE_ATTRIBUTES: Final = ('pk', 'sk', *dict.fromkeys(
    name for names in PRODUCT_TEXT_ATTRIBUTES.values() for name in names))
#: The attributes that are a file's name (a product document's), and the proposal lists whose entries name a source by
#: its file's name (``_SOURCE_NAME``): judged on the name's stem (shared/erasure_redact.py ``file_name``).
_FILE_NAMES: Final = frozenset({'filename'})
_SOURCE_LISTS: Final = frozenset({'sources', 'skipped_sources'})
_SOURCE_NAME: Final = 'name'

#: Records one step of a row's change: ``(scope, kind, sort key, action)`` (project_people.py ``_record``).
Record = Callable[[WorkspaceScope | None, str, str, str], None]


def _projection(kind: str) -> dict[str, Any]:
    names = PRODUCT_TEXT_ATTRIBUTES[kind]
    return {'ProjectionExpression': ', '.join(['#pk', '#sk', *(f'#t{n}' for n in range(len(names)))]),
            'ExpressionAttributeNames': {'#pk': 'pk', '#sk': 'sk', **{f'#t{n}': name for n, name in enumerate(names)}}}


class ProductTextEraser:
    """One erasure's rewrite of a project's product rows (the module docstring)."""

    def __init__(self, run: dict[str, Any], projects: Any, aggregates: Any, value: str, *, record: Record) -> None:
        self._run = run
        self._projects = projects
        self._aggregates = aggregates
        self._text = LiteralRedactor(value)
        self._record = record

    def holds(self, kind: str, row: Mapping[str, Any]) -> bool:
        """Whether any of the kind's attributes of ``row`` holds the address (a file's name judged as ``changes``
        judges it)."""
        return any(self._held(name, row.get(name)) for name in PRODUCT_TEXT_ATTRIBUTES[kind])

    def changes(self, kind: str, row: Mapping[str, Any]) -> dict[str, Any]:
        """Each attribute of the kind that holds the address, with it taken out (a context field cut to its length)."""
        found: dict[str, Any] = {}
        for name in PRODUCT_TEXT_ATTRIBUTES[kind]:
            limit = STRING_FIELDS.get(name) if kind == 'context' else None
            redacted = self._redacted(name, row.get(name), limit)
            if redacted is not None:
                found[name] = redacted
        return found

    def _held(self, name: str, value: object) -> bool:
        if name in _FILE_NAMES:
            return self._text.holds_file_name(value)
        if name in _SOURCE_LISTS and isinstance(value, list):
            return any(self._source_held(entry) for entry in value)
        return self._text.holds(value)

    def _source_held(self, entry: object) -> bool:
        if not isinstance(entry, Mapping):
            return self._text.holds(entry)
        return any(self._text.holds_file_name(item) if key == _SOURCE_NAME else self._text.holds(item)
                   for key, item in entry.items())

    def _redacted(self, name: str, value: object, limit: int | None) -> object | None:
        """One attribute with the address taken out, None when it holds none: a document's ``filename`` and each
        listed source's ``name`` are file names (``LiteralRedactor.file_name``: ``an@example.com.pdf`` is named by the
        address), every other value is free text."""
        if name in _FILE_NAMES:
            return self._text.file_name(value)
        if name in _SOURCE_LISTS and isinstance(value, list):
            if not any(self._source_held(entry) for entry in value):
                return None
            return [self._source_redacted(entry) for entry in value]
        return self._text.redacted(value, limit)

    def _source_redacted(self, entry: object) -> object:
        if not isinstance(entry, Mapping):
            redacted = self._text.redacted(entry)
            return entry if redacted is None else redacted
        kept: dict[str, Any] = {}
        for key, item in entry.items():
            redacted = self._text.file_name(item) if key == _SOURCE_NAME else self._text.redacted(item)
            kept[key] = item if redacted is None else redacted
        return kept

    def erase(self, scope: WorkspaceScope | None, row: Mapping[str, Any], kind: str, ref: str) -> bool:
        """Rewrite one product row (the module docstring, "The writes"); whether it was changed."""
        job = self._run.get('job_id') or self._run['run_id']
        record_kind = f'product_{kind}'
        record = f'{record_kind}#{ref}#{job}' if scope is None else f'{scope.ws}#{record_kind}#{ref}#{job}'
        key = {'pk': str(row['pk']), 'sk': str(row['sk'])}
        current: Mapping[str, Any] = row
        for _try in range(MAX_TRIES):
            found = self.changes(kind, current)
            if not found:
                return False
            if scope is not None:
                exports.note_workspace(self._run, scope, self._aggregates)
            self._record(scope, record_kind, record, 'deidentifying')
            if self._write(scope, current, found):
                self._record(scope, record_kind, f'{record}#done', 'deidentified')
                workspaces.count(self._run, PRODUCT_TEXT_COUNTER)
                return True
            rows, _ = query_page(table_view(scope, self._projects), key['pk'], None, ConsistentRead=True,
                                 **merged(sort_key(SK_EQUALS, {':sk': key['sk']}), _projection(kind)))
            if not rows:
                return False
            current = rows[0]
        if self.changes(kind, current):
            raise RowKeptChanging('A product row kept changing while an address was being erased from it')
        return False

    def _write(self, scope: WorkspaceScope | None, row: Mapping[str, Any], found: Mapping[str, Any]) -> bool:
        """One UpdateItem of the changed attributes, each conditioned on its value as read; False when the row changed
        meanwhile."""
        if scope is None and str(row['pk']).startswith(WORKSPACE_KEY_PREFIX):
            raise OutOfScopeError("the deployment's erasure writes no workspace's row")
        names = {f'#t{n}': name for n, name in enumerate(found)}
        values = {**{f':n{n}': found[name] for n, name in enumerate(found)},
                  **{f':o{n}': row[name] for n, name in enumerate(found)}}
        conditions = ['attribute_exists(pk)', *(f'#t{n} = :o{n}' for n in range(len(found)))]
        try:
            table_view(scope, self._projects).update_item(
                {'pk': row['pk'], 'sk': row['sk']},
                UpdateExpression='SET ' + ', '.join(f'#t{n} = :n{n}' for n in range(len(found))),
                ConditionExpression=' AND '.join(conditions), ExpressionAttributeNames=names,
                ExpressionAttributeValues=values)
        except ClientError as error:
            if is_conditional_check_failure(error):
                return False
            raise
        return True
