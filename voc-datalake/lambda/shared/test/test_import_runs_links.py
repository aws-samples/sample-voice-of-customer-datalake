"""The import history's ``links_queued`` (7.183.00, shared/import_runs.py): a CSV dataset upload's unchanged rows
whose link to the archived file was queued, kept on the run so it says what an erasure of their items will find;
absent (null in the view) for every other run, and never negative."""
from shared import import_runs
from shared.test.test_import_runs import _run, _written


def test_a_dataset_upload_keeps_its_queued_links_on_both_rows_and_answers_them() -> None:
    summary, detail = _written(_run(links_queued=250))
    assert (summary['links_queued'], detail['links_queued']) == (250, 250)
    assert import_runs.run_view(summary)['links_queued'] == 250


def test_any_other_run_has_none() -> None:
    summary, _detail = _written(_run())
    assert 'links_queued' not in summary
    assert import_runs.run_view(summary)['links_queued'] is None


def test_a_negative_count_is_never_written() -> None:
    summary, _detail = _written(_run(links_queued=-3))
    assert summary['links_queued'] == 0
