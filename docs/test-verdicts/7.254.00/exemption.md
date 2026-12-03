---
item: 7.254.00
change: exemption e2e no-user-flow d5adf3739ac6
proposed_by: voc-mp-e/author
reviewer: voc-eval/166
sha: fef617845
tree: 04b9bfb34c7756c3e552181b87d8dc2c35e5b8da
---

## Reasons

Agreed. The reason's digest is d5adf3739ac6, and it describes the release as the code has it. The routing is the
model's prompt (guidance.ts). The workspace refusal is made in propose_plan's server-side validate
(`tools/client/plan.ts` → `workspaceAgentErrors`), so a plan that runs an agent goes back to the model as the
proposal's errors in a workspace and no card is shown. A plan card ending in run_agent and an agent_run wait shows step
kinds the card already shows since 7.246.00, and the model's choice of path is scored by the evals (`autonomous_path`
in `evals/rubric.ts`); the flow end to end is slice 7's. The rules are pinned by the item's 8 accepted unit tests, each
red at its own assertion on a one-rule break: the refusal off in a workspace, a blank header counted as one, the wait
taken, propose_plan not checking, and the guidance's reads, administrator condition, closing wait, title, no-PRD note
and its "say which path and why".
