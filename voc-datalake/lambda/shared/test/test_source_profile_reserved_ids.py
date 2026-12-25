"""A source profile cannot be added under the id of a whole-file folder (TENETS.md D5; shared/source_profiles.py).

``csv_upload/`` and ``json_upload/`` under a raw root hold whole-file uploads (shared/retention.py
``whole_upload_key``): a new source with one of those ids would archive its items' own copies beside them. A profile
already stored under one still loads, and a list that keeps it still saves (the PUT replaces the whole list), so no
deployment's settings get stuck.
"""
from unittest.mock import MagicMock

import pytest

from shared.source_profiles import load_source_profiles, validate_source_profiles


def test_a_source_profile_named_csv_upload_is_refused_on_save():
    with pytest.raises(ValueError, match='reserved'):
        validate_source_profiles([{'id': 'csv_upload'}], [])


def test_a_source_profile_named_json_upload_is_refused_on_save():
    with pytest.raises(ValueError, match='reserved'):
        validate_source_profiles([{'id': 'json_upload'}], [])


def test_a_new_reserved_id_is_refused_with_what_to_do():
    with pytest.raises(ValueError, match='choose another id'):
        validate_source_profiles([{'id': 'web'}, {'id': 'csv_upload'}], [], stored_ids={'web'})


def test_a_list_that_already_holds_a_reserved_id_saves():
    saved = validate_source_profiles([{'id': 'csv_upload'}, {'id': 'web'}], [], stored_ids={'csv_upload'})
    assert [profile['id'] for profile in saved] == ['csv_upload', 'web']


def test_a_stored_profile_named_csv_upload_still_loads():
    table = MagicMock()
    table.get_item.return_value = {'Item': {'pk': 'SETTINGS#sources', 'sk': 'config',
                                            'sources': [{'id': 'csv_upload'}]}}
    assert [profile['id'] for profile in load_source_profiles(table)] == ['csv_upload']


def test_a_source_profile_named_asks_is_refused_on_save_its_partition_holding_the_erasures_records():
    """7.327.00's follow-up: ``AUDIT#tombstone#asks`` holds an erasure's records of the asks it cleared, so a new
    source of that id would keep its items' tombstones beside them."""
    with pytest.raises(ValueError, match=r'''^Source "asks": this id is reserved for the platform's own records; '''
                                         r'choose another id$'):
        validate_source_profiles([{'id': 'asks'}], [])


def test_a_list_that_already_holds_a_profile_named_asks_saves():
    saved = validate_source_profiles([{'id': 'asks'}, {'id': 'web'}], [], stored_ids={'asks'})
    assert [profile['id'] for profile in saved] == ['asks', 'web']


def test_the_paste_and_form_sources_stay_saveable():
    saved = validate_source_profiles([{'id': 'manual_import'}, {'id': 'feedback_form'}], [])
    assert [profile['id'] for profile in saved] == ['manual_import', 'feedback_form']


#: 7.338.00's follow-up: the other sources the erasure, retention and delete jobs file their own records under.
JOB_RECORD_SOURCES = ('participant', 'memory', 'agent_memory_person', 'workspace_projects', 'deployment_projects',
                      'workspace_members', 'prioritization', 'unknown', 'migration_saved_links')


@pytest.mark.parametrize('source_id', JOB_RECORD_SOURCES)
def test_a_source_profile_named_after_a_jobs_record_source_is_refused_on_save(source_id):
    """``AUDIT#tombstone#<id>`` holds that job's records, so a new source of that id would keep its items' tombstones
    beside them, as ``asks`` would have."""
    with pytest.raises(ValueError, match=rf'''^Source "{source_id}": this id is reserved for the platform's own '''
                                         r'records; choose another id$'):
        validate_source_profiles([{'id': source_id}], [])


@pytest.mark.parametrize('source_id', JOB_RECORD_SOURCES)
def test_a_list_that_already_holds_a_jobs_record_source_saves(source_id):
    saved = validate_source_profiles([{'id': source_id}, {'id': 'web'}], [], stored_ids={source_id})
    assert [profile['id'] for profile in saved] == [source_id, 'web']


def test_every_source_a_job_files_its_records_under_is_reserved():
    """Each writer's own literal (the code, not a list typed twice): the participants' asks and people, the workspace
    delete's memories, the agents' memory, the projects walk (and its pins), the memberships, the ballots and an item
    with no source."""
    from engineering.agent_memory import erasure as agent_memory_erasure
    from jobs.retention import board_ballots, members, participants, project_people, saved_links
    from jobs.workspace_delete import sweeps
    from shared import participants_erasure
    from shared.retention import UNKNOWN_SOURCE
    from shared.source_profiles import RECORD_SOURCE_IDS

    prefix = 'AUDIT#tombstone#'
    written = {participants.ASKS_SOURCE, participants_erasure.TOMBSTONE_PK.removeprefix(prefix), sweeps.STORE_MEMORY,
               agent_memory_erasure.TOMBSTONE_PK.removeprefix(prefix), project_people.STORE_PROJECTS,
               project_people.STORE_DEPLOYMENT_PROJECTS, members.STORE_MEMBERS, board_ballots.SOURCE, UNKNOWN_SOURCE,
               saved_links.STORE_SAVED_LINKS}
    assert (sorted(written - RECORD_SOURCE_IDS), sorted(written)) == ([], sorted({'asks', *JOB_RECORD_SOURCES}))


def test_an_apps_own_record_sources_stay_saveable_profiles_and_are_reserved_for_scrapers():
    """``feature_requests`` (the boards: an admin opts in to their raw copies by saving that profile) and
    ``feedback_form`` (the form) are an app's own source: its profile stays saveable, a scraper may not take it."""
    from jobs.retention import boards, form_tests
    from shared.source_profiles import APP_RECORD_SOURCES, reserved_source_use

    saved = validate_source_profiles([{'id': 'feature_requests'}, {'id': 'feedback_form'}], [])
    assert [profile['id'] for profile in saved] == ['feature_requests', 'feedback_form']
    assert set(APP_RECORD_SOURCES) == {boards.BOARDS_SOURCE, form_tests.FEEDBACK_FORM_SOURCE}
    assert [reserved_source_use(source_id, scraper=True) for source_id in APP_RECORD_SOURCES] == [
        'the feedback boards', 'the feedback form']
    assert [reserved_source_use(source_id) for source_id in APP_RECORD_SOURCES] == [None, None]
