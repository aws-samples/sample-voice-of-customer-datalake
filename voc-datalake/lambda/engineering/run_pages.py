"""(8.00.00, G246) Where a run's pull request report is read in the web app: the address the broker adds to the run's
pull request, below the pr-author's own description (connectors/broker.py ``open_or_update_draft_pr``).

The address is ``{FRONTEND_URL}[/workspace/<slug>]/agents/engineering/<run>?report=pr``: the run's page (frontend
pages/Agents/RunWorkspace/runWorkspacePaths.ts) with its Reports tab open on the run's pull request report, the report
builder's ``pr`` level, built when the run ends (reports/requests.py, runtime/handler.py ``_reports_at_end``) and
read by a person signed in to this deployment. A run of the deployment's own literal scope (``default``) is the app's
top level; any other scope is a workspace id, whose page is under its slug (shared/ws_repo.py ``workspace_slug``,
read once per container: a rename keeps the slug). No address (None) when the deployment names no https
``FRONTEND_URL``, the run id is not a ULID, or the workspace has no slug a web address can hold: the pull request
then carries no link, never a guessed one.

The text is the broker's own, added after the write rules read what the agent wrote (``pr_body``): any line of the
agent's text that starts as the broker's does is the broker's to write and is dropped, and an agent's text that still
names this deployment's web app is refused (``WriteRefused``), so the only address of it a pull request carries is
this one. A slug that cannot be read leaves the line out (logged): the pull request is opened without it, never held.
"""
from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from functools import lru_cache
from typing import Final

from botocore.exceptions import BotoCoreError, ClientError

from engineering.bus.schema import ULID
from engineering.connectors.write_policy import WriteRefused
from shared.engineering_scope import DEFAULT_ENGINEERING_SCOPE, current_scope
from shared.logging import logger
from shared.tables import get_workspaces_table
from shared.workspace_ids import is_workspace_id, is_workspace_slug
from shared.ws_repo import WORKSPACE_FIELD, scope_from_message, workspace_slug

__all__ = ['APP_NAMED', 'FRONTEND_URL_ENV', 'REPORT_QUERY', 'RunPages', 'pr_body', 'report_line']

#: The web app's origin, ``https://<frontend domain>`` (lib/stacks/engineering-broker.ts).
FRONTEND_URL_ENV: Final = 'FRONTEND_URL'
#: The run page's query that opens its Reports tab on the pull request report (runWorkspacePaths.ts `reportAsked`).
REPORT_QUERY: Final = 'report=pr'
#: The broker's line in the pull request's description, naming the report's address.
REPORT_LINE: Final = 'The run\'s pull request report (built when the run ends, for people signed in to {app}): {url}'
#: How every broker's line starts: a line of the agent's text that starts so is dropped (the broker writes its own).
REPORT_LINE_START: Final = REPORT_LINE.split('(', 1)[0].rstrip()
#: Three line breaks or more in a row: one blank line between paragraphs is enough (Markdown reads no more).
_BLANK_RUNS: Final = re.compile(r'\n{3,}')
#: Why an agent's text that names this deployment's web app is refused.
APP_NAMED: Final = ("A pull request's text does not name this deployment's web app: the broker adds the run's report "
                    'link itself, below your description.')


@lru_cache(maxsize=64)
def _stored_slug(ws: str) -> str | None:
    """The slug of workspace ``ws`` (one GetItem of its ``META``, ws_repo.py); a container told no voc-workspaces has
    none. A failed read raises (and is not cached)."""
    table = get_workspaces_table()
    if table is None:
        return None
    return workspace_slug(table, scope_from_message({WORKSPACE_FIELD: ws}))


#: The slug read, by workspace id: the seam the suites stand in for.
SLUG: Callable[[str], str | None] = _stored_slug


@dataclass(frozen=True)
class RunPages:
    """The web app at ``frontend_url`` (its origin, ``https://…``, no path)."""

    frontend_url: str

    @property
    def origin(self) -> str:
        return self.frontend_url.rstrip('/')

    @property
    def host(self) -> str:
        return self.origin.removeprefix('https://')

    def usable(self) -> bool:
        return self.origin.startswith('https://') and bool(self.host) and '/' not in self.host

    def pr_report(self, run_id: str, scope: str | None = None) -> str | None:
        """The address of run ``run_id``'s pull request report in engineering scope ``scope`` (the running one by
        default), or None (the module docstring). A failed slug read raises."""
        if not self.usable() or not ULID.fullmatch(run_id):   # (a run's id is a ULID: runtime/interface.py)
            return None
        ws = current_scope() if scope is None else scope
        if ws == DEFAULT_ENGINEERING_SCOPE:
            base = self.origin
        elif is_workspace_id(ws):
            slug = SLUG(ws)
            if not is_workspace_slug(slug):
                return None
            base = f'{self.origin}/workspace/{slug}'
        else:
            return None
        return f'{base}/agents/engineering/{run_id}?{REPORT_QUERY}'

    def names_the_app(self, text: str) -> bool:
        """Whether ``text`` names this web app (its host, any case, with or without a scheme): an agent's text never
        does."""
        return self.usable() and self.host.casefold() in text.casefold()


def report_line(pages: RunPages, url: str) -> str:
    """The broker's line naming the report's address ``url``."""
    return REPORT_LINE.format(app=pages.host, url=url)


def _report_url(pages: RunPages, run_id: str) -> str | None:
    try:
        return pages.pr_report(run_id)
    except (ClientError, BotoCoreError) as error:
        logger.warning("engineering broker: the run's report link is left out (the workspace's slug is unread)",
                       extra={'run_id': run_id, 'error_type': type(error).__name__})
        return None


def pr_body(pages: RunPages | None, run_id: str, body: str) -> str:
    """The pull request's ``body`` as the broker sends it: the agent's text, without any line that starts as the
    broker's, then the broker's line naming run ``run_id``'s pull request report (none without ``pages`` or an
    address: the module docstring). ``WriteRefused`` when the agent's text names this deployment's web app."""
    if pages is None:
        return body
    lines = body.splitlines()
    kept = [line for line in lines if not line.startswith(REPORT_LINE_START)]
    # (a dropped line leaves no gap of blank lines behind; a body that drops none is kept as written)
    own = (body if len(kept) == len(lines) else _BLANK_RUNS.sub('\n\n', '\n'.join(kept))).rstrip()
    if pages.names_the_app(own):
        raise WriteRefused(APP_NAMED)
    url = _report_url(pages, run_id)
    return f'{own}\n\n{report_line(pages, url)}' if url else own
