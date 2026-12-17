"""(7.612.00) The final go's gate reads' shared fixtures: the judged tree, the run's prefix and the task's commit path,
a gate runner's record and a finding as the fakes' store holds them, a ``read_findings`` page's first words, a
``read_findings`` call and the readers of a DATA block and of its answer, for the gate read tests
(test_engineering_issue_gate_tools.py, test_engineering_gate_reads_paged.py, test_engineering_gate_go_reads.py), so
none of them takes a gate fixture from another test module. Its own module, beside harness_fakes (which most of the
harness tests import): a registered test's digest holds the modules it imports (docs/feature-tests/README.md), so an
edit here moves only the gate read tests' entries. Not engineering/quality_gate/test/gate_fakes.py, the quality
gate's own fakes."""
from __future__ import annotations

import json
from typing import Any

from engineering.runtime.test.harness_fakes import HARNESS_COMMIT, RUN_ID

#: The tree a final go judges (its checkout's, ``AgentContext.gate_tree``).
TREE = 'e' * 40
#: The run's prefix in the workspace bucket.
BASE = f'ws/default/runs/{RUN_ID}'
#: The path at the task's commit under an agent's folder (``<BASE>/<agent>/<AT>/…``).
AT = f'commits/{HARNESS_COMMIT}'
#: A gate runner's GO record of ``TREE``.
RECORD = {'schema': 'voc-gate-record/1', 'verdict': 'GO', 'tree_hash': TREE, 'packs': ['python'], 'rounds': [],
          'stop_reason': '', 'tool_versions': {}}
#: A blocking finding, as a reviewer's shard holds it.
FINDING = {'schema': 'voc-finding/1', 'file': 'calc.py', 'line': 3, 'severity': 'blocking', 'rule': 'r',
           'title': 'floors', 'evidence': 'uses //'}
#: A ``read_findings`` page's first words (its page line).
HEAD = 'The blocking findings at this commit:'


def data_block(text: str) -> str:
    """A DATA block's body (the lines between its first and its last)."""
    return text.split('\n', 1)[1].rsplit('\n', 1)[0]


def read_findings(w: Any, page: int = 1) -> Any:
    """A session's ``read_findings`` of ``page``: its answer."""
    return w.session.tools.call('read_findings', {'page': page})


def rows(read: Any) -> list[dict[str, Any]]:
    """A ``read_findings`` page's findings (the DATA block between its page line and its next-page line)."""
    return json.loads(data_block('\n'.join(read.text.split('\n')[1:-1])))


def every_row(w: Any) -> tuple[list[dict[str, Any]], str]:
    """Every page of ``read_findings``, read in turn to its last, and their findings together; with what stopped the
    reading short ('' when the last page was read): a refusal's text, or a page off the paged shape."""
    found: list[dict[str, Any]] = []
    for page in range(1, 1_001):   # (past any cap of pages; a literal, so the helper reads on code without one)
        read = read_findings(w, page)
        if read.error or not read.text.startswith(f'{HEAD} page {page} of '):
            return found, read.text[:300]
        found += rows(read)
        if read.text.endswith('(the last page)'):
            return found, ''
    return found, 'no last page'
