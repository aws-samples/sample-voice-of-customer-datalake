"""How the projects switch's tests read the switch back (scripts/projects/switch_projects.py and the review
registries' backfill it requires)."""
from __future__ import annotations

from typing import Any

from shared import project_scope
from shared.project_keys import REVIEW_REGISTRIES_MARKER_KEY


def projects_switched(table: Any) -> bool:
    """Whether the switch row is current for the backfill's marker, both read strongly consistent (the check the
    operator's switch script makes; the Lambda reader ``projects_switched`` was removed in 8.00.00, G277)."""
    def item(key: dict[str, str]) -> object:
        return table.get_item(Key=dict(key), ConsistentRead=True).get('Item')
    return project_scope.switch_row_current(item(project_scope.SWITCH_KEY), item(REVIEW_REGISTRIES_MARKER_KEY))
