"""App reviews' run row: a set-aside line past its 20 warnings is counted, in this part and across a hand-off,
never lost unseen (7.625.00, voc-lead's 14:17 gap 1)."""
from types import SimpleNamespace
from typing import cast
from unittest.mock import patch

from models import IOSAppConfig

from _shared import app_reviews_parts as parts
from _shared.app_reviews_utils import MAX_RUN_WARNINGS
from _shared.set_aside_lines import more_set_aside
from _shared.test.ingestor_fixtures import offline_ingestor_construction
from app_reviews_ios.ingestor.handler import IOSAppReviewsIngestor


def aside(n: int) -> str:
    return f'r{n}: set aside, SQS refused it (MessageTooLong); its raw object: raw/x/r{n}.json'


class TestAppReviewsIngestor:
    def ingestor(self):
        with offline_ingestor_construction():
            instance = IOSAppReviewsIngestor(None)
        return instance, MAX_RUN_WARNINGS

    def test_past_its_warnings_cap_a_set_aside_line_is_counted_on_the_row(self):
        instance, cap = self.ingestor()
        for n in range(cap + 3):
            instance.report_set_aside(aside(n))
        rows: list[dict] = []
        with patch('_shared.base_ingestor.BaseIngestor._update_source_run_status', lambda _self, row: rows.append(row)):
            instance._update_source_run_status({'status': 'completed', 'items_found': 0})
        assert (len(rows[-1]['errors']), rows[-1]['errors'][-1]) == (cap + 1, more_set_aside(3))

    def test_a_hand_off_counts_the_set_aside_lines_it_cuts(self):
        instance, cap = self.ingestor()
        for n in range(cap + 2):
            instance.report_set_aside(aside(n))
        sent: list[dict] = []
        with patch.object(type(instance), 'app_identifier', lambda _self, _app: 'a1'), \
                patch.object(parts, 'start_next_part', sent.append), \
                patch('_shared.base_ingestor.BaseIngestor._update_source_run_status', lambda _self, _row: None):
            instance.pending_apps = [cast(IOSAppConfig, SimpleNamespace(name='App'))]
            instance._continue_in_next_part(0)
        carried = sent[0][parts.CONTINUATION_KEY]
        assert (len(carried['warnings']), carried['set_aside_unlisted']) == (cap - 1, 3)
