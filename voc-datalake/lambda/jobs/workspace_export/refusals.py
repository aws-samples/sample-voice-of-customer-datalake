"""Why a workspace export stops before it is complete (``ExportRefused``), and the sentences it says so with.

Its own module (8.00.00, G113) so a source module (plans.py) raises it without importing entities.py, which imports
every source; entities.py re-exports it for the handler."""
from __future__ import annotations

from typing import Final

__all__ = ['PLANS_BACKFILL_PENDING', 'ExportRefused']


class ExportRefused(RuntimeError):
    """The export cannot be made complete; its message names no row and says what to do (the job row's error)."""


#: (8.00.00, G113) While the deployment's plans backfill has not written its mark (shared/plans_store.py
#: ``BACKFILL_MARK``): plans approved before 7.617.00 may be in no registry, so the export stops instead of leaving
#: them out (plans.py).
PLANS_BACKFILL_PENDING: Final = (
    'Plans approved in this workspace before 7.617.00 are not all listed yet: the deployment\'s plans backfill, which '
    'voc-retention runs on its own within a day or two of the upgrade, has not finished. Export again after it has.')
