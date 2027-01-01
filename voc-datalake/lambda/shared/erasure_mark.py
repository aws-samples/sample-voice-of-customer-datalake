"""The mark an erasure leaves on a row it changed (8.00.00): one attribute name for every writer and reader of it.

The brief's redaction (shared/brief_redaction.py ``MARK_FIELD``, through shared/briefing_store.py ``ERASED_FIELD``),
the citation index (shared/review_citations.py), every lineage pass (jobs/retention/lineage.py) and a document's save,
which keeps the mark a pass set meanwhile (shared/document_history.py). A leaf, importing nothing of the platform, so
a module whose import graph must stay small takes it: document_history.py is in the projects API's graph, whose row
families lambda/api/test/test_projects_write_families.py holds to the role's grant.
"""
from __future__ import annotations

from typing import Final

ERASED_MARK_FIELD: Final = 'erased_evidence'
