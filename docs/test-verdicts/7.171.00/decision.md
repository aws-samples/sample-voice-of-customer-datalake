---
item: 7.171.00
change: kind feature -> fix
proposed_by: voc-mp-c/author
reviewer: voc-eval/70
sha: 043101f10
tree: 3e63e0aea23368effd68f4bdead82aa35ed1f0e8
---

## Reasons

A bug fix (no new route or resource): 7.147.00's erasure by email rewrote the scoring setup's 'last saved by' label of any colleague who shares the erased person's name, on every board the deployment's erasure walks, another person's actor record (D4). The setup now keeps its editor's sub (CONFIG.updated_by_sub, never shown) and an erasure rewrites a setup only by it; a label saved before, a name only, is never rewritten: when it matches, it is listed on the job's review list for an admin. Its regression tests in test_board_ballots.py (two same-named accounts, only the sub-matched setup changes; a namesake's legacy label unchanged and listed; the person's own legacy label listed, not rewritten) fail on the code before it.
