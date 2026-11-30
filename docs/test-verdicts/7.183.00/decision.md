---
item: 7.183.00
change: kind feature -> fix
proposed_by: voc-mp-b/author
reviewer: voc-eval/90
sha: b60246511
tree: c34a0d85a76c501f7a98c7bf80b856c53b4ae8ac
---

## Reasons

A fix of a D5 gap that 7.154.00 named open (TENETS.md): a CSV dataset upload's unchanged rows linked their archived file to no item, so an erasure of those items never listed it. Nothing new is offered: the import does what it did, and its answer and run say how many links were queued. The minor bump is for the new queue message and the answer's field. It carries its regression tests (unit) and an e2e step on the dev mock.
