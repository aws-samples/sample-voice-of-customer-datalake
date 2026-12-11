---
item: 7.559.00
change: exemption all no-behaviour 99d7c5e50df5
proposed_by: voc-mp-c/author
reviewer: voc-eval/248
sha: 6e6183324
tree: efe02c9095a2b9b3449a425d4e8d76243543cb97
---

## Reasons

Agreed. The reason's digest is 99d7c5e50df5. 7.559.00 (6c8e54508) changes test files, its CHANGELOG entry, the registry and
its decision record, and the version line in the package files (with the CDK baseline's template digests, which carry
that version). It changes no production file under voc-datalake: I checked the commit's file list. So nothing a route,
page, job or stored row does changes, and the item has no behaviour of its own for a unit or e2e test to prove. Its
seven rewritten tests are each judged again under their own items (7.408.00, 7.410.00 x3, 7.411.00 x2, 7.516.00) at
6e6183324: red at their own assertion on their REJECT records' Breaks, then green 3/3. Its `feature -> no-behaviour`
decision is reviewed too.

Judged on voc-lead's train 48 at 6e6183324; the tree above is voc-mp-work's staged tree (voc-lead's landing fix).
