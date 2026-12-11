"""What a failed read of a deployment project's META says (7.564.00, pinned in 7.565.00).

shared/project_writes.py ``deployment_project_live`` reads the project's ``META`` for two callers: the agents API's PRD
check (agents_handler.py ``_require_deployment_prd``) and the participant link writers (shared/engagement_identity.py
``deployment_project_stands``). A failed read logs one line for both, "Project read failed", and answers a 500 naming
what it was checking: "the PRD" for the agents API, "the project" for a link POST or a promote. Never an answer. Each
case goes through its real caller.
"""
from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError

import agents_handler
from shared import engagement_identity, gate_reads
from shared.exceptions import ServiceError

THROTTLED = ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}}, 'GetItem')


def _failing_table() -> MagicMock:
    table = MagicMock()
    table.get_item.side_effect = THROTTLED
    return table


def test_the_agents_apis_prd_check_still_names_the_prd():
    with patch.object(agents_handler, 'get_projects_table', return_value=_failing_table()), \
            patch.object(gate_reads.logger, 'exception') as logged, \
            pytest.raises(ServiceError, match=r'^Could not check the PRD\. Please retry\.$'):
        agents_handler._require_deployment_prd({'project_id': 'proj_1'})
    logged.assert_called_once_with('Project read failed')


def test_a_link_writers_read_names_the_project():
    with patch.object(engagement_identity, 'get_projects_table', return_value=_failing_table()), \
            patch.object(gate_reads.logger, 'exception') as logged, \
            pytest.raises(ServiceError, match=r'^Could not check the project\. Please retry\.$'):
        engagement_identity.deployment_project_stands('proj_1')
    logged.assert_called_once_with('Project read failed')
