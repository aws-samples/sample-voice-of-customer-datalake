"""The report builder Lambda: ``{run_id, level, subject[, head]}`` in, a new version of that report published.

Invoked asynchronously by voc-engineering-runtime (8.00.00, ``reports/requests.py``): at an ended run's retrospective
each commit report, the pull request's (``level: pr``, the PR's number and the ``head`` commit its last final go
recorded a gate record for) and the goal report, and the goal report again after each failure its learning loop
learned from. The pull request's description stays the pr-author's (the broker checks and sends it); the PR report's
Markdown (``markdown_key`` in the answer) is the run page's. It reads the run's record only: its table rows (its
scorecards' rows for a goal report: ``reports/learning.py``) and the workspace keys its tasks recorded. A refused
request is logged, since an asynchronous caller never reads the answer.
"""
from __future__ import annotations

import os
import re
from collections.abc import Mapping
from dataclasses import replace
from typing import Any

from engineering.connectors.identity import current_ws
from engineering.flow.ledger import read_gate_record
from engineering.reports.build import build_report, gather
from engineering.reports.facts import FactsReader
from engineering.reports.learning import improved, learned
from engineering.reports.render import render_markdown
from engineering.run_stores import RunStores
from engineering.workspace.layout import ID, SHA
from engineering.workspace.store import WorkspaceStore
from shared.engineering_run_scopes import scope_of_run
from shared.engineering_scope import use_scope
from shared.logging import logger, metrics
from shared.timestamps import now_iso

_PR = re.compile(r'[1-9][0-9]{0,9}\Z')
UNREAD_GATE = ('the gate record this run recorded last could not be read or is off the schema: no pull request '
               'report without it (check the workspace bucket\'s key and policy, or run the final go again)')
USAGE = 'run_id, and level commit (subject: its full sha) | pr (subject: its number, head: its full sha) | goal'


class Reports(RunStores):
    def __init__(self, client: Any, table: str, workspace: WorkspaceStore) -> None:
        super().__init__(client, table, workspace)
        self.facts = FactsReader(client, table, read_gate=lambda key: read_gate_record(workspace, key))
        self.workspace = workspace

    def scope_of(self, run_id: str) -> str:
        """(8.00.00) The run's own workspace, by its id alone (its routing row: a run with none is the deployment's), so
        a report reads and publishes under the keys of the workspace the run was started in, never another's."""
        return scope_of_run(self.client, self.table, run_id)

    def build(self, run_id: str, level: str, subject: str, head: str = '') -> dict[str, Any]:
        facts = self.facts.read(current_ws(), run_id)
        if facts is None:
            logger.warning('reports: no such run', extra={'run_id': run_id, 'level': level})
            return {'status': 'refused', 'reason': 'no such run'}
        inputs = gather(facts, self.board_store.tasks(current_ws(), run_id), self.workspace.read_text, head=head,
                        history=self.board_store.history(current_ws(), run_id))
        if level == 'goal':   # (8.00.00: what the agents learned, what improved since the last run)
            inputs = replace(inputs, learned=tuple(learned(self.client, self.table, current_ws(), run_id)),
                             improved=tuple(improved(self.client, self.table, current_ws(), run_id, facts.connection,
                                                     ((a.role, a.skill_version) for a in facts.agents))))
        if level == 'pr' and inputs.unread_gate:
            # Its Markdown is the pull request's description: never one that drops the gate record vouching for it.
            logger.error('reports: the gate record the run recorded last could not be read', extra={'run_id': run_id})
            return {'status': 'refused', 'reason': UNREAD_GATE}
        at = now_iso()

        def document(version: int) -> tuple[dict[str, Any], str]:
            report = build_report(level, subject, inputs, version=version, built_at=at, head=head)
            return report, render_markdown(report, inputs.gate)

        published = self.report_store.publish(current_ws(), run_id, level, subject, document=document)
        return {'status': 'published', 'version': published.version, 'key': published.key,
                'markdown_key': published.markdown_key}


def _text(event: Mapping[str, Any], key: str) -> str:
    value = event.get(key, '')
    return value if isinstance(value, str) else ''


def _request(event: Mapping[str, Any]) -> tuple[str, str, str, str] | None:
    run_id, level, subject, head = (_text(event, key) for key in ('run_id', 'level', 'subject', 'head'))
    if not ID.fullmatch(run_id):
        return None
    valid = ((level == 'commit' and SHA.fullmatch(subject) and not head)
             or (level == 'pr' and _PR.fullmatch(subject) and SHA.fullmatch(head))
             or (level == 'goal' and subject == run_id and not head))
    return (run_id, level, subject, head) if valid else None


_reports: Reports | None = None


@metrics.log_metrics   # (the workspace store's count of denied reads taken as missing)
def handler(event: Mapping[str, Any], context: Any) -> dict[str, Any]:
    """``context`` is unused."""
    global _reports   # the warm container's clients, built once
    del context
    request = _request(event)
    if request is None:
        logger.warning('reports: a request off the contract', extra={'level': _text(event, 'level')})
        return {'status': 'refused', 'reason': USAGE}
    if _reports is None:
        from shared.aws import get_dynamodb_client, get_s3_client

        _reports = Reports(get_dynamodb_client(), os.environ['ENGINEERING_TABLE'],
                           # No ListBucket (engineering-bus.ts): a missing object answers 403. It may read every runs'
                           # key, so a denial reads as missing, and the store logs and counts each one
                           # (EngineeringWorkspaceDeniedReads: a real KMS or policy denial shows there).
                           WorkspaceStore(get_s3_client(), os.environ['ENGINEERING_WORKSPACE_BUCKET'],
                                          denied_is_missing=True))
    with use_scope(_reports.scope_of(request[0])):
        return _reports.build(*request)
