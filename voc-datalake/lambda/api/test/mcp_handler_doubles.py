"""The global MCP handler on doubles, for the tests that drive ``mcp_global_handler`` with mocks instead of moto."""
from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from datetime import datetime
from typing import Any
from unittest.mock import MagicMock, patch

import mcp_global_handler as h


def admin_doubles(row: dict[str, Any], user: dict[str, Any]) -> tuple[MagicMock, MagicMock, MagicMock]:
    """``(projects, jobs, cognito)``: a token store holding ``row``, an audit table, and a directory answering
    ``user``, in the ``admins`` group."""
    projects, jobs, cognito = MagicMock(), MagicMock(), MagicMock()
    projects.get_item.return_value = {'Item': row}
    cognito.admin_get_user.return_value = user
    cognito.admin_list_groups_for_user.return_value = {'Groups': [{'GroupName': 'admins'}]}
    return projects, jobs, cognito


@contextmanager
def handler_on(projects: Any, jobs: Any, cognito: Any, call_domain: Any, now: datetime) -> Generator[None]:
    """The handler's token store, audit table, directory, domain calls and clock patched to these for the block."""
    with patch.object(h, 'get_projects_table', return_value=projects), \
            patch.object(h, 'get_jobs_table', return_value=jobs), \
            patch.object(h, '_cognito_client', return_value=cognito), \
            patch.object(h, 'call_domain', call_domain), patch.object(h, '_now', return_value=now):
        yield
