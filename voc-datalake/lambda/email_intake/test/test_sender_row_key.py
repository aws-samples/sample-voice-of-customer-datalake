"""The intake's per-sender counter row is keyed by shared/email_intake_keys.py, the key voc-retention's erasure by email
deletes (jobs/retention/email_senders.py; TENETS.md D5): the row ``admit_sender`` writes, and in a workspace its
directory row, are exactly the keys the shared functions build."""
from __future__ import annotations

from email_intake.state import IntakeState
from email_intake.test.conftest import DAY, WS_A
from shared.ws_repo import WorkspaceScope

ADDRESS = 'partner.contact@example.com'


def test_the_deployments_sender_row_is_the_shared_key(aws):
    from shared.email_intake_keys import sender_row_key

    IntakeState(aws['watermarks'], aws['aggregates'], day=DAY).admit_sender(ADDRESS)

    assert [row['source'] for row in aws['watermarks'].scan()['Items']] == [sender_row_key(ADDRESS, DAY)['source']]


def test_a_workspaces_sender_row_is_the_shared_key(aws):
    from shared.email_intake_keys import sender_row_key

    scope = WorkspaceScope(WS_A)
    IntakeState(aws['watermarks'], aws['aggregates'], day=DAY).in_workspace(scope).admit_sender(ADDRESS)

    assert [row['source'] for row in aws['watermarks'].scan()['Items']] == [
        sender_row_key(ADDRESS, DAY, scope)['source']]


def test_a_workspaces_directory_row_is_the_shared_key(aws):
    from shared.email_intake_keys import sender_directory_key

    scope = WorkspaceScope(WS_A)
    IntakeState(aws['watermarks'], aws['aggregates'], day=DAY).in_workspace(scope).admit_sender(ADDRESS)

    listed = aws['aggregates'].get_item(Key=sender_directory_key(ADDRESS, DAY, scope)).get('Item')
    assert listed is not None


def test_the_domain_bucket_is_keyed_the_same_way(aws):
    from shared.email_intake_keys import sender_row_key

    IntakeState(aws['watermarks'], aws['aggregates'], day=DAY).admit_sender('domain:example.com')

    assert [row['source'] for row in aws['watermarks'].scan()['Items']] == [
        sender_row_key('domain:example.com', DAY)['source']]
