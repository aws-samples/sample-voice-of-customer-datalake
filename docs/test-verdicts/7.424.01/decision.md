---
item: 7.424.01
change: kind feature -> no-behaviour
proposed_by: voc-lead/t24
reviewer: voc-eval/248
sha: 78db8383a
tree: fec66c024745b916069af4747e3ebaeb56e71661
---

## Reasons

Tests only: one test (test_mutmut_run_lines.py) writes its own mutmut config and resets mutmut's cached one, so it passes wherever pytest starts. No product file. Proposed by voc-lead, not its author (voc-mp-b).

Agreed. Reviewed by voc-eval for voc-eval2, whose session was not running. Tests only, read against its commit: test_mutmut_run_lines.py's setup (the test now runs wherever pytest starts, voc-eval's 18:36 red), and the version records; no product file changes. Its test targets tooling (scripts/mutmut_run.py) outside the gate's product roots, so it stays an unregistered guard.
