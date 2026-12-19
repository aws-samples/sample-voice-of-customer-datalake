---
item: 7.470.00
change: retire voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_another_workspace_keeps_its_refusal
proposed_by: voc-lead
reviewer: voc-eval2/1
sha: 243444ff4c3751aeb0bdd501a5eb4e780fb693d0
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
---

## Reasons

W1 (7.617.00) lifts 'no run in a workspace' by design: a workspace's product agents run in it; this test pinned that refusal, rejected by voc-eval at 12:43 with W1's reason, and its replacement is registered under 7.617.00
