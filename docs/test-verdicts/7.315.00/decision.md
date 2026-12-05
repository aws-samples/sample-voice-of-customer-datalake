---
item: 7.315.00
change: kind feature -> plumbing
proposed_by: voc-lead-3h/b4wland
reviewer: voc-eval/229
sha: 7b9add4b5
tree: e67ee2501c24e17224e6f4dd6911d43a613133f7
---

## Reasons

Precondition 8 of the migration: the erasure's exports step reaches a migrating workspace as an active one, and the dry run judges this from the checkout. The migrating status is written by nothing before M2, so no deployment's erasure runs differently today; the rule is pinned by its registered tests.

Agreed. Nothing a person does reaches the rule before M2 writes a migrating status, and the dry run's judgement is an operator script's. Its six registered tests are each red at their own assertion on their rule's break (the export lock taken, or the exports step reaching, only an active workspace; the dry run judging from the erasure's constant, not its step's decision; a decision missing read as a pass; AWS read), so the readying is pinned as plumbing is, as the earlier precondition slices were.
