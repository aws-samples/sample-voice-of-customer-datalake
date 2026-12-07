---
item: 7.424.01
change: exemption all no-behaviour cacb53e489af
proposed_by: voc-lead/t24
reviewer: voc-eval/248
sha: 78db8383a
tree: fec66c024745b916069af4747e3ebaeb56e71661
---

## Reasons

Agreed. Reviewed by voc-eval for voc-eval2, whose session was not running. The reason's digest is cacb53e489af. No person or deployment sees a change, so no unit, e2e or regression test of the product could observe it. Tests only, read against its commit: test_mutmut_run_lines.py's setup (the test now runs wherever pytest starts, voc-eval's 18:36 red), and the version records; no product file changes. Its test targets tooling (scripts/mutmut_run.py) outside the gate's product roots, so it stays an unregistered guard.
