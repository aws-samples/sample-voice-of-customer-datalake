"""Every document edit is a new version; earlier versions stay retrievable (QA s3 F4).

An edit used to overwrite the stored content in place — from the in-page editor
and from the assistant's ``update_document`` alike — so the previous text was gone
and nothing listed what a document had been. Two kinds of document, one rule:

* **Managed** (PRD, PR/FAQ; prototypes are revised through their own workflow):
  an edit allocates the next version of the document's series through
  ``persist_versioned_document`` — exactly what regeneration does — so it is a new
  row titled ``Base (vN+1)`` and every earlier version is still a row of its own.
  The allocation id is ``edit:{source_id}:{edit_id}``, so a retried request
  replays the version it already made instead of making another.
* **Unmanaged** (research, custom): there is no series, so the document keeps its
  id and the content it replaces is first saved as a revision row,
  ``REVISION#{document_id}#{n:06d}``, in the project's version partition (swept
  with the project). The snapshot and the update are one transaction, conditioned
  on the revision the caller read, so two concurrent edits cannot both win.

Restoring is an edit whose new content is the old version's: it never rewrites
history, it adds to it. An edit that changes nothing saves nothing.

A person's save or restore of a PR/FAQ or PRD copies the methodology block but not
its quotation counts (``methodology.quotes``, 8.00.00, Q3): they described the text
the quotation check saw, against reviews no version stores, so they cannot be
counted again for the person's text, which is never marked (shared/document_quotes.py
``without_quote_counts``). An autonomous writer's save (an MCP client, a plan step, an agent) is checked and counted
instead (shared/document_save_checks.py, 8.00.00, Q4): the route passes its ``quote_counts``.

Every save and restore keeps its text's citations to its lineage (8.00.00, Q4; shared/citation_lineage.py): the
route passes the ``lineage`` its check grew (a citation the writer added of a review they may see), and a restore
checks the text it brings back the same way, so an erasure of a review the text cites always reaches the new version.

**No clobbering across tabs.** The transaction above only stops two edits racing
inside one request; a second tab that loaded the document earlier used to save
straight over the first tab's edit (it became a version, but silently). An edit may
carry ``expected_revision`` — the revision it loaded (unmanaged: ``revision``, unset
= 1; managed: the ``version`` of the series head it edited) — and is refused with a
409 when the document moved on since. Absent, there is no check: the assistant's
``update_document`` and MCP's ``documents_update`` send none, exactly as before.

**Per workspace** (since 7.27.00, docs/multi-workspace.md, the project plan 3b; the routes pass the request's):
every operation takes ``workspace``. Without one the requests are exactly the deployment's; in one, the series is
read from the workspace's project partition and the revisions from its version partition (shared/project_keys.py),
through the workspace layer, and a document row of another scope is refused before DynamoDB.
"""
from __future__ import annotations

import hashlib
import re
from collections.abc import Callable, Mapping, Sequence
from decimal import Decimal
from typing import Any, Final

from botocore.exceptions import ClientError

from shared import artifact_ai_mode
from shared.briefing_store import ERASED_FIELD
from shared.citation_lineage import lineage_of, stored_lineage
from shared.document_quotes import QuoteCounts, with_quote_counts, without_quote_counts
from shared.document_versions import (
    STALE_SERIES_MESSAGE,
    managed_document_type,
    normalize_document_versions,
    normalized_base_title,
    persist_versioned_document,
    series_head_version,
    split_versioned_title,
)
from shared.exceptions import ConflictError, NotFoundError, ValidationError
from shared.feedback_sampling import INPUT_FEEDBACK_IDS_FIELD, input_feedback_fields
from shared.model_config import model_label
from shared.project_keys import document_revision_key, document_revisions_prefix, version_partition_key
from shared.project_tables import delete_version_rows, iter_project_rows
from shared.project_writes import NEW_ROW_CONDITION, projects_table_name, transact_project_writes
from shared.row_ids import OPAQUE_ID_RE
from shared.scoped_query import SortRange, query_partition
from shared.workspace_config import get_scoped_item
from shared.ws_repo import WorkspaceScope

# The versions a list shows, newest first. A document edited more often keeps
# every version; the list is the recent history, not an archive browser.
VERSION_LIST_LIMIT = 25
UNMANAGED_VERSION_RE = re.compile(r'^r([1-9]\d{0,5})\Z')

EDIT_KIND_EDIT = 'edit'
EDIT_KIND_RESTORE = 'restore'
# "Revise from comments" applied for an AI-driven person (shared/document_revision.py), or a
# person's save of its proposal once the pass is checked (verify_saved_proposal).
EDIT_KIND_REVISE = 'revise'
# One wording for both kinds of document (the managed series check lives in document_versions).
STALE_DOCUMENT_MESSAGE = STALE_SERIES_MESSAGE

# Fields of a stored managed document that describe THAT row, never a version
# derived from it; everything else (sources, lineage, feedback counts) carries.
# (content, timestamps, edit_kind and edited_from_id are always set afresh.)
_ROW_IDENTITY_FIELDS = frozenset({
    'pk', 'sk', 'document_id', 'title', 'base_title', 'version', 'version_allocation_id',
    'restored_from_id', 'restored_from_version', 'edited_by', 'revise_job_id', 'llm_metadata',
})


def content_edit_id(content: str) -> str:
    """A save's idempotency key when it names none: a digest of the text it sent (an ``edit_id``'s shape)."""
    return hashlib.sha256(content.encode()).hexdigest()[:32]


def validated_edit_id(raw: object, content: str) -> str:
    """The caller's idempotency key for one save, or a digest of the content.

    The SPA sends a fresh id per save, so the same text saved twice on purpose is
    two versions while a retried request is one. Without one, the content stands in
    (the route passes the digest of the text as sent, ``content_edit_id``, before its checks change it).
    """
    if raw is None:
        return content_edit_id(content)
    if not isinstance(raw, str) or not OPAQUE_ID_RE.fullmatch(raw):
        raise ValidationError('edit_id must be 1-64 letters, digits, "-" or "_"')
    return raw


def validated_revise_job_id(raw: object) -> str | None:
    """A save's ``revise_job_id`` (None when absent): an opaque id, checked against the job by the caller."""
    if raw is None:
        return None
    if not isinstance(raw, str) or not OPAQUE_ID_RE.fullmatch(raw):
        raise ValidationError('revise_job_id must be the job id of a Revise from comments pass')
    return raw


def validated_expected_revision(raw: object) -> int | None:
    """The revision the caller loaded, or None (no stale-save check)."""
    if raw is None:
        return None
    if isinstance(raw, bool) or not isinstance(raw, int) or raw < 1:
        raise ValidationError('expected_revision must be the revision you loaded (a whole number ≥ 1)')
    return raw


def _version_source(document: Mapping[str, Any], lineage: Sequence[str] | None,
                    quote_counts: QuoteCounts | None) -> dict:
    """The row a save's new version is made from: ``document`` with its quotation counts replaced by ``quote_counts``
    (an autonomous save's, on a block that holds one) or dropped (a person's, Q3), and its lineage by ``lineage``
    (the save's grown list; None keeps it)."""
    source = without_quote_counts(document)
    block = source.get('methodology')
    if quote_counts is not None and isinstance(block, Mapping) and block:
        source['methodology'] = with_quote_counts(block, quote_counts)
    if lineage is not None:
        source.update(input_feedback_fields(lineage))
    return source


def _content_of(body: dict, document: dict) -> str:
    if 'content' not in body:
        return str(document.get('content') or '')
    content = body['content']
    if not isinstance(content, str):
        raise ValidationError('content must be a string')
    return content


# ── Managed series ───────────────────────────────────────────────────────────

def series_base(document: dict) -> str:
    """The base title of a managed document's series (its versioned title without the ``(vN)``)."""
    base, _ = split_versioned_title(document.get('base_title') or document.get('title') or 'Untitled')
    return base


#: The mark every erasure's lineage pass sets on a row it changes (jobs/retention/lineage.py ``MARK_FIELD``, itself
#: shared/briefing_store.py's ``ERASED_FIELD``, the one spelling, imported from there; lineage.py is not imported: its
#: import graph would pull other tables' writes into the projects API's. LOCKSTEP:
#: api/test/test_document_save_erasure_race.py).
ERASED_MARK_FIELD: Final = ERASED_FIELD


def _unmarked_since(read: Mapping[str, Any]) -> tuple[str, dict[str, str], dict[str, Any]]:
    """(REVIEW-3 documents-01) The condition that ``read``'s row carries the erasure mark it was read with: every
    lineage pass of an erasure that changes a row sets its ``erased_evidence`` anew (jobs/retention/lineage.py
    ``mark_artifact``, a new time each), and changes neither its ``revision`` nor a managed series' counter, so a save
    made from the row read before the pass would write the erased id, citation or quote back."""
    names = {'#erased_mark': ERASED_MARK_FIELD}
    if ERASED_MARK_FIELD not in read:
        return 'attribute_not_exists(#erased_mark)', names, {}
    return '#erased_mark = :erased_mark', names, {':erased_mark': read[ERASED_MARK_FIELD]}


def _unmarked_check(table: Any, read: Mapping[str, Any]) -> dict[str, Any]:
    """A ``ConditionCheck`` (boto3's client shape) that the row ``read`` is still there, unmarked since it was read."""
    condition, names, values = _unmarked_since(read)
    return {'TableName': projects_table_name(table), 'Key': {'pk': read['pk'], 'sk': read['sk']},
            'ConditionExpression': f'attribute_exists(pk) AND {condition}', 'ExpressionAttributeNames': names,
            **({'ExpressionAttributeValues': values} if values else {})}


def _new_managed_version(table: Any, project_id: str, document_type: str, source: dict, content: str, *,
                         allocation_id: str, now: str, provenance: dict[str, Any], workspace: WorkspaceScope | None,
                         read: Mapping[str, Any], expected_last_version: int | None = None) -> dict:
    """The next version of the series, made from ``source`` (the row ``read``, as the save sees it), in one transaction
    that also checks ``read`` unmarked by an erasure since (``_unmarked_check``: 409 otherwise)."""
    fields = {key: value for key, value in source.items() if key not in _ROW_IDENTITY_FIELDS}
    fields.update({'content': content, 'created_at': now, 'updated_at': now, **provenance})
    return persist_versioned_document(table, project_id, document_type, series_base(source), allocation_id, fields,
                                      expected_last_version=expected_last_version, workspace=workspace,
                                      checks=[_unmarked_check(table, read)])


def _series_documents(table: Any, project_id: str, document: dict, document_type: str, *,
                      workspace: WorkspaceScope | None) -> list[dict]:
    """Every version of ``document``'s series, newest first (full rows, content included).

    ``normalize_document_versions`` gives every managed row a ``base_title`` and an
    int ``version`` and leaves every other row alone, which the type filter drops.
    """
    series = normalized_base_title(series_base(document), document_type)
    rows = list(iter_project_rows(table, project_id, workspace=workspace, ConsistentRead=True))
    versions = [
        row for row in normalize_document_versions(rows)
        if managed_document_type(row) == document_type
        and normalized_base_title(row['base_title'], document_type) == series
    ]
    versions.sort(key=lambda row: row['version'], reverse=True)
    return versions


def series_versions(table: Any, project_id: str, document: dict, *,
                    workspace: WorkspaceScope | None) -> list[dict]:
    """Every version of a managed ``document``'s series, newest first ([] for an unmanaged one).

    ``document`` needs only ``document_type`` (or a typed ``sk``) and ``base_title`` / ``title``;
    the document review routes (shared/document_review_routes.py) read a series by its link.
    ``workspace``: the project's scope (its own partition only).
    """
    document_type = managed_document_type(document)
    return [] if document_type is None else _series_documents(table, project_id, document, document_type,
                                                              workspace=workspace)


def _managed_version_view(row: dict, *, current: bool) -> dict:
    return {
        'version_id': row.get('document_id'), 'document_id': row.get('document_id'),
        'version': row['version'], 'title': row.get('title'),
        'content': row.get('content') or '', 'created_at': row.get('created_at'), 'current': current,
        'edit_kind': row.get('edit_kind'), 'restored_from_version': row.get('restored_from_version'),
        'llm_metadata': _llm_metadata_view(row.get('llm_metadata')),
    }


def _llm_metadata_view(stored: object) -> dict | None:
    """A revised version's ``llm_metadata`` (``{model, prompt_version}``) plus the model's display label
    (``model_label``: the allowlist's, None for a model no longer on it); None for a version no AI wrote."""
    if not isinstance(stored, Mapping) or not isinstance(stored.get('model'), str):
        return None
    return {'model': stored['model'], 'prompt_version': stored.get('prompt_version'),
            'model_label': model_label(stored['model'])}


# ── Unmanaged revisions ──────────────────────────────────────────────────────

def _revision_of(document: dict) -> int:
    """The stored revision number; DynamoDB hands numbers back as Decimal. Unset, or not a whole number ≥ 1, is 1."""
    revision = document.get('revision')
    if not isinstance(revision, int | Decimal):
        return 1
    return max(int(revision), 1) if revision == int(revision) else 1


def _replace_unmanaged(table: Any, project_id: str, document: dict, *, content: str, title: str,
                       now: str, provenance: dict[str, Any], workspace: WorkspaceScope | None,
                       lineage: Sequence[str] | None = None) -> dict:
    """Snapshot the current content as its revision, then write the new one (one transaction). ``lineage``: the
    row's grown ``input_feedback_ids`` (None keeps them; the row keeps one list for every revision, which only
    grows)."""
    document_id = str(document['document_id'])
    observed = _revision_of(document)
    snapshot = {
        **document_revision_key(project_id, document_id, observed, workspace=workspace), 'document_id': document_id,
        'revision': observed,
        'title': document.get('title') or '', 'content': document.get('content') or '',
        'saved_at': document.get('updated_at') or document.get('created_at'), 'replaced_at': now,
        'edit_kind': document.get('edit_kind'), 'restored_from_version': document.get('restored_from_version'),
    }
    sets = {'#content': ('content', content), '#title': ('title', title), '#updated': ('updated_at', now),
            '#revision': ('revision', observed + 1),
            '#kind': ('edit_kind', provenance['edit_kind']),
            '#restored': ('restored_from_version', provenance.get('restored_from_version'))}
    grown = input_feedback_fields(lineage) if lineage is not None else {}
    if grown:
        sets['#lineage'] = (INPUT_FEEDBACK_IDS_FIELD, grown[INPUT_FEEDBACK_IDS_FIELD])
    revision_condition = '#revision = :observed' if 'revision' in document else 'attribute_not_exists(#revision)'
    # (REVIEW-3 documents-01) and unmarked by an erasure since the read: its lineage pass changes no revision
    unmarked, mark_names, mark_values = _unmarked_since(document)
    values = {f':v{n}': value for n, (_, value) in enumerate(sets.values())}
    table_name = projects_table_name(table)
    try:
        transact_project_writes(table, [
            {'Put': {'TableName': table_name, 'Item': snapshot,
                     'ConditionExpression': NEW_ROW_CONDITION}},
            {'Update': {
                'TableName': table_name, 'Key': {'pk': document['pk'], 'sk': document['sk']},
                'UpdateExpression': 'SET ' + ', '.join(f'{name} = :v{n}' for n, name in enumerate(sets)),
                'ConditionExpression': (f'attribute_exists(pk) AND document_id = :document_id AND {revision_condition} '
                                        f'AND {unmarked}'),
                'ExpressionAttributeNames': {**{name: attribute for name, (attribute, _) in sets.items()},
                                             **mark_names},
                'ExpressionAttributeValues': {**values, ':document_id': document_id, **mark_values,
                                              **({':observed': observed} if 'revision' in document else {})},
            }},
        ], workspace=workspace)
    except ClientError as error:
        if error.response.get('Error', {}).get('Code') == 'TransactionCanceledException':
            raise ConflictError(STALE_DOCUMENT_MESSAGE) from error
        raise
    return {**document, 'content': content, 'title': title, 'updated_at': now, 'revision': observed + 1,
            **provenance, **grown}


def _revision_rows(table: Any, project_id: str, document_id: str, limit: int, *,
                   workspace: WorkspaceScope | None) -> list[dict]:
    """The newest ``limit`` saved revisions of an unmanaged document: one page of its version partition."""
    page = query_partition(workspace, table, 'pk', version_partition_key(project_id, workspace=workspace),
                           sort=SortRange('sk', 'begins_with', document_revisions_prefix(document_id)),
                           ScanIndexForward=False, Limit=limit, ConsistentRead=True)
    return list(page.get('Items', []))


def _unmanaged_version_view(row: dict, revision: int, *, current: bool, created_at: object) -> dict:
    return {
        'version_id': f'r{revision}', 'document_id': row.get('document_id'), 'version': revision,
        'title': row.get('title'), 'content': row.get('content') or '', 'created_at': created_at,
        'current': current, 'edit_kind': row.get('edit_kind'),
        'restored_from_version': row.get('restored_from_version'),
    }


# ── Public operations ────────────────────────────────────────────────────────

def saves_nothing(document: Mapping[str, Any], body: dict, title: str | None = None) -> bool:
    """``body`` (with ``title``, as for ``edit_document``) leaves the content and the title as stored:
    ``edit_document``'s no-op, which a caller's own checks of the save run after."""
    content = _content_of(body, dict(document))
    new_title = title if title is not None else str(document.get('title') or '')
    return content == (document.get('content') or '') and new_title == (document.get('title') or '')


def edit_document(table: Any, project_id: str, document: dict, body: dict, *, now: str,
                  title: str | None = None, revise: Mapping[str, Any] | None = None,
                  workspace: WorkspaceScope | None, lineage: Sequence[str] | None = None,
                  quote_counts: QuoteCounts | None = None) -> dict:
    """Apply an edit as a new version. ``title`` is the new title of an UNMANAGED document.

    ``body['expected_revision']`` (optional) is the revision the caller loaded; a
    document that moved on since is a ConflictError (409), never a silent overwrite.
    Checked after the no-change return: an edit that saves nothing clobbers nothing.
    ``workspace``: the project's scope (``document`` is a row of it).

    ``revise`` (``{edited_by, revise_job_id, llm_metadata?}``, verified by the caller first:
    ``shared.document_revision.verify_saved_proposal``) is a person saving the "Revise from
    comments" proposal they accepted: a PR/FAQ / PRD only, recorded like the applied pass
    (``edit_kind`` ``revise``, ``edited_by`` the person's ``{sub, kind}``) plus the pass's job id and,
    when its result names them, the pass's model and prompt version (``llm_metadata``).

    ``lineage`` and ``quote_counts`` (8.00.00, Q4): what the route's check of the saved text found
    (shared/document_save_checks.py ``checked_save``): the grown ``input_feedback_ids`` (None: unchanged) and, for an
    autonomous writer's PR/FAQ or PRD, its quotations' counts (None: a person's save, whose counts are dropped).
    """
    expected = validated_expected_revision(body.get('expected_revision'))
    if revise is not None:
        _revised_type(document)
    content = _content_of(body, document)
    new_title = title if title is not None else str(document.get('title') or '')
    if saves_nothing(document, body, title):
        return {'success': True, 'unchanged': True, 'document': document}
    provenance: dict[str, Any] = {'edit_kind': EDIT_KIND_EDIT}
    if revise is not None:
        provenance = {'edit_kind': EDIT_KIND_REVISE, 'edited_by': dict(revise['edited_by']),
                      'revise_job_id': str(revise['revise_job_id'])}
        if isinstance(revise.get('llm_metadata'), Mapping):
            provenance['llm_metadata'] = dict(revise['llm_metadata'])
        # Its starter's way of working, never the revised version's (8.00.00, shared/artifact_ai_mode.py).
        provenance.update(artifact_ai_mode.revision_fields(revise.get(artifact_ai_mode.FIELD)))
        document = artifact_ai_mode.without_mode(document)
    document_type = managed_document_type(document)
    if document_type is not None:
        allocation_id = f"edit:{document['document_id']}:{validated_edit_id(body.get('edit_id'), content)}"
        # A person's save: no quotation counts carried (8.00.00, Q3; shared/document_quotes.py); an autonomous
        # writer's: its own (Q4).
        item = _new_managed_version(table, project_id, document_type, _version_source(document, lineage, quote_counts),
                                    content,
                                    allocation_id=allocation_id, now=now,
                                    provenance={**provenance, 'edited_from_id': document['document_id']},
                                    expected_last_version=expected, workspace=workspace, read=document)
        return {'success': True, 'document': item}
    # Validated for one contract across both kinds; an unmanaged edit is idempotent by
    # content already (a replayed save finds the text unchanged and saves nothing).
    validated_edit_id(body.get('edit_id'), content)
    # The transaction in _replace_unmanaged is conditioned on this same revision, so a
    # save landing between this read and that write is refused too.
    if expected is not None and expected != _revision_of(document):
        raise ConflictError(STALE_DOCUMENT_MESSAGE)
    item = _replace_unmanaged(table, project_id, document, content=content, title=new_title, now=now,
                              provenance=provenance, workspace=workspace, lineage=lineage)
    return {'success': True, 'document': item}


def list_document_versions(table: Any, project_id: str, document: dict, *,
                           workspace: WorkspaceScope | None) -> dict:
    """The document's versions, newest first, each with its content (``workspace``'s project when given: its
    series, or the revisions in its version partition)."""
    document_type = managed_document_type(document)
    if document_type is not None:
        series = _series_documents(table, project_id, document, document_type,
                                   workspace=workspace)[:VERSION_LIST_LIMIT]
        versions = [_managed_version_view(row, current=index == 0) for index, row in enumerate(series)]
        return {'managed': True, 'versions': versions}
    current = _revision_of(document)
    versions = [_unmanaged_version_view(document, current, current=True,
                                        created_at=document.get('updated_at') or document.get('created_at'))]
    for row in _revision_rows(table, project_id, str(document['document_id']), VERSION_LIST_LIMIT - 1,
                              workspace=workspace):
        versions.append(_unmanaged_version_view(row, _revision_of(row), current=False, created_at=row.get('saved_at')))
    return {'managed': False, 'versions': versions}


def restore_document_version(table: Any, project_id: str, document: dict, version_id: str, body: dict, *,
                             now: str, workspace: WorkspaceScope | None,
                             visible: Callable[[Sequence[str]], list[str]] | None = None) -> dict:
    """A NEW version carrying ``version_id``'s content (history is added to, never rewritten), in ``workspace``'s
    project when given. Its citations are kept to its lineage (8.00.00, Q4; ``_restored_lineage``): ``visible``, the
    restorer's read of the review ids they may see (None: nothing is read, so only a known citation is kept)."""
    document_type = managed_document_type(document)
    if document_type == 'prototype':
        # The restore route sends a prototype to shared/prototype_versions.restore_prototype_version first
        # (its HTML is in S3, not in content); this guards any other caller.
        raise ValidationError('Prototypes are restored through the prototype restore (Back to vN)')
    if document_type is not None:
        return _restore_managed(table, project_id, document_type, document, version_id, body, now=now,
                                workspace=workspace, visible=visible)
    return _restore_unmanaged(table, project_id, document, version_id, now=now, workspace=workspace, visible=visible)


def _restored_lineage(head: Mapping[str, Any], earlier: Mapping[str, Any], content: str,
                      visible: Callable[[Sequence[str]], list[str]] | None) -> tuple[str, list[str] | None]:
    """The restored text and the new version's lineage (None: the head's, unchanged): a citation of a review the
    head or the restored version lists stays and joins the list, any other only when the restorer may see it."""
    lineage = lineage_of(content, stored_lineage(head), known=stored_lineage(earlier), visible=visible)
    return lineage.content, lineage.ids if lineage.added else None


def restore_rows(table: Any, project_id: str, document: dict, version_id: str, *,
                 workspace: WorkspaceScope | None) -> tuple[dict, dict]:
    """``(the version to restore, the series head)`` of a managed ``document``'s series; 404 when
    ``version_id`` is not a version of it (a prose restore here, a prototype's in shared/prototype_versions.py).
    ``workspace``: the project's scope (its own partition only)."""
    series = series_versions(table, project_id, document, workspace=workspace)
    source = next((row for row in series if row.get('document_id') == version_id), None)
    if source is None:
        raise NotFoundError('Version not found')
    return source, series[0]


def _restore_managed(table: Any, project_id: str, document_type: str, document: dict, version_id: str,
                     body: dict, *, now: str, workspace: WorkspaceScope | None,
                     visible: Callable[[Sequence[str]], list[str]] | None = None) -> dict:
    source, latest = restore_rows(table, project_id, document, version_id, workspace=workspace)
    content = str(source.get('content') or '')
    if content == (latest.get('content') or ''):
        return {'success': True, 'unchanged': True, 'document': latest}
    content, lineage = _restored_lineage(latest, source, content, visible)
    allocation_id = f"restore:{version_id}:{validated_edit_id(body.get('edit_id'), content)}"
    # A restore drops the head's quotation counts, as a save does (8.00.00, Q3).
    item = _new_managed_version(table, project_id, document_type, _version_source(latest, lineage, None), content,
                                allocation_id=allocation_id, now=now,
                                provenance={'edit_kind': EDIT_KIND_RESTORE, 'edited_from_id': latest['document_id'],
                                            'restored_from_id': version_id,
                                            'restored_from_version': source['version']},
                                workspace=workspace, read=latest)
    return {'success': True, 'document': item}


def _revised_type(document: dict) -> str:
    document_type = managed_document_type(document)
    if document_type is None or document_type == 'prototype':
        raise ValidationError('Only a PR/FAQ or PRD is revised from comments')
    return document_type


def _revise_allocation_id(document: dict, revise_id: str) -> str:
    return f"revise:{document['document_id']}:{revise_id}"


def require_series_head(table: Any, project_id: str, document: dict, *,
                        workspace: WorkspaceScope | None) -> None:
    """The stale-series ConflictError (409) when the PR/FAQ / PRD ``document`` is no longer its series' head:
    a version was saved since it was read. ``revise_document`` checks it again in its write. Read in ``workspace``
    when given (since 7.37.00), as its one caller, Revise from comments (shared/document_revision.py), passes it."""
    document_type = _revised_type(document)
    head = series_head_version(table, project_id, document_type, series_base(document), workspace=workspace)
    if head != int(document['version']):
        raise ConflictError(STALE_SERIES_MESSAGE)


def revise_document(table: Any, project_id: str, document: dict, content: str, *, revise_id: str, now: str,
                    actor: dict[str, str], llm_metadata: Mapping[str, str],
                    workspace: WorkspaceScope | None, requester_mode: object = None) -> dict:
    """The revised ``content`` of a PR/FAQ / PRD as the NEXT version of its series (never an overwrite).

    Conditioned on ``document`` still being the series head (409 otherwise: someone saved since the
    pass read it); ``revise_id`` is the version's allocation id (the write is idempotent). The row
    records who asked (``edited_by``: the starter's ``{sub, kind}``), ``edit_kind`` ``revise`` and
    what wrote it (``llm_metadata``: ``{model, prompt_version}``, shared.document_revision.pass_llm_metadata).
    Written in ``workspace`` when given (since 7.37.00), as ``require_series_head``; Revise from comments passes the
    request's workspace.
    """
    document_type = _revised_type(document)
    provenance = {'edit_kind': EDIT_KIND_REVISE, 'edited_from_id': document['document_id'], 'edited_by': dict(actor),
                  'llm_metadata': dict(llm_metadata), **artifact_ai_mode.revision_fields(requester_mode)}
    return _new_managed_version(table, project_id, document_type, artifact_ai_mode.without_mode(document), content,
                                allocation_id=_revise_allocation_id(document, revise_id), now=now,
                                provenance=provenance, expected_last_version=int(document['version']),
                                workspace=workspace, read=document)


def _restore_unmanaged(table: Any, project_id: str, document: dict, version_id: str, *, now: str,
                       workspace: WorkspaceScope | None,
                       visible: Callable[[Sequence[str]], list[str]] | None = None) -> dict:
    match = UNMANAGED_VERSION_RE.fullmatch(version_id)
    if match is None:
        raise NotFoundError('Version not found')
    revision = int(match.group(1))
    if revision == _revision_of(document):
        return {'success': True, 'unchanged': True, 'document': document}
    row = get_scoped_item(table, document_revision_key(project_id, str(document['document_id']), revision,
                                                       workspace=workspace), workspace, ConsistentRead=True)
    if not row:
        raise NotFoundError('Version not found')
    # (a revision row holds no list: the document's row keeps one for every revision)
    content, lineage = _restored_lineage(document, {}, str(row.get('content') or ''), visible)
    item = _replace_unmanaged(table, project_id, document, content=content,
                              title=str(row.get('title') or document.get('title') or ''), now=now,
                              provenance={'edit_kind': EDIT_KIND_RESTORE, 'restored_from_version': revision},
                              workspace=workspace, lineage=lineage)
    return {'success': True, 'document': item}


def delete_document_revisions(table: Any, project_id: str, document_id: str, *,
                              workspace: WorkspaceScope | None) -> None:
    """Remove an unmanaged document's saved revisions (its own rows only), in ``workspace``'s project when given.

    One delete per saved revision the paged Query reads, so the work is bounded by the rows it read. The
    deployment's go in batches (the table's ``batch_writer``), as before. A workspace's go through the layer's one
    batch delete (``WorkspaceTable.batch_delete``, the hard delete's too): every key checked to be the workspace's
    before anything is sent, so a refused key deletes nothing; none twice; BatchWriteItem requests of 25, their
    unprocessed items re-checked and retried a bounded number of times."""
    delete_version_rows(table, project_id, document_revisions_prefix(document_id), workspace=workspace)
