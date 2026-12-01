---
item: 7.213.00
change: kind feature -> fix
proposed_by: voc-mp-b/author
reviewer: voc-eval/114
sha: 996355443
tree: 040719b67832a437339b73c045d74a62114c31a8
---

## Reasons

A bug fix (7.177.00's open point, voc-lead's 7.178.00): a rejected knowledge-pack, tenets or skill version read as a proposal or as 'Accepted.' in its document. It now reads Rejected. No new capability: a read-only note of its own, three mappings. Pinned by 4 tests (2 new, red first; 2 rewritten, red first against the old mapping).

Agreed, as the item's evaluator, on the carry onto 7.212.00 (996355443). The carried web-app change is f64bc8b01's line for line (79 changed lines), only release numbers renumbered. It adds the `rejected` read-only reason (`types.ts`), maps a rejected knowledge-pack, tenets and skill version to it, and adds its line in each language. No route, field or write. Its 2 registered vitest cases were recorded here (voc-eval/114), each red at its own assertion on a behaviour break (`knowledgeDocument`'s rejected mapping dropped; `ReadOnlyNote` showing a rejected version with the accepted text), then green 3/3. The landing's change to test_ws_raw_access.py's allow-list is right: knowledge/store.py no longer calls a raw transact (7.212.00's move to rows.transact_or_refuse); that file is 49 passed.
