"""A generated document's row holds only fields the workspace export classifies (7.619.00).

``_document_item_fields`` builds the row the save writes later, which the static check
(jobs/workspace_export/test/test_project_fields.py) does not read as a write: its ``feature_idea`` and ``analysis``
reached a workspace export as ``unclassified:*``. So it is run here, with every field it can add."""
from jobs.document_generator import handler as H
from jobs.workspace_export.project_fields import EXCLUDED, EXPORTED


def test_every_field_a_generated_document_gets_is_exported_or_excluded():
    feedback = H._stashed_feedback_fields(H.FeedbackSample('FB', 2, False, ('fb-1', 'fb-2')))
    fields = H._document_item_fields(
        'proj-1', 'job-1', 'A checkout that remembers the cart', 'C', {'sources': []},
        {'problem': 'P', 'solution': 'S'}, feedback, H._date_basis_fields({}), {'step': 'prd'}, workspace=None,
    )
    assert {'feature_idea', 'analysis', 'methodology', 'input_feedback_ids'} <= set(fields)
    assert sorted(set(fields) - EXPORTED - EXCLUDED) == []
