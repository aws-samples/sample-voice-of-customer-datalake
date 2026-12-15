---
item: 7.600.00
change: exemption unit no-behaviour a660227221d0
proposed_by: voc-lead/1
reviewer: voc-eval2/1
sha: 3659d1933
tree: 0201ea9e46c1cc3c243802e1cf5e74e928fb92a2
---

## Reasons

Agreed. The reason's digest is a660227221d0. 7.600.00 changes no product code: two dev-mock Playwright steps in
erasure-board-ballots.spec.ts and the mock's fixtures for them (frontend/mock-dimensions.js, two accounts), plus one
word of a comment in email_intake/handler.py. So there is no unit to test. Its e2e layer is the two steps, each recorded
at this train, red at its own expect on a break of the product line it proves (the erasure panel's held-runs and voice
sessions counters, erasureParts.tsx), then green 3 out of 3 on a fresh mock.

Judged on voc-lead's train 63 commit 3659d1933 (tree 0201ea9e), in a scratch tree made equal to it.
