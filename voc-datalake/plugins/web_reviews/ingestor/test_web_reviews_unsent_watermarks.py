"""A web reviews run whose send fails moves none of the target's watermarks (7.624.00, priority 0).

The newest review's date, the last run, the resume cursor and the page marks were written while the run fetched, before
its reviews were sent: a send that failed at the end left them past reviews the queue never received, and the next run
resumed past them. Now none moves until the reviews are sent, and the next run reads them again.
"""
import json
from unittest.mock import patch

from test_web_reviews_backfill import PAGES, RecordingTab, site
from test_web_reviews_handler import WatermarkTable, ingestor, target_config, wm

from _shared.test.sqs_response_fixtures import echo_batch_success, permanent_failure_response
from web_reviews.ingestor import handler

#: The target's watermarks a run that reads two pages of four, then runs out of time, writes.
KINDS = ('newest_review', 'last_run', 'resume')


def failing_last(**kwargs) -> dict:
    entries = kwargs['Entries']
    return permanent_failure_response(entries[-1]['Id'], 'lost', success_ids=tuple(e['Id'] for e in entries[:-1]))


def run(table: WatermarkTable, *, send=echo_batch_success) -> tuple[list[str], bool]:
    """One run of the four-page target that reads two pages and runs out of time (a cursor at page 3): the review
    texts the queue was sent, and whether the run raised."""
    sent: list[str] = []
    ticks = iter([True, True])  # (the target starts, page 2 is read, then no time is left)

    def queue(**kwargs) -> dict:
        sent.extend(json.loads(e['MessageBody'])['text'] for e in kwargs['Entries'])
        return send(**kwargs)

    with ingestor([target_config(max_pages='0')], table=table) as ingesting, \
            patch.object(handler, 'BrowserTab', return_value=RecordingTab(site())), \
            patch('_shared.base_ingestor.RAW_DATA_BUCKET', ''), patch('_shared.sqs_utils.metrics'):
        ingesting._has_time = lambda: next(ticks, False)
        ingesting._sqs.send_message_batch.side_effect = queue
        try:
            ingesting.run()
        except RuntimeError:
            return sent, True
    return sent, False


def moved(table: WatermarkTable) -> dict[str, bool]:
    """Which of the target's watermarks the run wrote: each kind, and its page marks."""
    return {**{kind: wm(f'target_t1_{kind}') in table.values for kind in KINDS},
            'page marks': any('_page_' in key for key in table.values)}


def test_a_failed_send_moves_none_of_the_targets_watermarks_and_the_next_run_reads_its_reviews_again():
    table = WatermarkTable()
    first, raised = run(table, send=failing_last)
    assert (first, raised, moved(table)) == (
        ['p1 a', 'p1 b', 'p2 a', 'p2 b'], True, dict.fromkeys([*KINDS, 'page marks'], False))
    again, raised = run(table)
    assert (again, raised, json.loads(table.values[wm('target_t1_resume')])) == (
        ['p1 a', 'p1 b', 'p2 a', 'p2 b'], False, {'url': PAGES[2], 'page': 2, 'reviews': 4})


def test_a_run_that_sends_its_reviews_moves_them_all():
    table = WatermarkTable()
    run(table)
    assert moved(table) == dict.fromkeys([*KINDS, 'page marks'], True)
