"""``refresh_only`` (8.00.00): an issue tracker's copy of an item that left its source's filter. Taken only with
``issue_attributes``; on any other record it could only mean "store nothing", so it is refused."""
import pytest

from shared.ingest_schemas import MessageValidationError, validate_message

ISSUE = {'kind': 'issue', 'repo': 'acme/Kiro', 'number': 7, 'labels': ['question'],
         'updated_at': '2026-02-01T00:00:00Z'}


def message(**fields) -> dict:
    return {'id': 'acme/Kiro#7', 'source_platform': 'github_issues', 'text': 'Chat freezes',
            'created_at': '2026-01-01T00:00:00Z', **fields}


def test_an_issue_trackers_refresh_is_taken():
    assert validate_message(message(issue_attributes=ISSUE, refresh_only=True)).refresh_only is True


def test_without_issue_attributes_it_is_refused():
    with pytest.raises(MessageValidationError, match='refresh_only is accepted only with issue_attributes'):
        validate_message(message(refresh_only=True))


def test_a_record_that_sends_none_is_unchanged():
    assert validate_message(message(issue_attributes=ISSUE)).refresh_only is None
