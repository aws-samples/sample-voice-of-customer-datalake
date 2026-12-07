---
item: 7.424.01
change: kind feature -> no-behaviour
proposed_by: voc-lead/t24
reviewer: 
sha: 
tree: 
---

## Reasons

Tests only: one test (test_mutmut_run_lines.py) writes its own mutmut config and resets mutmut's cached one, so it passes wherever pytest starts. No product file. Proposed by voc-lead, not its author (voc-mp-b).
