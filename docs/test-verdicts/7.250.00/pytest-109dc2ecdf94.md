---
item: 7.250.00
test: voc-datalake/lambda/api/test/test_shared_until_switched_routes.py::test_adding_a_lists_members_is_refused_from_a_workspace_other_than_default
digest: 1536ab8af787782cf60358f8def2906da8bf543745a449d3a727c7efe1b56df6
verdict: ACCEPT
evaluator: voc-eval/221
author: voc-mp-c/author
sha: 2c21dbb4c
tree: 70fee7cb4fa23d12dc33750fe590d17aa5af61b4
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

In a workspace that still shares the deployment's data, the new-project dialog says why as it opens and keeps Create off (while the answer comes, and saying so when it cannot be read); Public's hint names the deployment there, the workspace outside one; the engagement API refuses a new list, a list's members, a new person and a project's participants from a workspace other than default.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_shared_until_switched_routes.py::test_adding_a_lists_members_is_refused_from_a_workspace_other_than_default
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at bc32924cd, the carry's base.

## Break

Adding a list's members is not refused from a workspace other than default.

```diff
diff --git a/voc-datalake/lambda/shared/participants_routes.py b/voc-datalake/lambda/shared/participants_routes.py
--- a/voc-datalake/lambda/shared/participants_routes.py
+++ b/voc-datalake/lambda/shared/participants_routes.py
@@ -196,8 +196,6 @@
 @app.post('/participants/lists/<list_id>/members')
 @tracer.capture_method
 def post_members(list_id: str):
-    # The deployment's people: refused first from a workspace other than default before the flip.
-    refuse_deployment_write_in_workspace(app.current_event.raw_event)
     table = _table()
     # (anyone but an administrator adds to their own lists only: another's is answered as an unknown list)
     refuse_others_lists(_event(), [require_list(table, _list_id(list_id), workspace=None)])
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_shared_until_switched_routes.py F      [100%]
voc-datalake/lambda/api/test/test_shared_until_switched_routes.py:24: in test_adding_a_lists_members_is_refused_from_a_workspace_other_than_default
voc-datalake/lambda/api/test/test_shared_until_switched_routes.py:16: in _refused
voc-datalake/lambda/api/test/test_shared_until_switched.py:108: in test_each_engagement_write_is_refused_from_a_workspace_other_than_default
E   AssertionError: assert (404, {'succe...t not found'}) == (400, {'succe...switched_on'})
E     
E     At index 0 diff: 404 != 400
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_shared_until_switched_routes.py::test_adding_a_lists_members_is_refused_from_a_workspace_other_than_default
========================= 1 failed, 1 warning in 1.18s =========================
```

## Green

After `participants_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_shared_until_switched_routes.py .      [100%]
========================= 1 passed, 1 warning in 1.09s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_shared_until_switched_routes.py .      [100%]
========================= 1 passed, 1 warning in 0.92s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_shared_until_switched_routes.py .      [100%]
========================= 1 passed, 1 warning in 0.96s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Adding a lists members is refused from a workspace other than default.
- **Real path.** The real routes, dialogs and hooks (participants routes over the suite's moto world; Projects, Agents and the assistant's executors over their mocked API; the CDK stack synthesised); nothing of the refusal under test mocked.
- **Not a tautology.** The expected refusals, texts and grants are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (adding a list's members is not refused from a workspace other than default), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/161 on voc-lead's carry of voc-mp-c's 7413ce394 as 7.250.00 (tree 226e963e, at bc32924cd), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/221 on voc-lead's carry of voc-mp-e's 3h-S12a-1 as 7.294.00 (tree 70fee7cb, at 2c21dbb4c): its file or one it imports changed (the projects' switch and its landing fix: the request scope, its refusal's sentence and fixtures), which moved its digest. The Break, Red and Green above are this run's.
