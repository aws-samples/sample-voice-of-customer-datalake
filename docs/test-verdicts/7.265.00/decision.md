---
item: 7.265.00
change: kind feature -> no-behaviour
proposed_by: voc-mp-c/author
reviewer: voc-eval/178
sha: da51e2753
tree: d76486949a5d8a5f5dcf3e66de7f29e6af74c29d
---

## Reasons

Eval tooling only: the eval account's categories (account.ts), cases.json, case.ts's optional expect field (for a one-turn case) and one rubric rule in src/evals, which no deployed bundle reaches (src/handler.ts, src/plan-step/handler.ts, the voice relay). Pinned by categories-first.test.ts's six tests, red before the change.

Agreed. The carry's product files are account.ts, case.ts, cases.json and rubric.ts, all in src/evals; nothing outside that folder imports it (the two other mentions are comments), and the stream bundle's entry reaches nothing in it, so no deployed code changes; the baseline's template hashes move only with the version. Its six tests are accepted under this item, each red at its own assertion on its rule's break: the account with no categories, the no-categories case not flagged, a multi-turn categories-first case taken, and categories_first holding always, everywhere, or only with a card proposed. The no-behaviour kind still needs its `all no-behaviour` exemption to close the layers.
