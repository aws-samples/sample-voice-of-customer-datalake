---
item: 7.530.00
change: kind feature -> fix
proposed_by: voc-mp-h
reviewer: 
sha: 
tree: 
---

## Reasons

VBF-4 is a bug fix (a trust fix, D5): the workspace hard delete left a deleted pin form's pins behind and its export left them out; nothing new is offered, the two existing walks now reach what they were meant to. Its regression tests are red on train 38's code (ecf475a6b: the delete's and the export's finders without the prototype rows) and green after.
