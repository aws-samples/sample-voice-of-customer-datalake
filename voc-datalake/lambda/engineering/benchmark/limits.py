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
#: (8.00.00, review engineering-12; the owner's decision #13) One case's token budget, per skill (benchmark/case_budget.py
#: ``CaseBudget``: a send goes only when its worst case fits): the input every send of the case reads, by each answer's
#: usage (a conversation is read again at each turn), and its output. The runtime admits a benchmark on its cases x 2
#: skills x this budget at the role model's price, plus its session's capped seconds (runtime/benchmark_wiring.py).
CASE_TOKENS_IN: Final = 1_500_000
CASE_TOKENS_OUT: Final = 96_000
