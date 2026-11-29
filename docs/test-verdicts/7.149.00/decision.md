---
item: 7.149.00
change: kind feature -> fix
proposed_by: voc-mp-b/author
reviewer: voc-eval2/1
sha: 696e3cb26b1e349570ed7af0835a197498a334e0
tree: f35846ceda989642d85437822a41a70611c0348e
---

## Reasons

A bug fixed in KB-1 (7.120.00): an Understand run that waited at its approval step (needs_human at flow:approval) drafted no pack, since the draft read only an ended run's META, so its approver had nothing to approve until someone stopped the run (seen live on a deployed run). The run control now hands the draft on when the run reaches its flow's end step at a person, and the draft takes a META still waiting there; once per run as before. Its proof is a regression test, red before (no draft at the approval step). The setup guide's stale 'Arrives in 7.52' label goes with it.
