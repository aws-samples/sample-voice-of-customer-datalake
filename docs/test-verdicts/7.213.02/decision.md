---
item: 7.213.02
change: kind feature -> no-behaviour
proposed_by: voc-mp-b/author
reviewer: voc-eval/116
sha: f4f68aac1
tree: b9be0b355052d2658cb309eafe1f8b829ea633bd
---

## Reasons

Tests only: 7.213.02 adds three tests pinning knowledge-pack behaviour voc-eval found unpinned (16:40, 17:34): reduce.py's held_subjects condition, the store's folding of a rejection reason's whitespace, and the reject answer's and reads' rejected_by_name. No product code changes. Its review: the three tests, each red at its own assertion on its own break.

Agreed. Under voc-datalake, the staged change touches only three test files (each test appended, no existing test's body changed), the six version files and the stack baseline's four template hashes (Api, Core, Ingestion, Processing, which move with the version). Beyond those it changes only the CHANGELOG, the registry and this item's records. No product file changes, so the item adds or changes no behaviour. Its three tests are what the item delivers. Each one was judged and accepted on this tree, red at its own assertion on a one-line break of the rule it pins, then green 3/3:
- the held-subjects condition dropped from the reduce;
- the reason only trimmed, not folded;
- the reject answer without who rejected.
