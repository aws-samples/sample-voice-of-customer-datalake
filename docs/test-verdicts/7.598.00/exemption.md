---
item: 7.598.00
change: exemption e2e no-user-flow c49a9b08716a
proposed_by: voc-mp-d/author
reviewer: voc-eval2/1
sha: 2245904fa
tree: d96f0bc4e8a5d8a878c17bad9e3ba807f3cfbd9a
---

## Reasons

Agreed. The reason's digest is c49a9b08716a. 7.598.00 is a constant and a check in M3's operator script (scripts/workspaces/migrate_cutover.py) and a repository test over the CHANGELOG. No page, route or answer the web app reaches changes, and nothing runs at deploy or run time. So no user flow changes. Its nine tests are recorded at this train, each red at its own assertion on a break of its rule.

Judged on voc-lead's train 63 commit 2245904fa (tree d96f0bc4), in a scratch tree made equal to it.
