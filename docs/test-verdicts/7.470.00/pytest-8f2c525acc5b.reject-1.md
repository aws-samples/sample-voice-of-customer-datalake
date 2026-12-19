---
item: 7.470.00
test: voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_another_workspace_keeps_its_refusal
digest: 598e538a7f504f19944c936ca2a3ec92d51f91483642e4b2d1f3b71233b045cb
verdict: REJECT
evaluator: voc-eval/248
author: voc-mp-l/author
sha: 243444ff4c3751aeb0bdd501a5eb4e780fb693d0
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
checks:
  tests_item: false
  real_path: false
  fails_on_break: false
  not_tautology: false
  stable_3x: false
  runs_in_gate: false
---

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_workspace.py::TestRunsInTheEngineeringScopesWorkspace::test_another_workspace_keeps_its_refusal
```

## Reasons

1. **Gone: the test no longer exists under this id.** voc-mp-g's W1a (7.617.00, the owner's 12-18 20:41 and 20:48 items: a workspace's product agents run in it) changed the rule it pinned. Before W1, a workspace other than the engineering scope's was refused a run. Now every workspace's runs in its own. The test was rewritten under a new name for the new rule, and voc-mp-g's W1a tests hold it. On 243444ff4 with W1a applied, nothing runs under this id, so every check is false.
2. **For voc-lead:** this id is left for `review-change --retire`.
