"""voc-retention's lineage passes reach a persona's saved revisions (8.00.00, Q7; jobs/retention/lineage.py
``_persona_revisions_page``, lineage_personas.py ``revision_update``; TENETS.md D1, D5), on moto: a
``PERSONA_REVISION#`` row of the project's version partition keeps the persona as it was (``persona``), whose lists,
evidence refreshes and quotes may name an erased review. It gets the persona's treatment: the ids and the erased
review's quote out, the mark on the revision; only ``persona`` and the mark written."""
from __future__ import annotations

from typing import Any, Final

from jobs.retention import lineage, runs
from jobs.retention.test.test_lineage_fields import (
    PROJECT,
    A,
    _deployment_step,
    _register,
    _to_the_end,
    _tombstone,
    _workspace_step,
)
from jobs.retention.test.test_lineage_persona_quotes import ERASED, KEPT
from jobs.retention.test.test_lineage_revisions import _revision, _sent_updates
from jobs.retention.test.test_project_erasure import _run
from jobs.retention.test.test_workspace_erasure import WS
from shared.persona_history import snapshot_of
from shared.project_keys import project_pk
from shared.ws_repo import WorkspaceScope

AS_IT_WAS: Final = {'persona_id': 'p1', 'name': 'Ana', 'tagline': 'Pays on the go',
                    'input_feedback_ids': ['f1', 'f2'], 'evidence_feedback_ids': ['f2'],
                    'evidence_updates': [{'at': '2026-11-01', 'reason': 'manual_refresh', 'feedback_ids': ['f1']}],
                    'quotes': [ERASED, KEPT]}


def _persona_revision(aws, scope: WorkspaceScope | None, revision: int = 1,
                      persona: dict[str, Any] | None = None) -> dict[str, str]:
    _register(aws, scope)
    stored = {'pk': project_pk(PROJECT, workspace=scope), 'sk': 'PERSONA#p1', **(persona or AS_IT_WAS)}
    row = snapshot_of(PROJECT, 'p1', {**stored, 'revision': revision}, now='2026-11-02T00:00:00+00:00',
                      workspace=scope)
    aws['projects'].put_item(Item=row)
    return {'pk': row['pk'], 'sk': row['sk']}


def _kept_persona(aws, key: dict[str, str]) -> dict[str, Any]:
    """The persona a revision keeps, without the revision number the snapshot records beside its fields."""
    return {name: value for name, value in aws['projects'].get_item(Key=key)['Item']['persona'].items()
            if name != 'revision'}


def _erase_from_deployment(aws) -> dict[str, Any]:
    _tombstone(aws, 'web', 'f1')
    return _to_the_end(aws, _deployment_step, {**_run(), 'erased_sources': ['web']}, None)


class TestTheDeploymentsPass:
    def test_a_persona_revisions_erased_ids_and_quote_go_and_it_is_marked(self, aws):
        key = _persona_revision(aws, None)
        sent = _sent_updates(aws)

        run = _erase_from_deployment(aws)

        row = aws['projects'].get_item(Key=key)['Item']
        assert _kept_persona(aws, key) == {**AS_IT_WAS, 'input_feedback_ids': ['f2'], 'quotes': [KEPT],
                                  'evidence_updates': [{**AS_IT_WAS['evidence_updates'][0], 'feedback_ids': []}]}
        # f1 once in the corpus and once in a refresh; its quote in quotes_removed.
        assert (row['erased_evidence']['count'], row['erased_evidence']['quotes_removed']) == (2, 1)
        assert run['artifacts_marked'] == 1
        assert sent == [(key['pk'], {'pk', 'sk', 'persona', 'erased_evidence'})]

    def test_every_page_is_read_beside_the_documents_revisions(self, aws):
        keys = [_persona_revision(aws, None, revision) for revision in range(1, lineage.PAGE_SIZE + 3)]
        document = _revision(aws, None)

        _erase_from_deployment(aws)

        assert all(aws['projects'].get_item(Key=key)['Item']['persona']['quotes'] == [KEPT] for key in keys)
        assert 'erased_evidence' in aws['projects'].get_item(Key=document)['Item']

    def test_a_revision_naming_only_kept_reviews_is_left_alone(self, aws):
        kept = {**AS_IT_WAS, 'input_feedback_ids': ['f2'], 'evidence_updates': [], 'quotes': [KEPT]}
        key = _persona_revision(aws, None, persona=kept)

        _erase_from_deployment(aws)

        row = aws['projects'].get_item(Key=key)['Item']
        assert (_kept_persona(aws, key), 'erased_evidence' in row) == (kept, False)


class TestAWorkspacesPass:
    def test_it_reaches_its_own_persona_revisions_by_its_own_tombstones_only(self, aws):
        key = _persona_revision(aws, A)
        deployment = _persona_revision(aws, None)
        _tombstone(aws, 'web', 'f1', A)
        run = {**_run(), 'erased_sources': ['web'], runs.LINEAGE_WORKSPACES: [WS]}

        _to_the_end(aws, _workspace_step, run, None)

        assert aws['projects'].get_item(Key=key)['Item']['persona']['quotes'] == [KEPT]
        assert _kept_persona(aws, deployment) == AS_IT_WAS
