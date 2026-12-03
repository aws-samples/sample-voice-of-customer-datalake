---
item: 7.246.00
change: exemption e2e no-user-flow ff19a7a67b11
proposed_by: voc-lead-3h/b4wland
reviewer: voc-eval/157
sha: 033be5937
tree: 84c1e4205ae8ab3a52f3767ccc6f57287e0a0ea0
---

## Reasons

Agreed. The reason's digest is ff19a7a67b11, and it describes the release as the code has it. The plan's own refusals of an agent_run wait are made by the plan tool's server-side validate (`tools/client/plan.ts` → `validatePlan`), so they go to the model and no card is shown; the card's own check runs the same rules, so it cannot show them for a plan that reached it. What reaches a person is the wait step's two new errors, through the existing progress row (`assistant/planProgress/PlanStepRow.tsx`, a step's `error`), and the new label on the existing card. Each is pinned at the unit layer by an accepted test red at its own assertion: the timeout naming the run, a run a person stopped failing the wait, and the label in every language for every wait kind of the contract. A plan that starts an agent run and waits for it runs only in the conductor, so a mock e2e would show the mock repeating the conductor's sentence; the flow end to end is slice 7's.
