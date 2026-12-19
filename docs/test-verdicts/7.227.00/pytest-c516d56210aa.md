---
item: 7.227.00
test: voc-datalake/lambda/api/test/test_job_work_routes_workspace.py::test_a_count_cached_for_one_scope_is_never_another_scopes
digest: 82f1c4b85df6c238c5f878f732c8aa30963acc083a56486b0482000b4e326dc1
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The job delete, the feedback preview, the persona import and the documents merge run in the request's workspace (3h S8-5a): the delete removes the workspace's job row only, through its view; the preview's count is the workspace's, cached per scope, and its estimate scans nothing in a workspace (too thin: the wizard waits for the exact count); the importer's and merger's jobs run in their workspace; a workspace's persona asks for no avatar image and writes nothing until 3h-S6; the deployment is unchanged with the seam off.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_job_work_routes_workspace.py::test_a_count_cached_for_one_scope_is_never_another_scopes
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cf863f02f, the carry's base.

## Break

The count's cache key names no workspace: one scope's count answers another's.

```diff
diff --git a/voc-datalake/lambda/shared/persona_feedback_preview.py b/voc-datalake/lambda/shared/persona_feedback_preview.py
--- a/voc-datalake/lambda/shared/persona_feedback_preview.py
+++ b/voc-datalake/lambda/shared/persona_feedback_preview.py
@@ -81,8 +81,6 @@
     before (no ``workspace`` member), so a warm container keeps its entries."""
     scope = {key: _canonical(filters.get(key)) for key in _SCOPE_KEYS}
     entry: dict[str, Any] = {'project': project_id, 'mode': mode, 'scope': scope}
-    if workspace is not None:
-        entry['workspace'] = workspace.ws
     return json.dumps(entry, sort_keys=True, default=str)
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_job_work_routes_workspace.py F         [100%]
voc-datalake/lambda/api/test/test_job_work_routes_workspace.py:175: in test_a_count_cached_for_one_scope_is_never_another_scopes
E   assert (2, 2) == (2, 1)
E     
E     At index 1 diff: 2 != 1
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_job_work_routes_workspace.py::test_a_count_cached_for_one_scope_is_never_another_scopes
========================= 1 failed, 1 warning in 0.87s =========================
```

## Green

After `persona_feedback_preview.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_job_work_routes_workspace.py .         [100%]
========================= 1 passed, 1 warning in 0.86s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_job_work_routes_workspace.py .         [100%]
========================= 1 passed, 1 warning in 0.86s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_job_work_routes_workspace.py .         [100%]
========================= 1 passed, 1 warning in 0.86s =========================
```

## Reasons

- **Tests the item.** A count cached for one scope is never another scopes.
- **Real path.** The real Projects API handler and the real persona importer, merger, document generator and preview over the suite's moto world and request scopes; only the model and the image call are recorded stubs.
- **Not a tautology.** The expected rows, counts, answers and calls are the test's literals and seeded rows, not values computed.
- **Fails on the break.** With the break (the count's cache key names no workspace: one scope's count answers another's), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/135 on voc-lead's carry of voc-mp-e's d7ba9cf58 as 7.227.00 (tree fe1b71ec, at 29b53bc5b), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/145 on voc-lead's carry of voc-mp-e's 19987656c as 7.237.00 (tree 9f0816e9, at cf863f02f): S8-5b's workspace threading changed this test's file, which moved its digest; the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.227.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
