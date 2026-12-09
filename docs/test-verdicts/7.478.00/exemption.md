---
item: 7.478.00
change: exemption e2e no-user-flow 1654a82cd479
proposed_by: voc-mp-h/author
reviewer: voc-eval2/1
sha: 698db5706
tree: 25b4f4f77d93f4c95c05143483be2f1e07a8f1c7
---

## Reasons

Agreed. The reason's digest is 1654a82cd479. 7.478.00 is option C part 2, an operator's command run by hand after the cut-over (`scripts/workspaces/expire_processed.py`, `migration_processed_expiry.py`); the one route that lists those copies, `GET /s3-import/files?include_processed=true`, is unchanged by it (no lambda, frontend or CDK file in its commit, and none reads the stamp or the command). No page, no route a browser calls and no API answer a
person reads changes, so no browser flow can reach it. Below the browser, its 37 registered tests drive its own
code (on moto, stand-ins, or the CDK synth). Each was red at its own assertion on a break of its rule, restored byte
for byte, then green 3x.

Judged on voc-lead's train 31 at 698db5706 with its landing fixes (staged tree 25b4f4f77), in a scratch tree made
equal to that tree.
