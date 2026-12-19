---
item: 7.617.00
change: retire voc-datalake/lambda/stream/src/assistant/plan/plan-personas.test.ts::withPlanPersonas > a document that sets all_personas itself keeps its own value
proposed_by: voc-lead
reviewer: voc-eval2/1
sha: 243444ff4c3751aeb0bdd501a5eb4e780fb693d0
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
---

## Reasons

voc-mp-d's 21:13 follow-up (voc-lead's 14:32 ruling) drops a flag the model writes itself wherever the plan's own condition does not hold, so this test's rule is reversed by design; the new cases ('the model's flag on an existing project's document is dropped before the card' and three more) are registered under 7.617.00; rejected by voc-eval
