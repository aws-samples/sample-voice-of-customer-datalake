---
item: 7.219.00
change: kind feature -> plumbing
proposed_by: voc-mp-c/author
reviewer: voc-eval/125
sha: f3f39985c
tree: 27b6773b3f6ab25064d9f3f380e958c1b7bc031d
---

## Reasons

No behaviour change: the participants' stores and the library's keys lose their workspace default and every caller names its scope, the deployment's routes workspace=None (the same keys and calls as before: the engagement API passes no workspace); no route changes its answer and no stored key changes. The proof is the keyword guard (red on e60e59184's stores, green after) and the touched stores' tests unchanged in what they assert.

Agreed. The code is 27aef2922's; only its release numbers changed. I compared every changed product line under lambda/ (tests aside), with each dropped `= None` default and each added `workspace=` argument set aside. What is left is line wraps, docstrings, and one reshaping: `indexed_partitions` and `listed_chunk_partitions` take `workspace` keyword-only after the row. So workspace_delete/sweeps.py calls them through `lambda scope, row: f(row, workspace=scope)`, and `participants_index_pk` through `lambda scope: participants_index_pk(workspace=scope)`. Each passes the same scope and row as the old positional call. `remember_token`'s key now names `workspace=workspace`, which `require_deployment` has already held to None, so the key is the same. Every deployment call spells `workspace=None`, the default it took before, so no route's answer and no stored key changes: plumbing is the right kind.
