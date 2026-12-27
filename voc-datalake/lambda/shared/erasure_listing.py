"""``GET /settings/erasure``'s jobs (8.00.00, tenet 4): one page of the request scope's jobs, newest first, each with
its report (shared/erasure_outcome.py: what it still needs, what a later job resolved, its outcome), so an API or MCP
client reads the follow-up rules computed, never applies them itself; and, past the newest page, the older jobs by
``cursor`` (the last job id of the page before).

A report reads the jobs around its page too (up to ``MAX_REPORT_CONTEXT_JOBS`` newer and older ones: a later run
resolves, an earlier one tells a kept row kept again), and, for the deployment's jobs, the deployment's owed lineage
row (``JOB#retention`` / ``LINEAGE_OWED``, jobs/retention/registries.py ``OWED_KEY``), which proves owed marks made by
any later run, a daily retention window's included. The reads: one Query of the page and its older context, one of
its newer context (a later page only), one GetItem of the owed row (the deployment's list only); a failed read of the
row only drops that proof (``lineage`` null).
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import TYPE_CHECKING, Any, Final

from botocore.exceptions import BotoCoreError, ClientError

from shared.erasure_jobs import job_partition
from shared.erasure_outcome import job_report, owed_lineage_view, owed_row_runs
from shared.exceptions import ValidationError
from shared.ingest_tables import table_view
from shared.logging import logger
from shared.retention import ERASURE_ID_RE, ERASURE_JOB_PREFIX
from shared.ws_repo import scope_of

if TYPE_CHECKING:
    from shared.workspace import WorkspaceContext

#: The jobs around a page a report reads (each side).
MAX_REPORT_CONTEXT_JOBS: Final = 50
#: The deployment's owed lineage row (= jobs/retention/registries.py ``OWED_KEY``, test_erasure_listing.py).
OWED_ROW_KEY: Final = {'pk': 'JOB#retention', 'sk': 'LINEAGE_OWED'}
CURSOR_REFUSED: Final = 'cursor must be an erasure job id'


def parse_cursor(value: object) -> str | None:
    """The ``cursor`` query parameter: an erasure job id, or None when absent or blank; a 400 otherwise."""
    if value is None or value == '':
        return None
    if not isinstance(value, str) or not ERASURE_ID_RE.match(value):
        raise ValidationError(CURSOR_REFUSED)
    return value


def _query(view: Any, partition: str, *, newest_first: bool, start: str | None, limit: int) -> dict[str, Any]:
    start_key = {'ExclusiveStartKey': {'pk': partition, 'sk': start}} if start is not None else {}
    return view.query('pk', partition, sort_condition='begins_with(sk, :job)',
                      ExpressionAttributeValues={':job': ERASURE_JOB_PREFIX}, ScanIndexForward=not newest_first,
                      Limit=limit, **start_key)


def _owed_row(table: Any) -> tuple[bool, dict[str, Any] | None]:
    """The deployment's owed row: (read, row); a failed read is (False, None)."""
    try:
        item = table.get_item(Key=dict(OWED_ROW_KEY)).get('Item')
    except (ClientError, BotoCoreError) as error:
        logger.warning('The owed lineage row was not read', extra={'error_type': type(error).__name__})
        return False, None
    return True, dict(item) if isinstance(item, Mapping) else None


def erasure_page(table: Any, context: WorkspaceContext | None, *, limit: int, cursor: str | None,
                 view_of: Callable[[dict], dict]) -> dict[str, Any]:
    """``{jobs, next_cursor, lineage}``: the page of ``context``'s jobs after ``cursor`` (the newest without one), each
    ``view_of``'s view with its ``report``; the id to ask for the next page (None at the last); and the deployment's
    owed lineage (``owed_lineage_view``; None in a workspace, or when its row could not be read)."""
    scope = scope_of(context) if context is not None else None
    view, partition = table_view(scope, table), job_partition(scope)
    answer = _query(view, partition, newest_first=True, start=cursor, limit=limit + MAX_REPORT_CONTEXT_JOBS)
    items = list(answer.get('Items', []))
    page, older = items[:limit], items[limit:]
    # More past the page: its older context began, or the read stopped at its 1 MB before its Limit.
    more = len(items) > limit or 'LastEvaluatedKey' in answer
    newer: list[dict] = []
    if cursor is not None and page:
        newer = list(_query(view, partition, newest_first=False, start=str(page[0]['sk']),
                            limit=MAX_REPORT_CONTEXT_JOBS).get('Items', []))
    read, row = _owed_row(table) if context is None else (False, None)
    owed_runs = owed_row_runs(row) if read else None
    views = [view_of(item) for item in page]
    around = [*(view_of(item) for item in newer), *views, *(view_of(item) for item in older)]
    return {
        'jobs': [{**one, 'report': job_report(one, around, owed_runs)} for one in views],
        'next_cursor': str(page[-1]['sk']) if more and page else None,
        'lineage': owed_lineage_view(row) if read else None,
    }
