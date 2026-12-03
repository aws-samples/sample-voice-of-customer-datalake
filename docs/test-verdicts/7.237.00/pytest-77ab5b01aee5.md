---
item: 7.237.00
test: voc-datalake/lambda/api/test/test_research_route_rules_workspace.py::test_research_in_a_workspace_refuses_a_request_for_the_boards_requests
digest: 39a7a2ffeca4a59b8c13389abd23398b557a79ab192d6717d8363a5b83645639
verdict: ACCEPT
evaluator: voc-eval/160
author: voc-mp-e/author
sha: c234f26e2
tree: 401c4335d309520ae78e953acc9a73908da9a932
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Persona generation and research take their workspace: in a workspace, research refuses a request for the board's requests, its no-feedback check reads the workspace's feedback and its methodology the workspace's project; a persona save checks the workspace's project and adding keeps the workspace's personas; every research step, the error step too, records its progress on the workspace's job row.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_research_route_rules_workspace.py::test_research_in_a_workspace_refuses_a_request_for_the_boards_requests
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at c234f26e2, the carry's base.

## Break

projects_handler: `_refuse_board_requests_in_a_workspace(research_config, workspace=workspace)` hands on no workspace (`workspace=None`, the code before at that point).

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -1211,7 +1211,7 @@
     }
     state_machine_arn = os.environ.get('RESEARCH_STATE_MACHINE_ARN', '')
     workspace = _request_scope().workspace
-    _refuse_board_requests_in_a_workspace(research_config, workspace=workspace)
+    _refuse_board_requests_in_a_workspace(research_config, workspace=None)
     # The methodology is read before anything starts: a failed read is a 500 with no job and no paid run.
     # Research reads personas only when some are selected: say so when it runs without.
     assessment = methodology.assess('research', _methodology_items(project_id, workspace=workspace),
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_research_route_rules_workspace.py F    [100%]
voc-datalake/lambda/api/test/test_research_route_rules_workspace.py:36: in test_research_in_a_workspace_refuses_a_request_for_the_boards_requests
../../.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/contextlib.py:210: in __exit__
voc-datalake/lambda/api/test/test_persona_research_routes_workspace.py:107: in _nothing_starts
../../.local/share/uv/python/cpython-3.15.2-linux-aarch64-gnu/lib/python3.15/contextlib.py:210: in __exit__
voc-datalake/lambda/api/test/workspace_route_cases.py:46: in nothing_changes
E   AssertionError
FAILED voc-datalake/lambda/api/test/test_research_route_rules_workspace.py::test_research_in_a_workspace_refuses_a_request_for_the_boards_requests
========================= 1 failed, 1 warning in 1.04s =========================
```

## Green

After `projects_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_research_route_rules_workspace.py .    [100%]
========================= 1 passed, 1 warning in 0.97s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_research_route_rules_workspace.py .    [100%]
========================= 1 passed, 1 warning in 0.97s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_research_route_rules_workspace.py .    [100%]
========================= 1 passed, 1 warning in 0.99s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Research in a workspace refuses a request for the boards requests.
- **Real path.** The real handlers (`api/projects_handler.py`, `api/projects.py`, `research/research_step_handler.py`) over the suites' moto worlds and patched job-status writes; nothing of the workspace scope under test mocked.
- **Not a tautology.** The expected scope, refusal and rows are the test's literals over its own workspace, not values computed.
- **Fails on the break.** With the break (projects_handler: `_refuse_board_requests_in_a_workspace(research_config, workspace=workspace)` hands on no workspace (`workspace=None`, the code before at that point)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/160 on voc-lead's carry of voc-mp-e's 18dc6d8cb as 7.249.00 (tree 401c4335, at c234f26e2), the first record of this test: the Break, Red and Green above are this run's.
