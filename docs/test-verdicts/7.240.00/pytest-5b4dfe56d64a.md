---
item: 7.240.00
test: voc-datalake/lambda/api/test/test_shared_until_switched.py::test_each_engagement_write_is_refused_from_a_workspace_other_than_default[promote]
digest: f67bcb16f42b337d3712572bdfe4895bf8f055e8309db0da6b4b51f0064dd0c8
verdict: ACCEPT
evaluator: voc-eval/148
author: voc-mp-c/author
sha: f1e2cd199
tree: ba4b891cfeb66df324f077d60885c31a4793f425
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Before the flip, a workspace other than default says it still shows and writes the deployment's data (`GET /me/workspaces/current` `deployment_shared`), the pages that do show a note naming the workspace, and the writes that would land in the deployment's shared rows (a project's create, a Promote, a new list, adding or linking people) are refused there first with a 400 that says why (`shared_until_switched_on`).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_shared_until_switched.py::test_each_engagement_write_is_refused_from_a_workspace_other_than_default[promote]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda`, `lib` and `frontend` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at f1e2cd199, the carry's base.

## Break

A Promote (the supporters made participants) is not refused from a workspace other than default.

```diff
diff --git a/voc-datalake/lambda/shared/feature_requests_routes.py b/voc-datalake/lambda/shared/feature_requests_routes.py
--- a/voc-datalake/lambda/shared/feature_requests_routes.py
+++ b/voc-datalake/lambda/shared/feature_requests_routes.py
@@ -326,7 +326,6 @@
 def promote_request(request_id: str):
     """Admin with edit on the project: the supporters become participants of the project. Refused first from a
     workspace other than default before the flip: the participants are the deployment's."""
-    refuse_deployment_write_in_workspace(app.current_event.raw_event)
     viewer = require_board_admin(app.current_event.raw_event)
     body = json_object_body(app)
     project_id = require_project_access(app.current_event.raw_event, body.get('project_id'), LEVEL_EDIT, workspace=None)
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_shared_until_switched.py F             [100%]
voc-datalake/lambda/api/test/test_shared_until_switched.py:90: in test_each_engagement_write_is_refused_from_a_workspace_other_than_default
E   AssertionError: assert (404, {'succe...t not found'}) == (400, {'succe...switched_on'})
E     
E     At index 0 diff: 404 != 400
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_shared_until_switched.py::test_each_engagement_write_is_refused_from_a_workspace_other_than_default[promote]
========================= 1 failed, 1 warning in 0.78s =========================
```

## Green

After `feature_requests_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_shared_until_switched.py .             [100%]
========================= 1 passed, 1 warning in 0.70s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_shared_until_switched.py .             [100%]
========================= 1 passed, 1 warning in 0.74s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_shared_until_switched.py .             [100%]
========================= 1 passed, 1 warning in 0.72s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Each engagement write is refused from a workspace other than default.
- **Real path.** The real handlers (workspaces_handler, projects_handler, the engagement routes) over the moto world of their workspace suites, with the real request scope; nothing of the refusal or the flag mocked.
- **Not a tautology.** The expected status, code, message and flag are the test's literals, not values computed by the handlers.
- **Fails on the break.** With the break (a Promote (the supporters made participants) is not refused from a workspace other than default), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/148 on voc-lead's carry of voc-mp-c's 1caeac024 and e50618172 as 7.240.00 (tree ba4b891c, at f1e2cd199), the first record of this test: the Break, Red and Green above are this run's.
