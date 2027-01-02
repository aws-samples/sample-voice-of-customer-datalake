"""voc-retention: a persona job's result in voc-jobs loses the erased ids its personas list (8.00.00, G75; TENETS.md
D4, D5; lineage.py, which walks it).

A persona generation's job row (``PROJECT#{id}`` / ``JOB#{job}`` in voc-jobs, a workspace's ``WS#{ws}#PROJECT#{id}``;
shared/jobs.py ``update_job_status``) keeps, until its 7-day ``ttl``, the personas the job saved in ``result.personas``,
each with the id lists its persona row holds (``input_feedback_ids``, ``evidence_feedback_ids``,
``input_feature_request_ids``: lineage.py ``ID_FIELDS``). Both lineage passes, after a project's own partition, read its
jobs partition the same way, a filtered page at a time (the rows whose result lists personas, their keys and those
personas only), look the listed ids up as the persona rows' are (the caller's ``hits``), and rewrite ``result.personas``
without the erased ids, in one update conditioned on the personas read, so a job that changed meanwhile is left for
the next run; (8.00.00, Q7) their evidence refreshes and their quotes of an erased review too (lineage_personas.py).
Nothing else of the row changes and no mark is added: the job row is a cache of what the persona rows
hold, which the pass marks. Each rewritten row counts in ``job_results_filtered``.
"""
from __future__ import annotations

from collections.abc import Callable, Collection, Mapping, Sequence
from typing import Any, Final

from jobs.retention import lineage_personas, workspaces
from shared.aws import update_unless_condition_fails
from shared.company_personas import QUOTES_FIELD
from shared.dynamo_values import mapping_list
from shared.ingest_tables import table_view
from shared.persona_evidence import listed_ids
from shared.persona_grounding import EVIDENCE_UPDATES_FIELD, evidence_update_entries
from shared.project_keys import project_pk
from shared.project_walk import merged, query_page, sort_key
from shared.retention import JOB_RESULTS_COUNTER
from shared.scoped_query import SK_BEGINS
from shared.ws_repo import WorkspaceScope

#: voc-jobs in the worker's tables (handler.py ``_tables``, ``JOBS_TABLE``).
STORE_JOBS: Final = 'jobs'
#: The id lists a result's persona carries (lineage.py ``ID_FIELDS``, the persona rows' own).
ID_FIELDS: Final = lineage_personas.ID_FIELDS
#: The attributes a page reads and an update names, with the key (lib/stacks/retention-review-copies.ts
#: ``JOB_RESULT_ATTRIBUTES`` grants these; test_lineage_fields.py holds the two equal).
JOB_ATTRIBUTES: Final = ('pk', 'sk', 'result')
PAGE_SIZE: Final = 100
_JOB_PREFIX: Final = 'JOB#'
#: The result's personas, as an update names them (a page's read names the key too).
_PERSONAS_PATH: Final = {'#r': 'result', '#ps': 'personas'}
_READ: Final = {'ProjectionExpression': '#pk, #sk, #r.#ps',
                'ExpressionAttributeNames': {'#pk': 'pk', '#sk': 'sk', **_PERSONAS_PATH},
                'FilterExpression': 'attribute_exists(#r.#ps)'}
#: The caller's lookup: for each artifact of a page (``as_artifact``: a persona row's shape), the erased ids it lists.
Hits = Callable[[Sequence[Mapping[str, Any]]], list[Collection[str]]]


def personas_of(row: Mapping[str, Any]) -> list[Any] | None:
    """The personas a job row's result lists, as stored; None when it lists none."""
    result = row.get('result')
    personas = result.get('personas') if isinstance(result, Mapping) else None
    return personas if isinstance(personas, list) else None


def as_artifact(row: Mapping[str, Any]) -> dict[str, Any]:
    """The row seen as one artifact for the lookup: each id list its personas carry, joined, and (Q7) their evidence
    refreshes and quotes (lineage_personas.py)."""
    personas = [one for one in personas_of(row) or [] if isinstance(one, Mapping)]
    joined: dict[str, Any] = {field: [value for persona in personas for value in listed_ids(persona.get(field))]
                              for field in ID_FIELDS}
    joined[EVIDENCE_UPDATES_FIELD] = [entry for persona in personas for entry in evidence_update_entries(persona)]
    joined[QUOTES_FIELD] = [quote for persona in personas for quote in mapping_list(persona.get(QUOTES_FIELD))]
    return joined


def filtered(personas: Sequence[Any], erased: Collection[str]) -> tuple[list[Any], int]:
    """``personas`` with ``erased`` taken out of each persona's id lists, evidence refreshes and (Q7) quotes (every
    other field kept; lineage_personas.py ``persona_filtered``), and how many ids and quotes went."""
    kept: list[Any] = []
    removed = 0
    for persona in personas:
        if not isinstance(persona, Mapping):
            kept.append(persona)
            continue
        changed, ids, quotes = lineage_personas.persona_filtered(persona, erased)
        removed += ids + quotes
        kept.append(changed)
    return kept, removed


def page(jobs_table: Any, run: dict[str, Any], scope: WorkspaceScope | None, project_id: str,
         start: Mapping[str, Any] | None, hits: Hits) -> dict[str, Any] | None:
    """One filtered page of the project's jobs (the deployment's ``scope`` None, a workspace's through its layer), each
    row whose personas list an erased id rewritten; the key the next page starts from, None at the end."""
    view = table_view(scope, jobs_table)
    rows, following = query_page(view, project_pk(project_id, workspace=scope), start, Limit=PAGE_SIZE,
                                 ConsistentRead=True,
                                 **merged(sort_key(SK_BEGINS, {':sk': _JOB_PREFIX}), _READ))
    for row, erased in zip(rows, hits([as_artifact(row) for row in rows]), strict=True):
        personas = personas_of(row)
        if not erased or personas is None:
            continue
        kept, removed = filtered(personas, erased)
        if removed and update_unless_condition_fails(
                view, key={'pk': row['pk'], 'sk': row['sk']}, UpdateExpression='SET #r.#ps = :new',
                ConditionExpression='#r.#ps = :old', ExpressionAttributeNames=dict(_PERSONAS_PATH),
                ExpressionAttributeValues={':new': kept, ':old': personas}):
            workspaces.count(run, JOB_RESULTS_COUNTER)
    return following
