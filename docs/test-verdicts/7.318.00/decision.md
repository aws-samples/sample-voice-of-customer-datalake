---
item: 7.318.00
change: kind feature -> plumbing
proposed_by: voc-lead-3h/b4wland
reviewer: voc-eval/230
sha: 6c53138ce
tree: dca7209ebed8fc3d6a87a16e8d1c339e24c2e29c
---

## Reasons

M2a: the aggregator skips a stream record whose new image carries the migration's marker (migrated_at) its old image doesn't. Nothing writes the marker until M2's copy, an operator step, so every record of every deployment is counted exactly as before; the dry run judges the rule from the checkout. Pinned by the registered tests.

Agreed. The skip is reached only by a record whose new image carries the marker and whose old image does not, and nothing writes the marker before M2's copy, so no deployment counts differently today. Its eleven registered tests are each red at their own assertion on their rule's break: the rule's cases, the aggregator's one-record path and coalesced run over moto with the dedupe table, the skip before any status read, a removal never skipped, the marker named in one module only, and the dry run's check, its probes and its setup error. The readying is pinned as plumbing is, like the earlier precondition slices.
