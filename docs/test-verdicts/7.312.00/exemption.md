---
item: 7.312.00
change: exemption all no-behaviour 0da3ef10ddb8
proposed_by: voc-lead-3h/b4wland
reviewer: voc-eval2/1
sha: d6cd77b40
tree: 574f7a8861f1a10da193c07a3263996a0849e7ab
---

## Reasons

Agreed. The reason's digest is 0da3ef10ddb8. 7.312.00 is a release number that ships no change: voc-mp-b's E1, carried in
the commit before, withdrawn whole for its author to redesign. Against 7.311.00's tree (7006d01b) the staged tree
changes no product file, only:
- the six version fields;
- the CDK baseline's template hashes, which follow the version;
- this release's CHANGELOG section, saying E1 was withdrawn and why;
- the registry and the test records.

There is no behaviour a test could pin, so an exemption of all layers, not a test, is the item's review. Its kind is
`no-behaviour` in the registry, with its reviewed decision record (`kind feature -> no-behaviour`).
