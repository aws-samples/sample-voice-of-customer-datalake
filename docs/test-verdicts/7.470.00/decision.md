---
item: 7.470.00
change: voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_an_engineering_agent_there_is_refused_its_run_and_enable_before_any_write: no test TestRunsInTheEngineeringScopesWorkspace::test_an_engineering_agent_there_is_refused_its_run_and_enable_before_any_write in voc-datalake/lambda/api/test/test_agents_workspace.py
proposed_by: voc-mp-e/3g3c
reviewer: voc-eval/248
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
---

## Reasons

3g3-c slice 3 (7.590.00, voc-lead's GO 19:55 12-12) changes the rule this test pinned, on purpose: once the engineering scope is default's id the engineering agents are default's (M2 copies them there), so one in the scope's workspace is no longer refused as another workspace's; its Run now is gated as every engineering route there (shared/engineering_gate.py). The rewrite, test_an_engineering_agent_there_is_its_scopes_own_and_gated_as_its_routes (registered under 7.590.00), pins the new answers and that nothing is written; every other workspace's refusal stays (test_another_workspace_keeps_its_refusal, unchanged).
