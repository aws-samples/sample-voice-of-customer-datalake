---
item: 7.180.00
change: kind feature -> fix
proposed_by: voc-mp-b/author
reviewer: voc-eval/79
sha: 265072766
tree: 7606f785fc841c4369e7e34c52facc6b9b0eccb7
---

## Reasons

A bug fixed in 7.149.00's run control: TableRunControl.needs_human read the run before sending it to a decision point (to tell an arrival at the approval step from a run waiting there), outside any guard, so a failed GetItem raised into the supervisor's tick before the decision point was written. The read's failure is now logged and counts as an arrival: the point is written and the approval hook is called (a waiting run never ends, so a skipped hook would leave it undrafted; a call too many drafts nothing, the draft being once per run). Its proof is a regression test on moto, red before (the read's error raised).
