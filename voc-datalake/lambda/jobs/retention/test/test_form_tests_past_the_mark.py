"""``jobs/retention/form_tests.py`` past M3's mark (7.460.00, M3-4 part 1): default turns ``active`` once the mark names
it, and an erasure that stays the deployment's still reaches default's test partition (the forms copy's test
responses), as addition 1 asks until the cleanup; without the mark an active default is a workspace of its own (its own
file, so test_form_tests.py's accepted verdicts keep their digests)."""
from __future__ import annotations

from jobs.retention import handler
from jobs.retention.test.test_form_tests import (
    _jane_everywhere,
    _job,
    _left,
    _row,
    assert_erased_whole_source,
    erased_by_name,
)
from jobs.retention.test.test_workspace_erasure import WS
from shared.migration_freeze import FREEZE_KEY
from shared.migration_mark import MARK_KEY, MIGRATED_TO
from shared.platform_workspaces import create_default


def _active_default(aws, *, marked: bool) -> str:
    """The migration's default holding the forms copy's test responses, turned ``active`` (as M3 does at its mark), with
    the mark naming it or not."""
    ws = create_default(aws['workspaces'], '2025-01-01T00:00:00+00:00')
    _row(aws, 'jane', ws=ws, submitter_email='jane@example.com', submitter_name='Jane Doe')
    _row(aws, 'john', ws=ws, submitter_email='john@example.com', submitter_name='John')
    if marked:   # M3's freeze row stands from the freeze to the opening of writes, the mark within it
        aws['workspaces'].put_item(Item={**FREEZE_KEY, 'holder': 'migration-m3-run1'})
        aws['workspaces'].put_item(Item={**MARK_KEY, MIGRATED_TO: ws})
    aws['workspaces'].update_item(Key={'pk': f'WS#{ws}', 'sk': 'META'}, UpdateExpression='SET #s = :a',
                                  ExpressionAttributeNames={'#s': 'status'}, ExpressionAttributeValues={':a': 'active'})
    return ws


def test_past_the_mark_an_erasure_by_name_still_reaches_defaults_copy_and_no_other_workspace(aws, worker_context):
    _jane_everywhere(aws)
    erased_by_name(aws, worker_context, _active_default(aws, marked=True))
    assert _left(aws, WS) == {'jane', 'john'}   # a name is not unique: another workspace stays


def test_past_the_mark_a_whole_source_erasure_still_reaches_defaults_copy(aws, worker_context):
    _jane_everywhere(aws)
    assert_erased_whole_source(aws, worker_context, _active_default(aws, marked=True))


def test_an_active_default_no_mark_names_is_a_workspace_of_its_own(aws, worker_context):
    default = _active_default(aws, marked=False)
    _row(aws, 'deployments', submitter_name='Someone')
    whole = handler.handle_event(_job(aws, 'source', 'feedback_form', source='feedback_form'), worker_context)
    assert (whole['status'], _left(aws), _left(aws, default)) == ('completed', set(), {'jane', 'john'})
