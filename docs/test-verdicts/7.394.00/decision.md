---
item: 7.394.00
change: kind feature -> fix
proposed_by: voc-lead/1
reviewer: voc-eval/245
sha: 43aa2230c
tree: 04d61e96e75ad613745f44188aa8cc567cdd763e
---

## Reasons

voc-mp-d's d30949123 (voc-mp-e's finding 1, a trust gap, D5): M1 refuses a row family or an object prefix M2 has no copy step for, so the migration cannot mark default active while it would leave a deployment row or object behind that default's erasure and hard delete never reach. A fix to the operator's dry run: no route, page, grant or stored shape changes.

Agreed. M1 said precondition 2 held while a family or prefix it places moves had no M2 step, so a ready dry run would have let the copy leave them behind: the fix makes it refuse them, named. An operator script only. Each of its nine registered tests is red at its own assertion with the rule taken back, so each is a regression test.
