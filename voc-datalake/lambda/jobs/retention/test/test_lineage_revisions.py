"""voc-retention's lineage passes reach the saved revisions of a research or custom document (8.00.00, Q6;
jobs/retention/lineage.py ``_versions_page``; TENETS.md D1, D5), on moto: a ``REVISION#`` row of the project's version
partition keeps an earlier text, which may cite and quote an erased review. It gets the document's treatment: the
citation and its quotation out, the mark on the revision; only ``content`` and the mark written."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Final

import pytest

from jobs.retention import lineage, lineage_personas, lineage_text, runs
from jobs.retention.test.test_lineage_fields import (
    PROJECT,
    A,
    _deployment_step,
    _register,
    _to_the_end,
    _tombstone,
    _workspace_step,
)
from jobs.retention.test.test_project_erasure import _run
from jobs.retention.test.test_workspace_erasure import WS
from shared.project_keys import document_revision_key, project_pk, version_counter_key
from shared.ws_repo import WorkspaceScope

OLD_TEXT: Final = 'An earlier draft: "the app logs me out every single day" [fb:f1], and slow pages [fb:f2].'
PLACEHOLDER: Final = lineage_text.ERASED_QUOTE_MARKERS['en']
REVIEW_COPIES: Final = Path(__file__).resolve().parents[4] / 'lib' / 'stacks' / 'retention-review-copies.ts'


def _revision(aws, scope: WorkspaceScope | None, revision: int = 1, content: str = OLD_TEXT) -> dict[str, str]:
    _register(aws, scope)
    aws['projects'].put_item(Item={'pk': project_pk(PROJECT, workspace=scope), 'sk': 'DOC#doc_r',
                                   'document_type': 'research', 'content': 'The current text.', 'revision': 2})
    key = document_revision_key(PROJECT, 'doc_r', revision, workspace=scope)
    aws['projects'].put_item(Item={**key, 'document_id': 'doc_r', 'revision': revision, 'content': content})
    return key


def _sent_updates(aws) -> list[tuple[str, set[str]]]:
    sent: list[tuple[str, set[str]]] = []

    def record(params: dict[str, Any], **_kwargs: Any) -> None:
        sent.append((str(params['Key']['pk']), {'pk', 'sk', *(params.get('ExpressionAttributeNames') or {}).values()}))

    aws['projects'].meta.client.meta.events.register('provide-client-params.dynamodb.UpdateItem', record)
    return sent


class TestTheDeploymentsPass:
    def test_a_revisions_erased_citation_and_quote_go_and_it_is_marked(self, aws):
        key = _revision(aws, None)
        _tombstone(aws, 'web', 'f1')
        sent = _sent_updates(aws)

        run = _to_the_end(aws, _deployment_step, {**_run(), 'erased_sources': ['web']}, None)

        row = aws['projects'].get_item(Key=key)['Item']
        assert row['content'] == f'An earlier draft: {PLACEHOLDER}, and slow pages [fb:f2].'
        assert (row['erased_evidence']['count'], row['erased_evidence']['quotes_removed']) == (1, 1)
        assert run['artifacts_marked'] == 1
        assert sent == [(key['pk'], {'pk', 'sk', 'content', 'erased_evidence'})]

    def test_every_page_of_revisions_is_read_and_the_other_version_rows_are_not_touched(self, aws):
        keys = [_revision(aws, None, revision) for revision in range(1, lineage.PAGE_SIZE + 3)]
        counter = version_counter_key(PROJECT, 'research', 'a title', workspace=None)
        aws['projects'].put_item(Item={**counter, 'content': 'not a revision [fb:f1]'})
        _tombstone(aws, 'web', 'f1')

        _to_the_end(aws, _deployment_step, {**_run(), 'erased_sources': ['web']}, None)

        assert all(PLACEHOLDER in aws['projects'].get_item(Key=key)['Item']['content'] for key in keys)
        assert 'erased_evidence' not in aws['projects'].get_item(Key=counter)['Item']

    def test_a_revision_citing_no_erased_review_is_left_alone(self, aws):
        key = _revision(aws, None)
        _tombstone(aws, 'web', 'f9')

        _to_the_end(aws, _deployment_step, {**_run(), 'erased_sources': ['web']}, None)

        row = aws['projects'].get_item(Key=key)['Item']
        assert (row['content'], 'erased_evidence' in row) == (OLD_TEXT, False)


class TestAWorkspacesPass:
    def test_it_reaches_its_own_revisions_by_its_own_tombstones_only(self, aws):
        key = _revision(aws, A)
        deployment = _revision(aws, None)
        _tombstone(aws, 'web', 'f1', A)
        run = {**_run(), 'erased_sources': ['web'], runs.LINEAGE_WORKSPACES: [WS]}

        _to_the_end(aws, _workspace_step, run, None)

        assert aws['projects'].get_item(Key=key)['Item']['content'] == (
            f'An earlier draft: {PLACEHOLDER}, and slow pages [fb:f2].')
        assert aws['projects'].get_item(Key=deployment)['Item']['content'] == OLD_TEXT


class TestTheGrant:
    def test_the_revision_update_names_what_iam_grants(self):
        """retention-review-copies.ts' ``REVISION_UPDATE_ATTRIBUTES`` is lineage_text.py's and (Q7) a persona
        revision's, lineage_personas.py's."""
        found = re.search(r'const REVISION_UPDATE_ATTRIBUTES = \[([^\]]*)\]', REVIEW_COPIES.read_text(encoding='utf-8'))
        assert found is not None
        assert sorted(re.findall(r"'([^']+)'", found.group(1))) == sorted(
            {*lineage_text.REVISION_UPDATE_ATTRIBUTES, *lineage_personas.PERSONA_REVISION_UPDATE_ATTRIBUTES})

    def test_a_mark_naming_more_than_the_revision_grant_is_refused_before_dynamodb(self, aws):
        row = {'pk': 'DOCUMENT_VERSIONS#PROJECT#p', 'sk': 'REVISION#d#000001', 'content': 'x [fb:f1]',
               'input_feedback_ids': ['f1']}
        with pytest.raises(RuntimeError, match='may not update'):
            lineage.mark_artifact(aws['projects'], row, {'f1'}, _run(),
                                  allowed=lineage_text.REVISION_UPDATE_ATTRIBUTES)
