---
item: 7.596.00
change: exemption e2e no-user-flow 698c72617671
proposed_by: voc-mp-d/author
reviewer: voc-eval/248
sha: 3659d1933
tree: 0201ea9e46c1cc3c243802e1cf5e74e928fb92a2
---

## Reasons

Agreed. The reason's digest is 698c72617671. 7.596.00 changes an operator's script run by hand from a checkout: M1's dry run
(scripts/workspaces/migrate_default.py), run again by M3 under its own freeze, leaves out the queue of an intake that
holds its own mail. No page, route or answer the web app reaches changes (no frontend source; only the versions), and no
dev mock or e2e fixture runs M1, so there is no user flow to test in a browser. Its 13 registered tests are recorded at
this train, the ten on M1's real script over injected readers and the guard's three (the release M1 trusts, this
checkout, the intake's freeze read first), each red in the test function on a break of its rule (my pre-judges at
549e00b61 and 19f9ca429).

Judged on voc-lead's train 63 commit 3659d1933 (tree 0201ea9e), in a scratch tree made equal to it.
