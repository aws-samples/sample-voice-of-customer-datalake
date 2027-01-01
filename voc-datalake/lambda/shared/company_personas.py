"""The company persona library: a reserved persona container (docs/project-workspace.md → Company personas).

Company personas reuse the project persona machinery (generation, import, avatars, job rows,
counts) under ONE reserved container id, ``COMPANY_PERSONAS_CONTAINER``, in each scope: the
deployment's personas are ``PROJECT#company_personas`` / ``PERSONA#{id}`` rows, a workspace's
``WS#{ws}#PROJECT#company_personas`` (behind the projects seam since 3h-S3c part 4,
shared/project_keys.py); jobs live in voc-jobs under the same partition, and avatar objects (under
``avatars/``, a workspace's under ``ws/{ws}/avatars/``) are stamped with the container as their
owner.

The container is NOT a project. Its META row has no ``gsi1pk``, so no project list ever shows
it, and the projects API refuses the id on every ``/projects/{id}/...`` route, for admins too
(``projects_handler._project_access_for``). It is reached only through ``/company-personas``
(``shared.company_personas_routes``), where every write is the library's admin's: the
deployment's ``admins`` on its library, only the workspace's admin role on a workspace's
(``require_library_admin``).
"""
from __future__ import annotations

from collections.abc import Collection, Mapping
from typing import Any, Final

from botocore.exceptions import ClientError

from shared.aws import is_conditional_check_failure
from shared.dynamo_values import dict_entries
from shared.feedback_sampling import INPUT_FEEDBACK_IDS_FIELD
from shared.ingest_tables import table_view
from shared.logging import logger
from shared.persona_evidence import EVIDENCE_FEEDBACK_IDS_FIELD, listed_ids
from shared.persona_grounding import EVIDENCE_UPDATES_FIELD
from shared.project_access import VISIBILITY_PRIVATE
from shared.project_tables import iter_project_rows
from shared.project_writes import project_meta_key
from shared.timestamps import now_iso
from shared.ws_repo import WorkspaceScope

COMPANY_PERSONAS_CONTAINER: Final = 'company_personas'
CONTAINER_KIND: Final = 'company_personas'
CONTAINER_NAME: Final = 'Company personas'
#: Never a Cognito sub (a UUID) and synthetic-looking, so it can never match a caller.
CONTAINER_OWNER: Final = 'system:company'


def is_company_container(project_id: object) -> bool:
    """True for the reserved container id (refused wherever a project id is expected)."""
    return project_id == COMPANY_PERSONAS_CONTAINER


def ensure_company_personas_meta(table: Any, *, workspace: WorkspaceScope | None) -> None:
    """Create the container's META row on the first company write; a no-op afterwards.

    Conditional (``attribute_not_exists``), so two first writes racing each other both
    succeed and the row is written once. The persona-save writable check and
    ``store_persona_count`` need the row to exist. ``workspace``: the workspace's own
    library (None, the deployment's; a workspace's own in a workspace, 3h-S3c part 4).
    """
    now = now_iso()
    try:
        table_view(workspace, table).put_item(
            {
                **project_meta_key(COMPANY_PERSONAS_CONTAINER, workspace=workspace),
                'project_id': COMPANY_PERSONAS_CONTAINER,
                'kind': CONTAINER_KIND,
                'name': CONTAINER_NAME,
                'visibility': VISIBILITY_PRIVATE,
                'owner_sub': CONTAINER_OWNER,
                'persona_count': 0,
                'created_at': now,
                'updated_at': now,
            },
            ConditionExpression='attribute_not_exists(pk)',
        )
    except ClientError as error:
        if not is_conditional_check_failure(error):
            raise
        return
    logger.info('[COMPANY_PERSONAS] Created the company persona library container')


def _created_at(item: dict) -> str:
    return str(item.get('created_at') or '')


def company_persona_items(table: Any, *, workspace: WorkspaceScope | None) -> list[dict]:
    """Every company persona row, newest ``created_at`` first (the workspace's library when given)."""
    rows = list(iter_project_rows(table, COMPANY_PERSONAS_CONTAINER, workspace=workspace, sort_prefix='PERSONA#'))
    return sorted(rows, key=_created_at, reverse=True)


def without_copier(provenance: dict) -> dict:
    """``copied_from`` without ``copied_by`` (a user id), for readers other than admins."""
    return {key: value for key, value in provenance.items() if key != 'copied_by'}


#: The corpus: every review the generation read (at most 500 ids). A reader whose category or source access is
#: limited gets none of it: checking each id would cost one read per id on every list.
CORPUS_FIELD: Final = INPUT_FEEDBACK_IDS_FIELD
#: The shown id lists a reader gets filtered to the reviews they may open (each at most a few dozen ids).
SHOWN_ID_FIELDS: Final = ('source_feedback_ids', EVIDENCE_FEEDBACK_IDS_FIELD)
QUOTES_FIELD: Final = 'quotes'


def quote_source(quote: Mapping[str, Any]) -> str:
    """The review a persona quote names (``source_feedback_id``), or '' when it names none."""
    source = quote.get('source_feedback_id')
    return source if isinstance(source, str) and source else ''


def shown_evidence_ids(persona: Mapping[str, Any]) -> set[str]:
    """Every review id a library persona shows (not its corpus): its cited and sample ids, its quotes' sources and its
    evidence refreshes' ids."""
    named = {one for field in SHOWN_ID_FIELDS for one in listed_ids(persona.get(field))}
    named |= {quote_source(quote) for quote in dict_entries(persona.get(QUOTES_FIELD))} - {''}
    for update in dict_entries(persona.get(EVIDENCE_UPDATES_FIELD)):
        named |= set(listed_ids(update.get('feedback_ids')))
    return named


def names_evidence(persona: Mapping[str, Any]) -> bool:
    """Whether a library persona names any review by id (its corpus included): only then is a reader's access read."""
    return bool(listed_ids(persona.get(CORPUS_FIELD))) or bool(shown_evidence_ids(persona))


def without_hidden_evidence(persona: Mapping[str, Any], visible: Collection[str]) -> dict:
    """``persona`` as a reader with limited access sees it (G29): the archetype whole, its id lists held to the reviews
    in ``visible``, a quote whose source review is not visible left out (it is that review's words), each evidence
    refresh's ids held to ``visible``, and no corpus."""
    shown = {key: value for key, value in persona.items() if key != CORPUS_FIELD}
    for field in SHOWN_ID_FIELDS:
        if field in shown:
            shown[field] = [one for one in listed_ids(shown[field]) if one in visible]
    if QUOTES_FIELD in shown:
        quoted = {'', *visible}
        shown[QUOTES_FIELD] = [quote for quote in dict_entries(shown[QUOTES_FIELD]) if quote_source(quote) in quoted]
    if EVIDENCE_UPDATES_FIELD in shown:
        shown[EVIDENCE_UPDATES_FIELD] = [
            {**update, 'feedback_ids': [one for one in listed_ids(update.get('feedback_ids')) if one in visible]}
            for update in dict_entries(shown[EVIDENCE_UPDATES_FIELD])]
    return shown


def persona_summary(persona: dict) -> dict:
    """``{persona_id, name, tagline, avatar_url, copied_from?}`` of an (already signed) persona."""
    summary = {
        'persona_id': persona.get('persona_id'),
        'name': persona.get('name') or '',
        'tagline': persona.get('tagline') or '',
        'avatar_url': persona.get('avatar_url') or None,
    }
    if isinstance(persona.get('copied_from'), dict):
        summary['copied_from'] = without_copier(persona['copied_from'])
    return summary
