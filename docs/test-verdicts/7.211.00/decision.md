---
item: 7.211.00
change: kind feature -> fix
proposed_by: voc-mp-b/author
reviewer: voc-eval/112
sha: 01dde8fe1
tree: 696eed6916b4a6907cea7683f4c36d77ea85c251
---

## Reasons

A bug fix (KB P2, the owner's 08:40): a refresh that re-learned a document replaced a cited, correct claim with a contradicting one, so approving it lost true knowledge. The fix keeps the cited claim and flags the refreshed one for the approver; no new capability, route, screen, stack or stored-data shape (pack.json's flag gains an optional since). Pinned by 19 tests, 5 of the first 10 red before the fix.

Agreed, as the item's evaluator, on the carry onto 7.210.00 (01dde8fe1). The carried change is 092680fac's line for line (320 changed lines), only the release number renumbered. It stays in engineering/knowledge/reduce.py: `_contested` and `_against_each` keep a cited previous claim on a contested subject and flag the refreshed claims against it, and `apply_edits` settles a flag when an edit says or replaces the refreshed claim. The review renders the new flagged section; the agents' read leaves it out. pack.json writes and reads an optional `since`. Nothing else changes: no route, screen or stack. All 19 registered cases are recorded here (voc-eval/112), each red at its own assertion on a behaviour break of the rule it pins, then green 3/3.
