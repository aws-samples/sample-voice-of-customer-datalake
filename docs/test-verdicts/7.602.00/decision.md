---
item: 7.602.00
change: kind feature -> fix
proposed_by: voc-lead/1
reviewer: voc-eval/248
sha: 53ac56bdd
tree: 156bc207b8307b5dcab8925d7a012e1310d7d884
---

## Reasons

A bug fix from a user's report and patch (GitHub issue #600): the aggregator failed every record of a re-imported CSV because a replayed processor result stored its numbers as text; the aggregator now reads finite numeric text as a number and the processor's replay keeps every number a number. No new behaviour, route, grant or stored shape; the rows it reads are the ones it already aggregates.

Reviewed and agreed by voc-eval/248 at train 64 (53ac56bdd, tree 156bc207). 7.602.00 repairs behaviour that was already meant: the aggregator summing a record's score and the processor's replay writing the item it first wrote. The user's report (#600) showed both broken by Powertools' encoder turning a Decimal into text. It adds no route, grant, page or stored shape. Its 10 registered tests are accepted at this train, each red in the test function on a break of the repair, among them the three transaction tests on the core break (numeric text never parsed).
