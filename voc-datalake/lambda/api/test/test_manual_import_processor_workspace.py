"""A workspace's paste is parsed in that workspace (8.00.00; docs/multi-workspace.md, "Cost per workspace"): the job
row the server wrote names it (manual_import_handler.py ``workspace_payload``), so the parse runs that workspace's
AI-model picks (shared/model_config.py ``settings_workspace``) and is counted to it (shared/usage_meter.py); a job
naming none is the deployment's, as before; a malformed name is refused, never parsed as the deployment's."""
import json
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from shared import model_config, usage_meter
from shared.test.deployment_tables import empty_deployment_tables  # noqa: F401 - a fixture, by its name

pytestmark = pytest.mark.usefixtures('empty_deployment_tables')

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
#: The model the stand-in data path serves (any allowlisted id: the walk itself is not under test here).
MODEL = 'global.anthropic.claude-haiku-5-5'
JOB = {'raw_text': 'Great product! 5 stars. - Example Air traveller', 'source_origin': 'g2'}
ANSWER = {'body': MagicMock(read=lambda: json.dumps({
    'content': [{'type': 'text', 'text': '{"reviews": [], "unparsed_sections": []}'}]}).encode())}


@pytest.fixture(autouse=True)
def _fresh_attribution():
    usage_meter.reset()
    yield
    usage_meter.reset()


def _parse(job: dict[str, Any]) -> tuple[list[tuple[str, str | None]], MagicMock, MagicMock]:
    """Process ``job``; the scope each model call ran in (its attribution, whose picks it reads), the table and
    Bedrock."""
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
        process_job('job-1')
    return seen, table, bedrock


def _status(table: MagicMock) -> str:
    return table.update_item.call_args.kwargs['ExpressionAttributeValues'][':status']


def test_a_workspaces_paste_is_parsed_with_its_picks_and_counted_to_it():
    seen, table, _bedrock = _parse({**JOB, 'workspace_id': WS})
    assert (seen, _status(table)) == ([(WS, WS)], 'completed')


def test_the_deployments_paste_is_parsed_as_before():
    seen, table, _bedrock = _parse(JOB)
    assert (seen, _status(table)) == ([(usage_meter.DEPLOYMENT, None)], 'completed')


@pytest.mark.parametrize('named', [None, '', 'ws_short', 'DEPLOYMENT'])
def test_a_job_naming_no_valid_workspace_is_refused_never_parsed_as_the_deployments(named):
    seen, table, bedrock = _parse({**JOB, 'workspace_id': named})
    assert (seen, bedrock.invoke_model.call_count, _status(table)) == ([], 0, 'failed')
