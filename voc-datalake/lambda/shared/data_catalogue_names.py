"""
The data catalogue's dataset names (docs/data-catalogue.md), apart from the catalogues themselves.

A leaf module: the catalogue modules read the release at import (silver_provenance's ``APP_VERSION``), which the MCP
endpoint does not carry, so the endpoint's ``get_feedback_catalogue`` tool (shared/mcp_global_tools_work.py) names
the datasets from here and the route (shared/data_catalogue.py) serves them.
"""
from typing import Final

__all__ = ['DATASETS']

#: Every dataset beside the feedback item's, in the order the route's 400 names them (``dataset`` imports each one's
#: module).
DATASETS: Final = ('projects', 'documents', 'personas', 'aggregates', 'settings', 'jobs', 'audit')
