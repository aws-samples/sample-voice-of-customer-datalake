---
item: 7.434.00
change: kind feature -> fix
proposed_by: voc-lead/t26
reviewer: voc-eval/248
sha: 296ec03c9
tree: 61b26226a97ab64bf130423aa71082431de16b50
---

## Reasons

a bug fix in 7.427.00's radar step (a brand keyed in any script refused the step for good), with its regression tests

Agreed. Read against its commit (cdee12496): 7.427.00's radar step refused, for good, a deployment's brand keyed in any script other than ASCII (`is_brand_key`'s pattern), though the scan and the processor key brands that way; the step now takes a key `brand_key` makes, cut tails included. A wrong answer corrected, no new feature: a fix, its four regression tests accepted red at their own assertion.
