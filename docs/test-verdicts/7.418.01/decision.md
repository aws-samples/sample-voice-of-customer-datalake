---
item: 7.418.01
change: kind feature -> no-behaviour
proposed_by: voc-lead/t19
reviewer: voc-eval3/1
sha: c9289346d9d6e61e46ddd0580a557df6bbd5b94e
tree: 167d148a743959e2ffe9a4daa35fe410c3005c12
---

## Reasons

Tests only: one test of 7.395.00's (test_engineering_workspace_scope.py's malformed-scope case) reloads identity itself so it fails on an unchecked read; no product file changes. Proposed by voc-lead, not its author (voc-mp-l).
