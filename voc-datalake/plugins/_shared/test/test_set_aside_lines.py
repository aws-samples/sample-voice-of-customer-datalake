"""A set-aside line past a run row's cap is counted, never lost unseen (7.625.00, voc-lead's 14:17 gap 1): web reviews'
20 errors and app reviews' 20 warnings, across parts, end with the base's own "and N more set aside"."""
from _shared import app_reviews_parts as parts
from _shared.set_aside_lines import listed, more_set_aside


def aside(n: int) -> str:
    return f'r{n}: set aside, SQS refused it (MessageTooLong); its raw object: raw/x/r{n}.json'


def dropped(n: int) -> str:
    return f'r{n}: dropped, SQS refused it (InvalidMessageContents) on 3 runs in a row; no raw copy was kept'


class TestListed:
    def test_within_the_cap_it_is_unchanged(self):
        assert listed(['a', aside(1)], 3) == ['a', aside(1)]

    def test_set_aside_lines_past_the_cap_are_counted_on_the_last_line(self):
        lines = ['a', 'b', aside(1), dropped(2), aside(3)]
        assert listed(lines, 3) == ['a', 'b', aside(1), more_set_aside(2)]

    def test_other_lines_past_the_cap_are_left_out_as_before(self):
        assert listed(['a', 'b', 'c', 'd'], 3) == ['a', 'b', 'c']

    def test_at_exactly_the_cap_no_line_is_displaced_by_the_count(self):
        # (7.625.00's review: the count took the last slot, and a line that was not a set-aside one went uncounted)
        assert listed(['a', 'b', 'c'], 3, unlisted=2) == ['a', 'b', 'c', more_set_aside(2)]

    def test_the_ones_no_earlier_list_could_hold_are_added(self):
        assert listed(['a', 'b'], 3, unlisted=4) == ['a', 'b', more_set_aside(4)]

    def test_its_wording_is_the_bases(self):
        assert more_set_aside(3) == "and 3 more set aside (in the run's log)"


class TestAppReviewsParts:
    def test_a_completed_rows_set_aside_lines_past_the_cap_are_counted(self):
        warnings = [aside(n) for n in range(25)]
        row = parts.run_row_updates({'status': 'completed'}, parts.Carried(), warnings, 20, set_aside_unlisted=2)
        assert (len(row['errors']), row['errors'][-1]) == (21, more_set_aside(7))

    def test_the_count_rides_the_continuation_and_comes_back(self):
        event = parts.continuation_event(scope=None, execution_id=None, apps=[('a1', 'App')], items_found=1,
                                         warnings=['w'], part=2, set_aside_unlisted=5)
        assert parts.parse_continuation(event).set_aside_unlisted == 5

    def test_a_continuation_with_none_left_out_is_unchanged(self):
        event = parts.continuation_event(scope=None, execution_id=None, apps=[('a1', 'App')], items_found=1,
                                         warnings=['w'], part=2)
        assert ('set_aside_unlisted' in event[parts.CONTINUATION_KEY],
                parts.parse_continuation(event).set_aside_unlisted) == (False, 0)
