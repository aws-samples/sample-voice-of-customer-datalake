---
item: 7.274.00
change: kind feature -> plumbing
proposed_by: voc-lead-3h/b4wland
reviewer: voc-eval/192
sha: ba24d12c5
tree: 8faf90386c3cb16adfcca527f650e177239a9d2b
---

## Reasons

Review follow-ups with no behaviour change. Stream code (agent-route-rules.ts, workspace-plan-rules.ts, tool-calls.ts, plan-step/deployment-shared.ts): one list each, the agent writes in isAgentStep, SHARED_PLAN_WRITES built from DEPLOYMENT_AUTOMATION_CREATES, the WORKSPACE_NOTICE alias dropped; every rule answers as before (no test's expectation changes; 374 tests of the touched folders pass). Tests: the once-per-run case (run.workspace-notice.test.ts), 7.269.00's two rubric guards (rubric-guards.test.ts, the eval harness, no deployed bundle) and one retitle (read-errors.test.ts). Plumbing, not no-behaviour, since deployed code changes.

Agreed: plumbing, not no-behaviour, since deployed stream code changes; and no behaviour changes, on the evidence. isAgentStep now covers enable_agent and cancel_agent_run, which workspacePlanErrors' removed `otherAgentWrites` block added with the same message and the same guard (none outside a workspace); the refused steps are sorted in step order after it, as before. SHARED_PLAN_WRITES is the same four tools, built from the plan step's set. The notice is the same sentence, with the alias gone. The moved tests' own diffs are imports only: no expectation changes. Every moved test (workspace-plan-rules' 8, run.workspace-notice's 3, read-errors' (2)) is re-recorded and still red on its own break; four breaks named the moved code and are rewritten on the new code (the agent refusal put back with the tools spelled out, isAgentStep back to run_agent only, a later card without the notice, every card with it). The new tests are accepted, each red at its own assertion: the once-a-run guard dropped, the runner's textsBefore dropped, package_asked_first's iOS check dropped, and 7.273.00's retitled (1) on the prompt rule removed.
