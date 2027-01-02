"""voc-retention: workspace artifacts that cited an erased item say so (TENETS.md D5).

Personas, research reports and documents in voc-projects record the reviews they
read (``input_feedback_ids``) and, for a persona, the ones it cites
(``evidence_feedback_ids``); the board requests they read sit in ``input_feature_request_ids``
(an erasure de-identifies a request, ``boards.py``, and tombstones it like a deleted review). After a
run deletes or de-identifies anything, these passes read
the projects' partitions for rows carrying any list (paged, time-budgeted by the caller)
and look each listed id up among the tombstones of the sources the run deleted
from (``AUDIT#tombstone#{source}``). An artifact with an erased id:

- loses that id from its lists, so lineage never points at a deleted item;
- gains ``erased_evidence: {count, job_id, mode, at}`` (``count`` adds up over
  runs), so its owner sees that evidence was erased.

The artifact's text belongs to its owner and holds no review, only what the
model wrote from them: it is rewritten only to take out its citations of the
erased ids (8.00.00, Q5, lineage_text.py: a document stored before 8.00.00 may
cite a review its lists do not name, so its text is read and cited ids are hits
too) and (Q6) the quotations those citations attribute to an erased review,
each replaced with a placeholder, the erased person's words being theirs. The update is conditional on the lists and text read, so an artifact
regenerated meanwhile is left alone (its new lists are checked by the next run
that deletes anything).

Two passes (since 7.43.00, projects 3g-b; the deployment's by Query since 7.48.00, 3g-d):

- ``lineage``, the deployment's, run when the run deleted a deployment item or Radar review or de-identified a board
  request, each listed id looked up as ``{feedback_id}``: its projects through its project registry (``PROJECT_IDS``,
  shared/project_walk.py ``registry_page``: put at a project's create, kept by its delete, so a deleted or
  half-deleted project, which the delete's fence takes off ``gsi1-by-type``, is listed too). Since 7.93.00 (3g-d2) it
  runs only once the run's ``registries`` phase found the registries complete (registries.py); otherwise the run OWES
  the pass, and the next run whose registries are complete replays it, the owed sources' tombstones looked up beside
  its own (``lineage_sources``), whether it deleted anything or not; no pass Scans. Then its company persona library
  (``PROJECT#company_personas``, on no list); in each, the project's own partition by the same filtered Query pages as
  a workspace's (``deployment_step``). Until 7.48.00 a Scan of the whole of voc-projects, every row read (until 7.43.00
  any row of the table marked); every writer of these lists writes in a project's own partition (personas, research, documents and
  the persona library's copies), so the Queries reach the same rows. A workspace's rows are never read: a workspace's
  artifact cites that workspace's items, whose tombstones are ``{ws}#{feedback_id}``.
- ``workspace_lineage``: the workspaces whose item the run deleted or whose board request it de-identified
  (``LINEAGE_WORKSPACES``, noted by boards.py since 7.512.00 as it changes a workspace's board row, and by copies.py as it
  deletes one, in a retention window, the deployment's erasure by email or a workspace's own erasure), or, once the
  run de-identified a board request, every workspace of the platform's listing (workspaces.py: any workspace's
  artifact may cite a board request); in each, its projects through its registry (``WS#{ws}#PROJECT_IDS``,
  shared/project_walk.py ``registry_page``; a project its registry marks deleted too, since its rows stay until its
  delete sweeps them), then its company persona library (``COMPANY_PERSONAS_CONTAINER``, which no registry lists); in
  each, the project's own partition (shared/project_keys.py ``project_partitions``, kind ``project``: its personas,
  research and documents; its document versions hold none of these lists, but (8.00.00, Q6) their saved revisions'
  text is read after it, ``_versions_page``, and (Q7) its personas' saved revisions, ``_persona_revisions_page``,
  lineage_personas.py), one filtered Query page at a time
  (``workspace_step``). A review id and a cited id are looked up as that workspace's tombstones,
  ``{ws}#{feedback_id}``; a board request id as the deployment's (``feature_requests`` / ``{id}``: the boards'
  tombstones are keyed by the request id alone, a workspace's request's too, whose id is unique). Every mark is
  written through the workspace layer (shared/ws_repo.py
  ``ws_table``). No Scan: what it reads is the walked workspaces' own projects. A registry row not shaped like a
  project id is skipped and counted (``project_ids_malformed``).

A persona's evidence refreshes (``evidence_updates``, 7.64.00: ``{at, by, reason, feedback_ids}`` entries) are read and
marked the same way: an erased review leaves an entry's ``feedback_ids`` (the entry, its actor and time, stays), and
counts in the mark like a listed id.

Since 8.00.00 (G75) both passes also read the board requests a document's ``derivation`` names
(``derivation.input_feature_request_ids``, beside the top-level list: the document generator writes both), dropped and
counted in the mark like a listed id, and, after each project's own partition, its jobs partition in voc-jobs
(``lineage_jobs.py``: a persona job's ``result`` holds its personas' id lists until the row's 7-day ``ttl``), each
result rewritten without the erased ids and counted in ``job_results_filtered``. A job row's partition key is its
project's (``project_pk``), so the same cursor walks both.
"""

from __future__ import annotations

from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from datetime import datetime
from functools import partial
from typing import Any, Final

from botocore.exceptions import ClientError

from jobs.retention import lineage_jobs, lineage_personas, lineage_text, voice_scratch, workspaces
from jobs.retention.copies import tombstone_key
from jobs.retention.registries import OWED_SOURCES
from jobs.retention.runs import LINEAGE_ALL, LINEAGE_WORKSPACES, erased_mark
from shared.aws import is_conditional_check_failure
from shared.batch_get import batch_get_all
from shared.brief_redaction import MARK_FIELD
from shared.company_personas import QUOTES_FIELD
from shared.derivation import DERIVATION_FIELD
from shared.feature_requests_raw import FEATURE_REQUESTS_SOURCE
from shared.feedback_sampling import INPUT_FEATURE_REQUEST_IDS_FIELD
from shared.ingest_tables import table_view
from shared.logging import logger
from shared.persona_evidence import listed_ids
from shared.persona_grounding import EVIDENCE_UPDATES_FIELD, evidence_update_entries
from shared.project_keys import (
    DOCUMENT_REVISIONS_SK_PREFIX,
    PERSONA_REVISIONS_SK_PREFIX,
    project_partitions,
    version_partition_key,
)
from shared.project_walk import checked_ids, checked_key, is_project_id, query_page
from shared.retention import BOARD_COUNTER
from shared.ws_repo import WORKSPACE_FIELD, WorkspaceScope, scope_from_message, ws_table

# The board requests a document / persona / research result read (written by the generators, C5 of 6.01.00);
# a request whose reporter an erasure de-identified has a tombstone under ``feature_requests`` (boards.py).
ID_FIELDS: Final = lineage_jobs.ID_FIELDS
PAGE_SIZE: Final = 100
#: The cursor's mark that the first project's own partition is done and its jobs are being read (8.00.00, G75).
_JOBS_PART: Final = 'jobs'
#: The cursor's mark that its own partition is done and its saved revisions are being read (8.00.00, Q6).
_VERSIONS_PART: Final = 'versions'
#: The cursor's mark that its documents' saved revisions are done and its personas' are being read (8.00.00, Q7).
_PERSONA_VERSIONS_PART: Final = 'persona_versions'
#: A mark's update of one row: ``(sets, conditions, names, values, removed, quotes)`` (``_list_update``'s shape).
Updater = Callable[[Mapping[str, Any], Collection[str]],
                   tuple[list[str], list[str], dict[str, str], dict[str, Any], int, int]]
#: The attributes a mark's UpdateItem names, with the key: lib/stacks/retention-worker.ts grants them on the
#: deployment's and one workspace id's ``PROJECT#*`` partitions only (since 7.48.00: no pass Scans any more), in a
#: statement of their own (a test holds the two to each other). ``derivation`` (8.00.00, G75): its board requests only
#: (``derivation.input_feature_request_ids``; IAM names the top-level attribute).
#: (8.00.00, Q5) and the text whose citations of an erased id it takes out (lineage_text.py ``TEXT_FIELDS``).
#: (8.00.00, Q7) and a persona's quotes, of which it takes out an erased review's (lineage_personas.py).
LINEAGE_UPDATE_ATTRIBUTES: Final = ('pk', 'sk', *ID_FIELDS, EVIDENCE_UPDATES_FIELD, MARK_FIELD, DERIVATION_FIELD,
                                    *lineage_text.TEXT_FIELDS, QUOTES_FIELD)
#: What both passes read of a row, and the names they read it by.
_PROJECTION: Final = ('#pk, #sk, #ids, #cited, #requests, #updates, #mark, #der.#requests, #content, #analysis, '
                      '#quotes')
_NAMES: Final = {'#pk': 'pk', '#sk': 'sk', '#ids': ID_FIELDS[0], '#cited': ID_FIELDS[1], '#requests': ID_FIELDS[2],
                 '#updates': EVIDENCE_UPDATES_FIELD, '#mark': MARK_FIELD, '#der': DERIVATION_FIELD,
                 '#content': lineage_text.CONTENT_FIELD, '#analysis': lineage_text.ANALYSIS_FIELD,
                 '#quotes': QUOTES_FIELD}
#: Both passes' filter: the rows that carry a list, or (8.00.00, Q5) whose text holds a citation, or (Q7) a persona's
#: quotes (a hand-made persona's quote may name a review no list does), or (REVIEW-3 retention-01) an ``analysis``,
#: whose steps ``text_cited_ids`` reads too: a map, which ``contains`` cannot search, so every row with one is read
#: (a filter saves no read capacity: each row is read either way; it only spares the pass a row with nothing to check).
_CARRIES_A_LIST: Final = ('attribute_exists(#ids) OR attribute_exists(#cited) OR attribute_exists(#requests) '
                          'OR attribute_exists(#updates) OR attribute_exists(#der.#requests) '
                          'OR contains(#content, :cite) OR attribute_exists(#quotes) OR attribute_exists(#analysis)')
_FILTER_VALUES: Final = {':cite': lineage_text.CITATION_START}


class TombstonesUnreadable(RuntimeError):
    """The tombstone lookup left keys unprocessed (the run fails and says so; nothing is half-marked)."""


def _derivation_requests(row: Mapping[str, Any]) -> list[Any] | None:
    """The board requests the row's ``derivation`` names (``input_feature_request_ids`` there), as stored; None when
    it names none."""
    derivation = row.get(DERIVATION_FIELD)
    listed = derivation.get(INPUT_FEATURE_REQUEST_IDS_FIELD) if isinstance(derivation, Mapping) else None
    return listed if isinstance(listed, list) else None


def _listed_ids(row: Mapping[str, Any], fields: Sequence[str] = ID_FIELDS, *, refreshed: bool = True) -> list[str]:
    """The ids the row's ``fields`` list (a board request field with its ``derivation``'s), then (``refreshed``)
    those its evidence refreshes added."""
    ids = [value for field in fields for value in listed_ids(row.get(field))]
    if INPUT_FEATURE_REQUEST_IDS_FIELD in fields:
        ids.extend(listed_ids(_derivation_requests(row)))
    if refreshed:
        ids.extend(value for entry in evidence_update_entries(row) for value in listed_ids(entry.get('feedback_ids')))
        # (8.00.00, Q5) and the reviews its text cites, listed or not (lineage_text.py), and (Q7) its quotes name.
        ids.extend(lineage_text.text_cited_ids(row))
        ids.extend(lineage_personas.quote_source_ids(row))
    return list(dict.fromkeys(ids))


def _kept_updates(row: Mapping[str, Any], erased: Collection[str]) -> tuple[list[Any], int]:
    """``evidence_updates`` without ``erased`` in any entry's ``feedback_ids`` (every entry kept), and how many went."""
    return lineage_personas.kept_updates(row[EVIDENCE_UPDATES_FIELD], erased)


def erased_makers(aggregates_table: Any, sources: Sequence[str], ids: Iterable[str],
                   scope: WorkspaceScope | None = None) -> dict[str, str]:
    """The ``ids`` that have a tombstone under one of ``sources`` (the deployment's ``{id}``, or, given a workspace,
    that workspace's ``{ws}#{id}``, copies.py ``tombstone_key``), each with the job (or run) whose deletion wrote it
    (8.00.00, G76: a replayed mark names the run that owed it)."""
    wanted = list(dict.fromkeys(ids))
    keys = [tombstone_key(source, feedback_id, scope) for source in sources for feedback_id in wanted]
    if not keys:
        return {}
    rows = batch_get_all(aggregates_table, keys, failure=TombstonesUnreadable('Tombstones could not be read'),
                         read_options={'ProjectionExpression': 'sk, job_id, run_id'})
    prefix = '' if scope is None else f'{scope.ws}#'
    return {str(row['sk']).removeprefix(prefix): str(row.get('job_id') or row.get('run_id') or '') for row in rows}


def erased_ids(aggregates_table: Any, sources: Sequence[str], ids: Iterable[str],
               scope: WorkspaceScope | None = None) -> set[str]:
    """The ``ids`` that have a tombstone under one of ``sources`` (``erased_makers``' ids)."""
    return set(erased_makers(aggregates_table, sources, ids, scope))


def _list_update(row: Mapping[str, Any], erased: Collection[str]) -> tuple[list[str], list[str], dict[str, str],
                                                                        dict[str, Any], int, int]:
    """``(sets, conditions, names, values, removed, quotes)`` that drop ``erased`` from the row's id lists and its
    text (lineage_text.py: ``quotes`` the quotations of an erased review replaced) and (Q7) a persona's quotes of an
    erased review (lineage_personas.py, counted in ``quotes`` too)."""
    sets: list[str] = []
    conditions: list[str] = []
    names: dict[str, str] = {}
    values: dict[str, Any] = {}
    removed = 0
    for n, field in enumerate(field for field in ID_FIELDS if isinstance(row.get(field), list)):
        listed = row[field]
        kept = [value for value in listed if value not in erased]
        removed += len(listed) - len(kept)
        names[f'#f{n}'] = field
        values.update({f':old{n}': listed, f':new{n}': kept})
        sets.append(f'#f{n} = :new{n}')
        conditions.append(f'#f{n} = :old{n}')
    if isinstance(row.get(EVIDENCE_UPDATES_FIELD), list):
        kept, gone = _kept_updates(row, erased)
        removed += gone
        names['#fu'] = EVIDENCE_UPDATES_FIELD
        values.update({':oldu': row[EVIDENCE_UPDATES_FIELD], ':newu': kept})
        sets.append('#fu = :newu')
        conditions.append('#fu = :oldu')
    requests = _derivation_requests(row)
    if requests is not None:
        # The same request listed at the top too is counted once (the mark counts the ids erased, not the copies).
        counted = set(listed_ids(row.get(INPUT_FEATURE_REQUEST_IDS_FIELD)))
        removed += sum(1 for value in requests if value in erased and value not in counted)
        names.update({'#fd': DERIVATION_FIELD, '#fr': INPUT_FEATURE_REQUEST_IDS_FIELD})
        values.update({':oldd': requests, ':newd': [value for value in requests if value not in erased]})
        sets.append('#fd.#fr = :newd')
        conditions.append('#fd.#fr = :oldd')
    text = lineage_text.text_update(row, erased)
    quotes = lineage_personas.quotes_update(row, erased)
    # A cited or quoted id no list named counts once; one a list named is counted there.
    removed += len((text.removed | quotes.removed) - lineage_personas.listed(row))
    return ([*sets, *text.sets, *quotes.sets], [*conditions, *text.conditions, *quotes.conditions],
            {**names, **text.names, **quotes.names}, {**values, **text.values, **quotes.values},
            removed, text.quotes + quotes.quotes)


def mark_artifact(projects_table: Any, row: Mapping[str, Any], erased: Collection[str], run: Mapping[str, Any],
                  scope: WorkspaceScope | None = None,
                  allowed: Collection[str] = LINEAGE_UPDATE_ATTRIBUTES, updater: Updater | None = None) -> bool:
    """Drop ``erased`` from the row's lists and text and mark it; False when it changed since it was read. A
    workspace's row (``scope``) is written through the workspace layer (its key checked to be that workspace's first).
    ``erased`` may map each id to the job whose deletion erased it (``erased_makers``): a replay of owed lineage then
    names those jobs on the mark (runs.py ``erased_mark``, ``owed_by``). ``allowed``: the attributes IAM lets the
    update name on the row's partition (a saved revision's: lineage_text.py ``REVISION_UPDATE_ATTRIBUTES``);
    ``updater`` what the update sets (``_list_update``, or a persona revision's: lineage_personas.py
    ``revision_update``)."""
    sets, conditions, names, values, removed, quotes = (updater or _list_update)(row, erased)
    makers = list(erased.values()) if isinstance(erased, Mapping) else []
    mark = lineage_text.with_quotes_removed(erased_mark(row, removed, run, erased_by=makers), row, quotes)
    update = {
        'UpdateExpression': f"SET {', '.join(sets)}, #mark = :mark",
        'ConditionExpression': ' AND '.join(conditions),
        'ExpressionAttributeNames': {**names, '#mark': MARK_FIELD},
        'ExpressionAttributeValues': {**values, ':mark': mark},
    }
    if not set(update['ExpressionAttributeNames'].values()) <= set(allowed):
        # IAM refuses any other (dynamodb:Attributes): fail here, saying so, rather than as AccessDenied.
        raise RuntimeError('A lineage mark names an attribute the worker may not update')
    key = {'pk': row['pk'], 'sk': row['sk']}
    try:
        if scope is None:
            projects_table.update_item(Key=key, **update)
        else:
            ws_table(scope, projects_table).update_item(key, **update)
    except ClientError as e:
        if is_conditional_check_failure(e):
            logger.info('An artifact changed while its erased evidence was being marked; left for the next run')
            return False
        raise
    return True


def mark_rows(projects_table: Any, aggregates_table: Any, run: dict[str, Any],
              rows: Sequence[Mapping[str, Any]], scope: WorkspaceScope | None = None, *,
              allowed: Collection[str] = LINEAGE_UPDATE_ATTRIBUTES, updater: Updater | None = None,
              seen_as: Callable[[Mapping[str, Any]], Mapping[str, Any]] | None = None) -> None:
    """Mark every row of one page whose lists name an erased item (counted in ``run['artifacts_marked']``); a
    workspace's rows (``scope``) against that workspace's tombstones; ``allowed`` and ``updater`` as
    ``mark_artifact``'s; ``seen_as`` the row as the lookup reads it (a persona revision: the persona it keeps).

    One tombstone lookup for the whole page: a key for each source and each distinct listed id (``erased_ids``), so
    sources x ids keys, sent as BatchGetItem requests of 100 keys (shared/batch_get.py ``batch_get_all``):
    ceil(sources x ids / 100) requests a page. The deployment's pass's sources are the run's own and, since 7.93.00,
    those an earlier run owed (``lineage_sources``, at most ``MAX_OWED_SOURCES`` more), so a replay of many owed
    sources costs that many more keys a page, never more requests than its keys need.
    """
    artifacts = [seen_as(row) for row in rows] if seen_as else rows
    for row, hits in zip(rows, _hits(aggregates_table, run, artifacts, scope), strict=True):
        if hits and mark_artifact(projects_table, row, hits, run, scope, allowed, updater):
            run['artifacts_marked'] += 1


def _hits(aggregates_table: Any, run: Mapping[str, Any], rows: Sequence[Mapping[str, Any]],
          scope: WorkspaceScope | None = None) -> list[Collection[str]]:
    """Each row's erased ids: the deployment's against its pass's sources (``lineage_sources``), each with the job
    whose deletion erased it (a replayed one: an earlier run's, ``erased_makers``); a workspace's against its own
    tombstones (``_workspace_hits``: a workspace's job owes nothing, so it replays none)."""
    if scope is not None:
        return _workspace_hits(aggregates_table, run, rows, scope)
    listed = [_listed_ids(row) for row in rows]
    makers = erased_makers(aggregates_table, lineage_sources(run),
                           (feedback_id for ids in listed for feedback_id in ids))
    return [{one: makers[one] for one in ids if one in makers} for ids in listed]


def _workspace_hits(aggregates_table: Any, run: Mapping[str, Any], rows: Sequence[Mapping[str, Any]],
                    scope: WorkspaceScope) -> list[Collection[str]]:
    """Each workspace row's erased ids: its reviews and cited reviews by that workspace's tombstones
    (``{ws}#{id}``), its board requests by the deployment's (``feature_requests`` / ``{id}``)."""
    sources = list(run['erased_sources'])
    reviews = [_listed_ids(row, ID_FIELDS[:2]) for row in rows]
    requests = [_listed_ids(row, ID_FIELDS[2:], refreshed=False) for row in rows]
    erased_reviews = erased_ids(aggregates_table, [source for source in sources if source != FEATURE_REQUESTS_SOURCE],
                                (one for ids in reviews for one in ids), scope)
    erased_requests = erased_ids(aggregates_table, [FEATURE_REQUESTS_SOURCE] if FEATURE_REQUESTS_SOURCE in sources
                                 else [], (one for ids in requests for one in ids))
    return [erased_reviews.intersection(review_ids) | erased_requests.intersection(request_ids)
            for review_ids, request_ids in zip(reviews, requests, strict=True)]


# ── The workspaces' pass ───────────────────────────────────────────────────────────────────────────────────────

def pending_workspaces(run: Mapping[str, Any]) -> list[str]:
    """The workspaces whose items the run deleted or whose board rows it de-identified, whose projects the
    ``workspace_lineage`` phase still has to mark."""
    return list(run.get(LINEAGE_WORKSPACES) or [])


class ListingUnavailable(RuntimeError):
    """The run deleted items of more workspaces than it could list (``LINEAGE_ALL``) and voc-workspaces, which lists
    them, is not configured: the phase cannot reach them, so the job fails and says so, never skips them."""


def _walks_listing(run: Mapping[str, Any], workspaces_table: Any) -> bool:
    """Whether the phase walks every listed workspace (the job names no workspace): the run deleted items of more
    workspaces than ``LINEAGE_WORKSPACES`` keeps (``LINEAGE_ALL``, runs.py: then voc-workspaces must be there, else
    ``ListingUnavailable``), or it de-identified a board request (any workspace's artifact may cite one; without
    voc-workspaces there is no workspace to walk)."""
    if workspaces.named(run) is not None:
        return False
    if run.get(LINEAGE_ALL) is True:
        return True
    return int(run.get(BOARD_COUNTER) or 0) > 0 and workspaces_table is not None


def has_work(run: Mapping[str, Any], workspaces_table: Any) -> bool:
    """Whether the ``workspace_lineage`` phase has anything to look at."""
    return bool(pending_workspaces(run)) or _walks_listing(run, workspaces_table)


def _own_partition(project_id: str, scope: WorkspaceScope | None) -> str:
    """The project's own partition in voc-projects (``project_partitions``' kind ``project``)."""
    [own] = [part.partition for part in project_partitions(project_id, workspace=scope) if part.kind == 'project']
    return own


def lineage_sources(run: Mapping[str, Any]) -> list[str]:
    """The sources whose tombstones the deployment's pass looks the listed ids up under: the run's own, then those an
    earlier run owed it (registries.py ``OWED_SOURCES``, 7.93.00), each once. Each page's lookups are these sources
    times its listed ids, in BatchGetItem requests of 100 keys (``mark_rows``)."""
    return list(dict.fromkeys([*run.get('erased_sources', []), *run.get(OWED_SOURCES, [])]))


def deployment_step(projects_table: Any, aggregates_table: Any, run: dict[str, Any],
                    cursor: Mapping[str, Any] | None,
                    voice: voice_scratch.VoiceScratch | None = None,
                    jobs_table: Any = None) -> dict[str, Any] | None:
    """One step of the deployment's pass (``lineage``, by Query since 7.48.00: the module docstring; the handler runs
    it only once the run's registries are complete, 7.93.00): a filtered page of the first project's own partition
    and its marks; or the next page of the deployment's projects; or its persona library; None once all are done. A
    cursor that names none of these steps (a row's key of the Scan before 7.48.00) or that found the projects by Scan
    (7.84.00's ``found``: ``scan``) starts the pass again from the top, every mark being idempotent. ``jobs_table``:
    voc-jobs, whose persona job results each project's jobs part rewrites (lineage_jobs.py)."""
    if (cursor or {}).get('found') == workspaces.LEGACY_FOUND_SCAN:
        cursor = None
    known = ('ids', 'start', 'library', _JOBS_PART, _VERSIONS_PART, _PERSONA_VERSIONS_PART,
             *workspaces.projects_keys(None),
             *voice_scratch.CURSOR_KEYS)
    at = {name: value for name, value in (cursor or {}).items() if name in known}
    return _projects_step(projects_table, aggregates_table, run, None, at, voice, jobs_table)


def _projects_step(projects_table: Any, aggregates_table: Any, run: dict[str, Any], scope: WorkspaceScope | None,
                   at: dict[str, Any], voice: voice_scratch.VoiceScratch | None = None,
                   jobs_table: Any = None) -> dict[str, Any] | None:
    """One step of a scope's projects, as both passes walk them: first (with ``voice``, the voice personas) a page of
    the scope's voice scratch, its sessions citing an erased id deleted (voice_scratch.py); then a filtered page of
    the first project's own partition and its marks; or the scope's next page of projects (workspaces.py
    ``registry_step``: a workspace's registry or the deployment's); or its persona library (``library_step``); None
    once all are done."""
    if voice is not None and not at.get(voice_scratch.DONE):
        return voice.step(run, scope, at, partial(_erased_in_scope, aggregates_table, run, scope))
    ids = checked_ids(at.get('ids'), is_project_id, 'ids')
    if ids:
        return _partition_step(projects_table, aggregates_table, run, scope, ids, at, jobs_table)
    if not at.get(workspaces.projects_keys(scope)[1]):
        return workspaces.registry_step(projects_table, run, scope, at, start=None)
    if not at.get('library'):
        return workspaces.library_step(at, start=None)
    return None


def _erased_in_scope(aggregates_table: Any, run: Mapping[str, Any], scope: WorkspaceScope | None,
                     ids: Iterable[str]) -> set[str]:
    """Of ``ids`` (reviews a scope's voice scratch cites), those with a tombstone in the scope."""
    return erased_ids(aggregates_table, _review_sources(run, scope), ids, scope)


def _review_sources(run: Mapping[str, Any], scope: WorkspaceScope | None) -> list[str]:
    """The sources whose tombstones a scope's reviews are looked up under: the deployment pass's (``lineage_sources``),
    or a workspace's (its erased sources but the boards', ``_workspace_hits``)."""
    if scope is None:
        return lineage_sources(run)
    return [source for source in run['erased_sources'] if source != FEATURE_REQUESTS_SOURCE]


def _start(run: Mapping[str, Any], workspaces_table: Any, now: datetime) -> dict[str, Any]:
    """The phase's first cursor: the listing (``mode`` ``listing``, begun ``now``), or the run's own list (``mode``
    ``pending``)."""
    if _walks_listing(run, workspaces_table):
        if workspaces_table is None:
            raise ListingUnavailable('The workspaces to mark cannot be listed: voc-workspaces is not configured')
        return {**workspaces.start(run, lambda: now), 'mode': 'listing'}
    return {'mode': 'pending', 'at': {}}


def _page_of(run: Mapping[str, Any], here: Mapping[str, Any]) -> list[str]:
    """The workspaces still to walk, the first being walked: the listing's page, or the run's list. For a job that
    names a workspace, only that one (ValueError otherwise)."""
    if here.get('mode') == 'listing':
        return workspaces.checked_page(run, here)
    if here.get('mode') != 'pending':
        raise ValueError('a carried lineage mode is not one')
    pending = pending_workspaces(run)
    only = workspaces.named(run)
    if only is not None and any(ws != only for ws in pending):
        raise ValueError('a one-workspace job carried another workspace')
    return pending


def _workspace_done(run: dict[str, Any], here: dict[str, Any], page: list[str]) -> dict[str, Any]:
    """The cursor once the first workspace of the page is done: the next one starts from the top."""
    if here['mode'] == 'pending':
        run[LINEAGE_WORKSPACES] = page[1:]
        return {**here, 'at': {}}
    return {**here, 'ws': page[1:], 'at': {}}


def workspace_step(projects_table: Any, aggregates_table: Any, run: dict[str, Any], cursor: Mapping[str, Any] | None,
                   workspaces_table: Any = None,
                   clock: Callable[[], datetime] = workspaces.utc_now,
                   voice: voice_scratch.VoiceScratch | None = None,
                   jobs_table: Any = None) -> dict[str, Any] | None:
    """One step of the phase (the module docstring): the listing's next page (or a re-walk pass's: workspaces.py,
    ``clock`` its wall clock); or, in the first workspace still to walk, a page of a project's partition and its marks,
    the registry's next page of ids, or the persona library; or that workspace is done. None once every workspace is
    (the run's list then cleared)."""
    here = dict(cursor) if cursor else _start(run, workspaces_table, clock())
    page = _page_of(run, here)
    if not page:
        if here['mode'] == 'listing' and not here.get('listing_done'):
            return workspaces.listing_page(run, workspaces_table, here, clock())
        run.pop(LINEAGE_WORKSPACES, None)
        return None
    scope = scope_from_message({WORKSPACE_FIELD: page[0]})
    with workspaces.inside(scope):  # (7.84.00: its lines are that workspace's)
        moved = _projects_step(projects_table, aggregates_table, run, scope, dict(here.get('at') or {}), voice,
                               jobs_table)
    return _workspace_done(run, here, page) if moved is None else {**here, 'at': moved}


def _partition_step(projects_table: Any, aggregates_table: Any, run: dict[str, Any], scope: WorkspaceScope | None,
                    ids: list[str], at: dict[str, Any], jobs_table: Any = None) -> dict[str, Any]:
    """One filtered page of the first project's own partition (a workspace's through the layer, the deployment's,
    ``scope`` None, on the table), and its marks; once it is done (with voc-jobs), one filtered page of the project's
    jobs, each persona job's result rewritten (lineage_jobs.py)."""
    start = checked_key(at.get('start'))
    if at.get(_JOBS_PART):
        following = None if jobs_table is None else lineage_jobs.page(
            jobs_table, run, scope, ids[0], start, partial(_hits, aggregates_table, run, scope=scope))
        return {**at, 'start': following} if following else {**at, 'ids': ids[1:], 'start': None, _JOBS_PART: False}
    if at.get(_VERSIONS_PART):
        following = _versions_page(projects_table, aggregates_table, run, scope, ids[0], start)
        return {**at, 'start': following} if following else {
            **at, 'start': None, _VERSIONS_PART: False, _PERSONA_VERSIONS_PART: True}
    if at.get(_PERSONA_VERSIONS_PART):
        following = _persona_revisions_page(projects_table, aggregates_table, run, scope, ids[0], start)
        if following:
            return {**at, 'start': following}
        done = {**at, 'start': None, _PERSONA_VERSIONS_PART: False}
        return {**done, _JOBS_PART: True} if jobs_table is not None else {**done, 'ids': ids[1:]}
    rows, following = query_page(table_view(scope, projects_table), _own_partition(ids[0], scope), start,
                                 Limit=PAGE_SIZE, FilterExpression=_CARRIES_A_LIST,
                                 ProjectionExpression=_PROJECTION, ExpressionAttributeNames=dict(_NAMES),
                                 ExpressionAttributeValues=dict(_FILTER_VALUES))
    mark_rows(projects_table, aggregates_table, run, rows, scope)
    if following:
        return {**at, 'start': following}
    return {**at, 'start': None, _VERSIONS_PART: True}


def _versions_page(projects_table: Any, aggregates_table: Any, run: dict[str, Any], scope: WorkspaceScope | None,
                   project_id: str, start: Mapping[str, Any] | None) -> dict[str, Any] | None:
    """(8.00.00, Q6) One filtered page of the project's saved revisions of unmanaged documents (research, custom:
    ``REVISION#`` rows of its version partition, shared/project_keys.py ``version_partition_key``; a PR/FAQ's and a
    PRD's versions are rows of its own partition, read above) whose ``content`` holds a citation, each marked as a
    document is (lineage_text.py: its erased citations and their quotations taken out, its ``erased_evidence``), by
    ``content`` alone (``REVISION_UPDATE_ATTRIBUTES``: a revision lists no id, its document keeps the one list); the
    key the next page starts from, None at the end."""
    rows, following = query_page(table_view(scope, projects_table), version_partition_key(project_id, workspace=scope),
                                 start, sort_condition='begins_with(#sk, :revision)', Limit=PAGE_SIZE,
                                 FilterExpression='contains(#content, :cite)',
                                 ProjectionExpression='#pk, #sk, #content, #mark',
                                 ExpressionAttributeNames={name: _NAMES[name] for name in
                                                           ('#pk', '#sk', '#content', '#mark')},
                                 ExpressionAttributeValues={**_FILTER_VALUES,
                                                            ':revision': DOCUMENT_REVISIONS_SK_PREFIX})
    mark_rows(projects_table, aggregates_table, run, rows, scope, allowed=lineage_text.REVISION_UPDATE_ATTRIBUTES)
    return following


def _persona_revisions_page(projects_table: Any, aggregates_table: Any, run: dict[str, Any],
                            scope: WorkspaceScope | None, project_id: str,
                            start: Mapping[str, Any] | None) -> dict[str, Any] | None:
    """(8.00.00, Q7) One page of the project's personas' saved revisions (``PERSONA_REVISION#`` rows of its version
    partition, shared/persona_history.py), each persona as it was looked up (its lists, evidence refreshes and
    quotes) and, when it names an erased review, rewritten and the revision marked (lineage_personas.py
    ``revision_update``: its ``persona`` map and the mark only); the key the next page starts from, None at the end."""
    names = {'#pk': 'pk', '#sk': 'sk', '#persona': lineage_personas.PERSONA_FIELD, '#mark': MARK_FIELD}
    rows, following = query_page(table_view(scope, projects_table), version_partition_key(project_id, workspace=scope),
                                 start, sort_condition='begins_with(#sk, :revision)', Limit=PAGE_SIZE,
                                 FilterExpression='attribute_exists(#persona)',
                                 ProjectionExpression='#pk, #sk, #persona, #mark', ExpressionAttributeNames=names,
                                 ExpressionAttributeValues={':revision': PERSONA_REVISIONS_SK_PREFIX})
    mark_rows(projects_table, aggregates_table, run, rows, scope,
              allowed=lineage_personas.PERSONA_REVISION_UPDATE_ATTRIBUTES, updater=lineage_personas.revision_update,
              seen_as=lineage_personas.revision_artifact)
    return following
