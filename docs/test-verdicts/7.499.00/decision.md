---
item: 7.499.00
change: kind feature -> fix
proposed_by: voc-mp-i/author
reviewer: voc-eval/248
sha: 740b2ee67
tree: 1b6b4f4fa64ff5445b17c40386d4edb929c7b4f9
---

## Reasons

The D5 bug row 7.498.00 named and the owner decided (2026-12-08, option C): an erasure by email did not take the person off an ended engineering run history (started_by, RUNLOG# actors, the board people). The fix de-identifies the person id only, with an attribute-pinned Query and UpdateItem in the engineering policy, no deletes. No route or row kind is new; the erasure panel shows two new counters, but an erasure job runs in voc-retention, which no e2e reaches (the dev mock serves the jobs rows as written), so the panel display is pinned by the new vitest file and there is no e2e to write; the four registered tests are its regression tests, red on e9a0a310c.

Agreed. Read against 04646c966: it closes the D5 bug row 7.498.00 named and the owner decided (option C): an ended engineering run's history no longer names the person; its unit tests go red with that de-identification reverted. So fix.
