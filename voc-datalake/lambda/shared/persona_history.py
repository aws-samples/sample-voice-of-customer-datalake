"""Every persona edit keeps the persona as it was (TENETS.md D1, 8.00.00; docs/project-workspace.md "Personas").

``PUT /projects/{id}/personas/{persona_id}`` (and the company library's ``PUT /company-personas/{persona_id}``)
used to overwrite the persona in place. Now an edit that changes it first saves the persona it replaces as a revision
row, as an unmanaged document's edit does (shared/document_history.py):

    {version partition} / PERSONA_REVISION#{persona_id}#{revision:06d}
        persona_id, revision (the one it replaced), persona (the stored row's fields), saved_at, replaced_at

in the project's version partition (shared/project_keys.py ``persona_revision_key``), so it goes with the project's
delete, a workspace's export and its hard delete. The snapshot and the update are one transaction, conditioned on
the revision the edit read (``revision`` on the persona row, unset = 1), so two edits racing cannot both win: the
later one is a 409. An edit that changes nothing saves nothing.

What a snapshot leaves out: the row's keys and index keys, and each research note's ``author`` (free text a member
typed, which an erasure by email de-identifies on the persona itself, jobs/retention/project_people.py; a kept note
holds its text and date, never who wrote it). A persona's delete removes its revisions with it (``delete_revisions``).
"""
from __future__ import annotations

from collections.abc import Mapping
from decimal import Decimal
from typing import Any, Final

from botocore.exceptions import ClientError

from shared.exceptions import ConflictError, NotFoundError
from shared.project_keys import persona_revision_key, persona_revisions_prefix
from shared.project_tables import delete_version_rows
from shared.project_writes import NEW_ROW_CONDITION, projects_table_name, transact_project_writes
from shared.workspace_config import get_scoped_item
from shared.ws_repo import WorkspaceScope

__all__ = ['STALE_PERSONA_MESSAGE', 'delete_revisions', 'replace_persona', 'revision_of', 'snapshot_of']

STALE_PERSONA_MESSAGE: Final = 'This persona was changed by someone else. Reload it and save again.'
#: Attributes of a stored persona that are its row's, never its content.
_ROW_FIELDS: Final = frozenset({'pk', 'sk', 'gsi1pk', 'gsi1sk', 'gsi2pk', 'gsi2sk'})
_NOTES_FIELD: Final = 'research_notes'
_NOTE_AUTHOR: Final = 'author'


def revision_of(persona: Mapping[str, Any]) -> int:
    """The stored revision; unset, or not a whole number of at least 1, is 1."""
    revision = persona.get('revision')
    if isinstance(revision, bool) or not isinstance(revision, int | Decimal) or revision != int(revision):
        return 1
    return max(int(revision), 1)


def _without_authors(notes: object) -> object:
    if not isinstance(notes, list):
        return notes
    return [{k: v for k, v in note.items() if k != _NOTE_AUTHOR} if isinstance(note, Mapping) else note
            for note in notes]


def snapshot_of(project_id: str, persona_id: str, persona: Mapping[str, Any], *, now: str,
                workspace: WorkspaceScope | None) -> dict[str, Any]:
    """The revision row that keeps ``persona`` as stored before an edit at ``now``."""
    fields = {name: value for name, value in persona.items() if name not in _ROW_FIELDS}
    if _NOTES_FIELD in fields:
        fields[_NOTES_FIELD] = _without_authors(fields[_NOTES_FIELD])
    observed = revision_of(persona)
    return {**persona_revision_key(project_id, persona_id, observed, workspace=workspace), 'persona_id': persona_id,
            'revision': observed, 'persona': fields,
            'saved_at': persona.get('updated_at') or persona.get('created_at'), 'replaced_at': now}


def replace_persona(table: Any, project_id: str, persona_id: str, persona: Mapping[str, Any],
                    fields: Mapping[str, Any], *, now: str, workspace: WorkspaceScope | None) -> None:
    """Save ``persona`` (as read) as its revision and SET ``fields`` (with ``updated_at`` and the next ``revision``)
    on it, in one transaction conditioned on the revision read: a persona edited meanwhile is a ConflictError (409),
    one deleted meanwhile a NotFoundError (404)."""
    observed = revision_of(persona)
    sets = {**fields, 'updated_at': now, 'revision': observed + 1}
    names = {f'#f{index}': name for index, name in enumerate(sets)}
    values: dict[str, Any] = {f':f{index}': value for index, value in enumerate(sets.values())}
    if 'revision' in persona:
        values[':observed'] = persona['revision']
        revision_condition = '#revision = :observed'
    else:
        revision_condition = 'attribute_not_exists(#revision)'
    names['#revision'] = 'revision'
    table_name = projects_table_name(table)
    try:
        transact_project_writes(table, [
            {'Put': {'TableName': table_name,
                     'Item': snapshot_of(project_id, persona_id, persona, now=now, workspace=workspace),
                     'ConditionExpression': NEW_ROW_CONDITION}},
            {'Update': {
                'TableName': table_name, 'Key': {'pk': persona['pk'], 'sk': persona['sk']},
                'UpdateExpression': 'SET ' + ', '.join(f'#f{index} = :f{index}' for index in range(len(sets))),
                'ConditionExpression': f'attribute_exists(pk) AND attribute_exists(sk) AND {revision_condition}',
                'ExpressionAttributeNames': names, 'ExpressionAttributeValues': values,
            }},
        ], workspace=workspace)
    except ClientError as error:
        if error.response.get('Error', {}).get('Code') != 'TransactionCanceledException':
            raise
        if not get_scoped_item(table, {'pk': persona['pk'], 'sk': persona['sk']}, workspace, ConsistentRead=True):
            raise NotFoundError('Persona not found') from error
        raise ConflictError(STALE_PERSONA_MESSAGE) from error


def delete_revisions(table: Any, project_id: str, persona_id: str, *, workspace: WorkspaceScope | None) -> None:
    """Remove a persona's saved revisions (its own rows only), as a document's delete removes its revisions
    (shared/project_tables.py ``delete_version_rows``)."""
    delete_version_rows(table, project_id, persona_revisions_prefix(persona_id), workspace=workspace)
