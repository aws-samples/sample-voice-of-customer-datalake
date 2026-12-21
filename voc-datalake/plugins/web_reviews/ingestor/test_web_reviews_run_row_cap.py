"""Web reviews' run row: a set-aside line past its 20 errors is counted on the last line, never lost unseen (7.625.00,
voc-lead's 14:17 gap 1)."""
from unittest.mock import patch

from test_web_reviews_handler import ingestor

from _shared.set_aside_lines import more_set_aside


def aside(n: int) -> str:
    return f'r{n}: set aside, SQS refused it (MessageTooLong); its raw object: raw/web_reviews/r{n}.json'


def completed_row(lines: int) -> dict:
    """The completed run row of a run that set *lines* items aside."""
    from web_reviews.ingestor.handler import MAX_RUN_ERRORS

    rows: list[dict] = []
    with ingestor([]) as instance:
        for n in range(lines):
            instance.report_set_aside(aside(n))
        with patch('_shared.base_ingestor.BaseIngestor._update_source_run_status', lambda _self, row: rows.append(row)):
            instance._update_source_run_status({'status': 'completed'})
    assert MAX_RUN_ERRORS == 20
    return rows[-1]


def test_past_its_cap_the_last_line_counts_the_ones_left_out():
    errors = completed_row(23)['errors']
    assert (len(errors), errors[-1], errors[0]) == (21, more_set_aside(3), aside(0))


def test_within_its_cap_each_is_named():
    assert completed_row(3)['errors'] == [aside(0), aside(1), aside(2)]
