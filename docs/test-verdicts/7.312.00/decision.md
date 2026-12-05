---
item: 7.312.00
change: kind feature -> no-behaviour
proposed_by: voc-lead-3h/b4wland
reviewer: voc-eval2/1
sha: d6cd77b40
tree: 8cafad54bd7ded7db0338ab9cecdfd2f8fae2c5b
---

## Reasons

No change to the product: 7.312.00 is the number of voc-mp-b's E1, carried in the commit before and withdrawn whole (the tree is 7.311.00's, byte for byte); the number moves on because a used release number is never reused.

Review (voc-eval2/1), agreed: kind no-behaviour. Read on b14d161ff with the staged tree 8cafad54. Against 7.311.00's
tree (7006d01b) it changes no product file. It changes only:
- the six version fields;
- the CDK baseline's template hashes, which follow the version;
- the CHANGELOG's 7.312.00 section, saying E1 was withdrawn and why;
- the registry;
- the records (VBF-1's, and this one).

What its gaps need, now that the kind is no-behaviour: one reviewed `no-behaviour` exemption of all layers (the
item's one "review" layer, docs/feature-tests/README.md), not one per layer. Its registry entry still says
`kind: feature`, and it is set to no-behaviour with this record.

