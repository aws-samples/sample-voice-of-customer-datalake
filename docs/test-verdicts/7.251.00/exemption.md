---
item: 7.251.00
change: exemption e2e no-user-flow 56fb68cc018b
proposed_by: voc-mp-e/author
reviewer: voc-eval/163
sha: 5341ee683
tree: 1f9ae2d1680fd6bf5278ff53701b46763b97eb15
---

## Reasons

Agreed. The reason's digest is 56fb68cc018b, and it describes the release as the code has it. No screen changes: the
guidance is the model's prompt, and the jobs cap is refused by the plan tool's server-side validate (`tools/client/plan.ts`
→ `validatePlan`), so a plan over it goes back to the model as the proposal's errors and no card is shown; the card's
own re-check runs the same rules. What a person may notice, one approval for the whole request, is the model following
the guidance, which the eval harness scores (`one_plan_one_approval` in `evals/rubric.ts`), and the flow end to end is
slice 7's. The rules are pinned by the item's 12 accepted unit tests, each red at its own assertion on a one-rule break:
the cap in both validators (off, at exactly the cap, without merge_documents, before the kind counts), the catalogue's
line, and the guidance's recipe, counts, list_feedback, the PRD note and the removed "approve the run on its own" line.
