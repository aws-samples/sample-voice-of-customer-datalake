"""The benchmark's shapes the skills store shares (8.00.00, G249): a case's id and how many cases one benchmark runs.

Kept apart from ``skills/model.py`` (which imports them from here) so the benchmark's runner ships in the agents' images
with the standard library and the workspace id's text only: a coach's proposed version is measured in a session of its
own (runtime/harness/benchmark_cmd.py), where no skills store, bus or model allowlist is.
"""
from __future__ import annotations

import re
from typing import Final

from shared.workspace_ids import WORKSPACE_ID_TEXT

#: A benchmark case's id (``voc-bench/1``, cases.py; a connection's own too, connection_cases.py): lower case letters,
#: digits and hyphens, at most 63, the same shape as a workspace id (bus/schema.py ``WS``, which a test holds equal).
CASE_ID: Final = re.compile(rf'(?:[a-z0-9][a-z0-9-]{{0,62}}|{WORKSPACE_ID_TEXT})\Z')
#: The cases one recorded benchmark names at most.
MAX_BENCHMARK_CASES: Final = 100
