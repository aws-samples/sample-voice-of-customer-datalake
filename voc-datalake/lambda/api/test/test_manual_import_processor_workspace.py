"""A workspace's paste is parsed in that workspace (8.00.00; docs/multi-workspace.md, "Cost per workspace"): the job
row the server wrote names it (manual_import_handler.py ``workspace_payload``), so the parse runs that workspace's
AI-model picks (shared/model_config.py ``settings_workspace``) and is counted to it (shared/usage_meter.py); a job
naming none is the deployment's, as before; a malformed name is refused, never parsed as the deployment's. Since
8.00.00 (G7) the job row is in the workspace's own partition, ``WS#{ws}#MANUAL_IMPORT`` / ``JOB#{job}``
(shared/manual_import_jobs.py), which the invoke names: a job read there that names another place is refused too."""
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from manual_import_fixtures import empty_parse_answer

from shared import model_config, usage_meter
from shared.test.deployment_tables import empty_deployment_tables  # noqa: F401 - a fixture, by its name
from shared.ws_repo import WorkspaceScope

pytestmark = pytest.mark.usefixtures('empty_deployment_tables')

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
#: The model the stand-in data path serves (any allowlisted id: the walk itself is not under test here).
MODEL = 'global.anthropic.claude-haiku-5-5'
JOB = {'raw_text': 'Great product! 5 stars. - Example Air traveller', 'source_origin': 'g2'}
ANSWER = empty_parse_answer()


@pytest.fixture(autouse=True)
def _fresh_attribution():
    usage_meter.reset()
    yield
    usage_meter.reset()


def _parse(job: dict[str, Any], scope: WorkspaceScope | None = None) -> tuple[list[tuple[str, str | None]], MagicMock,
                                                                             MagicMock]:
    """Process ``job`` as the invoke naming ``scope`` hands it over; the scope each model call ran in (its
    attribution, whose picks it reads), the table and Bedrock."""
    seen: list[tuple[str, str | None]] = []

    def walked(_surface: str, attempt: Any) -> tuple[str, Any]:
        seen.append((usage_meter.current_attribution(), model_config.settings_workspace()))
        return MODEL, attempt(MODEL)

    with patch('manual_import_processor.aggregates_table') as table, \
            patch('manual_import_processor.bedrock') as bedrock, \
            patch('manual_import_processor.run_on_data_path', side_effect=walked), \
            patch('manual_import_processor.job_notices'):
        table.get_item.return_value = {'Item': job}
        bedrock.invoke_model.return_value = ANSWER
        from manual_import_processor import process_job
        process_job('job-1', scope)
    return seen, table, bedrock


def _status(table: MagicMock) -> str:
    return table.update_item.call_args.kwargs['ExpressionAttributeValues'][':status']


def test_a_workspaces_paste_is_parsed_with_its_picks_and_counted_to_it():
    seen, table, _bedrock = _parse({**JOB, 'workspace_id': WS}, WorkspaceScope(WS))
    assert (seen, _status(table)) == ([(WS, WS)], 'completed')


def test_a_workspaces_job_is_read_and_written_in_its_own_partition_only():
    """G7: never the deployment-wide ``MANUAL_IMPORT#{job}`` row (its pasted text stays in the workspace)."""
    _seen, table, _bedrock = _parse({**JOB, 'workspace_id': WS}, WorkspaceScope(WS))
    key = {'pk': f'WS#{WS}#MANUAL_IMPORT', 'sk': 'JOB#job-1'}
    assert [call.kwargs['Key'] for call in table.get_item.call_args_list] == [key]
    assert {str(call.kwargs['Key']) for call in table.update_item.call_args_list} == {str(key)}


def test_a_job_read_in_a_workspace_that_names_another_place_is_refused():
    # (the deployment's row, or another workspace's, can never be at this key: a row that says so is not parsed)
    for named in ({}, {'workspace_id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'}):
        seen, table, bedrock = _parse({**JOB, **named}, WorkspaceScope(WS))
        assert (seen, bedrock.invoke_model.call_count, _status(table)) == ([], 0, 'failed')


def test_the_deployments_paste_is_parsed_as_before():
    seen, table, _bedrock = _parse(JOB)
    assert (seen, _status(table)) == ([(usage_meter.DEPLOYMENT, None)], 'completed')


@pytest.mark.parametrize('named', [None, '', 'ws_short', 'DEPLOYMENT'])
def test_a_job_naming_no_valid_workspace_is_refused_never_parsed_as_the_deployments(named):
    seen, table, bedrock = _parse({**JOB, 'workspace_id': named})
    assert (seen, bedrock.invoke_model.call_count, _status(table)) == ([], 0, 'failed')


def test_the_handler_hands_the_invokes_workspace_to_the_job_and_refuses_a_malformed_one(lambda_context):
    import manual_import_processor as mip
    with patch.object(mip, 'process_job') as process:
        mip.lambda_handler({'job_id': 'job-1', 'workspace_id': WS}, lambda_context)
        mip.lambda_handler({'job_id': 'job-2'}, lambda_context)
    assert [call.args for call in process.call_args_list] == [('job-1', WorkspaceScope(WS)), ('job-2', None)]
    with patch.object(mip, 'process_job') as process, pytest.raises(mip.ValidationError):
        mip.lambda_handler({'job_id': 'job-3', 'workspace_id': 'ws_short'}, lambda_context)
    assert process.call_count == 0
