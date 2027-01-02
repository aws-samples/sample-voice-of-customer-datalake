"""The category reprocess across the feedback re-key (8.00.00, G22/G23; shared/feedback_rekey.py): its pages never
admit a moved original (its copy is the review), and a copy's change is written onto its original too (the mirror
itself is tested in lambda/api/test/test_feedback_edit_rekey.py and lambda/processor/test/test_feedback_rekey_paths.py)."""
from unittest.mock import MagicMock, patch

from boto3.dynamodb.conditions import ConditionExpressionBuilder

from jobs.category_reprocess import handler
from jobs.category_reprocess.handler import reprocess_item
from shared import reprocess_jobs as jobs
from shared import reprocess_slices as slices
from shared.feedback_rekey import REKEY_OF

DIMENSIONS = [{'key': 'product', 'infer': True, 'values': [{'name': 'App'}, {'name': 'Web'}]}]
JOB = {'mode': jobs.MODE_DIMENSIONS}
COPY = {'pk': 'SOURCE#web', 'sk': 'FEEDBACK#1', 'original_text': 'the app crashes', 'category': 'other',
        REKEY_OF: {'pk': 'SOURCE#Example Air', 'sk': 'FEEDBACK#1'}}


def _reprocess(item: dict) -> MagicMock:
    with patch.object(handler, 'classify_dimensions', return_value={'product': 'App'}), \
            patch.object(handler, 'mirror_quietly') as mirror, \
            patch.object(handler, '_tables', return_value=('feedback-table', 'aggregates-table')):
        reprocess_item(MagicMock(), item, JOB, [], dict.fromkeys(jobs.COUNTERS, 0), DIMENSIONS)
    return mirror


def test_a_copys_change_is_mirrored_onto_its_original():
    mirror = _reprocess(dict(COPY))
    mirror.assert_called_once_with('feedback-table', None, {'pk': 'SOURCE#web', 'sk': 'FEEDBACK#1'},
                                   aggregates='aggregates-table', read=COPY)


def test_any_other_review_mirrors_nothing():
    mirror = _reprocess({name: value for name, value in COPY.items() if name != REKEY_OF})
    mirror.assert_not_called()


def test_a_page_never_admits_a_moved_original():
    built = ConditionExpressionBuilder().build_expression(
        slices.read_filter(slices.ReprocessSlice(sources=('web',)), (None, None)))
    alias = next(name for name, value in built.attribute_name_placeholders.items() if value == 'rekeyed_to')
    assert f'attribute_not_exists({alias})' in built.condition_expression
