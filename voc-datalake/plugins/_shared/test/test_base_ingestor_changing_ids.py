"""A refused review whose id changes every run no longer holds its source back for good (8.00.00).

SQS refuses its message as malformed and its source keeps no raw copy, so the item is tried again; its own count of
refused runs in a row (``refused_runs``, by item id) never reaches ``MAX_REFUSED_RUNS`` because each run reads it under
a new id. Before, the source's watermarks stayed back on every run from then on. Now the source's runs in a row held
back by such items are counted (``refused_held_runs``): on its third the run drops them, named and counted
(``IngestSetAside``, ``outcome=dropped``), its watermarks move, and the source is marked so that the next run drops
such an item at once; a completed run with no such item ends the count.
"""
import json

import pytest

from _shared.test.ingestor_fixtures import FakeWatermarks
from _shared.test.sqs_response_fixtures import echo_batch_success
from _shared.test.test_base_ingestor_set_aside import HELD, REDACT, REFUSED, run
from _shared.test.test_base_ingestor_unsent_watermarks import reviews
from shared.test.source_profile_fixtures import seeded_source_profiles

NEWEST = 'test_source#newest'
#: The review SQS keeps refusing, whatever id it is read under.
BAD_TEXT = 'Review 1'


@pytest.fixture
def store() -> FakeWatermarks:
    return FakeWatermarks()


def read_on(run_number: int) -> list[dict]:
    """The source's three reviews as run *run_number* reads them: each under a new id (a source minting one per read)."""
    return [{**item, 'id': f'{item["id"]}-{run_number}'} for item in reviews(3)]


def refusing_the_bad_review(**kwargs) -> dict:
    """SQS refusing the bad review's entry as malformed, whatever its id."""
    entries = {entry['Id']: json.loads(entry['MessageBody']) for entry in kwargs['Entries']}
    bad = [entry_id for entry_id, body in entries.items() if body['text'] == BAD_TEXT]
    return {'Successful': [{'Id': entry_id} for entry_id in entries if entry_id not in bad],
            'Failed': [{'Id': entry_id, 'SenderFault': True, 'Code': 'InvalidMessageContents', 'Message': 'm'}
                       for entry_id in bad]}


def runs_reading(ingestor_aws, store: FakeWatermarks, *numbers: int, send=refusing_the_bad_review) -> list:
    """One run per number in *numbers*, each reading the reviews under that run's ids."""
    with seeded_source_profiles(REDACT):
        return [run(ingestor_aws, store, read_on(n), send=send) for n in numbers]


def test_its_source_is_held_back_two_runs_and_the_third_drops_it(ingestor_aws, store):
    first, second, (outcome, [row], counted, _) = runs_reading(ingestor_aws, store, 0, 1, 2)
    assert [type(each[0]) for each in (first, second)] == [RuntimeError, RuntimeError]
    assert (outcome, [line.split('; its redacted message is kept at ')[0] for line in row['errors']], counted,
            store.values[NEWEST]) == (
        {'status': 'success', 'items_processed': 2},
        [('r1-2: dropped, SQS refused it (InvalidMessageContents) while its source was held back 2 runs in a row by '
          "refused items; no raw copy was kept by the source's policy (test_source)")],
        [('source=test_source', 1), ('outcome=dropped', 1)], '2025-01-01T00:02:00Z')


def test_the_run_that_dropped_it_marks_the_source_and_the_item_it_dropped(ingestor_aws, store):
    runs_reading(ingestor_aws, store, 0, 1, 2)
    assert (store.values[HELD], json.loads(store.values[REFUSED])) == ('4', {'r1-0': 1, 'r1-1': 1, 'r1-2': 4})


def test_once_marked_the_next_run_drops_such_an_item_at_once(ingestor_aws, store):
    runs_reading(ingestor_aws, store, 0, 1, 2)
    del store.values[NEWEST]  # (the source reads its reviews again, each under a new id)
    [(outcome, [row], counted, _)] = runs_reading(ingestor_aws, store, 3)
    assert (outcome, [line.split(':')[0] for line in row['errors']], counted, store.values[HELD]) == (
        {'status': 'success', 'items_processed': 2}, ['r1-3'], [('source=test_source', 1), ('outcome=dropped', 1)],
        '4')


def test_a_completed_run_with_no_such_item_ends_the_count(ingestor_aws, store):
    runs_reading(ingestor_aws, store, 0, 1, 2)
    del store.values[NEWEST]
    [(outcome, _, _, _)] = runs_reading(ingestor_aws, store, 3, send=echo_batch_success)
    assert (outcome, store.values[HELD]) == ({'status': 'success', 'items_processed': 3}, '0')


@pytest.mark.parametrize('stored', ['0', 'two', '-1'])
def test_a_count_ended_or_unreadable_holds_the_source_back_again(ingestor_aws, store, stored):
    store.values[HELD] = stored
    [(outcome, completed, _, _)] = runs_reading(ingestor_aws, store, 5)
    assert (type(outcome), completed, store.values[HELD]) == (RuntimeError, [], '1')
