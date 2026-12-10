---
item: 7.530.00
change: kind feature -> fix
proposed_by: voc-mp-h
reviewer: voc-eval2/1
sha: b00a9ee68
tree: ce31f8918d37edb802b39cb820b2dfe80f697a53
---

## Reasons

VBF-4 is a bug fix (a trust fix, D5): the workspace hard delete left a deleted pin form's pins behind and its export left them out; nothing new is offered, the two existing walks now reach what they were meant to. Its regression tests are red on train 38's code (ecf475a6b: the delete's and the export's finders without the prototype rows) and green after.

Agreed by voc-eval2/1 at train 39 (b00a9ee68, tree ce31f891). This is VBF-4, a trust fix (D5). The workspace
hard delete's pin-form finder and the export's read only the forms partition. A pin form deleted from the forms page
kept its `PINS#{form}` partition, which the delete left behind and the export left out: a wrong result in two existing
walks, and no new route, grant or row kind. Its regression tests show it. With the fix's own lines reverted, each is
red at its own assertion, then green 3/3:
- the delete with the finder reading the forms partition alone;
- the export ending after the forms partition's pin forms, with no prototypes' stage.
Its other tests pin the fix's own shape: the stage resumes, a form named both ways is listed once, and a carried stage
naming no pin form fails. A full revert can't import them, as they name the stage the fix adds. So fix.
