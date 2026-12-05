---
item: 7.195.00
test: voc-datalake/lambda/api/test/test_assists_workspace.py::test_every_threaded_assist_route_has_its_isolation_case
digest: 97cc680d1dfdc4a4d75a09e974a9e07dbfce48f6dcc83991843f1c759d85741f
verdict: ACCEPT
evaluator: voc-eval/228
author: voc-mp-d/author
sha: 1af767042
tree: 447d95b6ca3acc2046d0ba792c4a023ad7938c7a
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The three feedback assists (PR/FAQ autofill, a document's brief, research questions) take their workspace (3h-S8 part
2), behind the projects seam. With `RESOLVE` on, a member's assist:
- starts its job in their workspace;
- reads that workspace's project, feedback (its date, category and channel partitions), labels and product context;
- carries their category scope;
- completes in the worker in that workspace.

With the seam off, as in every deployment until the flip, everything is the deployment's as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_assists_workspace.py::test_every_threaded_assist_route_has_its_isolation_case
```

A re-evaluation after the carry: 7.145.00 was accepted on 6f8c7adfb and carried onto 7.194.00 as 7.195.00. The test's
digest moved because its file's import chain changed at the new base (test_jobs_workspace.py and
test_product_routes_workspace.py, 7.194.00's). The command was run on a scratch tree at b25731f33 whose
`voc-datalake/lambda` was made equal to the carried staged tree (`diff -rq` empty, caches aside). `-c`, `--rootdir` and
the node id point into that tree (`<scratch>`). Interpreter: CPython 3.15.2.

## Break

The document brief taken out of the threaded assist routes.

```diff
diff --git a/voc-datalake/lambda/api/projects_handler.py b/voc-datalake/lambda/api/projects_handler.py
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -347,7 +347,7 @@
 #: start their assist job in the request's scope, and its work reads that workspace's project, feedback (its own
 #: by-date, by-category and by-channel partitions), labels and product context, under the caller's category scope there.
 ASSIST_ROUTES: Final = frozenset({
-    ('POST', f'{_P}/prfaq-autofill'), ('POST', f'{_P}/documents/suggest-brief'),
+    ('POST', f'{_P}/prfaq-autofill'),
     ('POST', f'{_P}/research/suggest-questions'),
 })
 #: A document's two assists (3h-S8, part 3): its persona review and "Revise from comments" (with a pass's proposal
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_assists_workspace.py F                 [100%]
voc-datalake/lambda/api/test/test_assists_workspace.py:121: in test_every_threaded_assist_route_has_its_isolation_case
E   AssertionError: assert {('POST', '/p...t-questions')} == frozenset({('...-questions')})
E     
E     Extra items in the left set:
E     ('POST', '/projects/<project_id>/documents/suggest-brief')
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_assists_workspace.py::test_every_threaded_assist_route_has_its_isolation_case
========================= 1 failed, 1 warning in 0.67s =========================
```

## Green

After `projects_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_assists_workspace.py .                 [100%]
========================= 1 passed, 1 warning in 0.63s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_assists_workspace.py .                 [100%]
========================= 1 passed, 1 warning in 0.62s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_assists_workspace.py .                 [100%]
========================= 1 passed, 1 warning in 0.64s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: the routes the file's isolation cases call are exactly `ASSIST_ROUTES`. All of them are threaded, and
  none is still refused by name. No assist is threaded without its isolation case, and none is dropped silently.
- **real_path**: the handler's own route sets, as the request middleware reads them.
- **fails_on_break**: with the brief out of `ASSIST_ROUTES`, the set comparison is red at its own assertion.
- **not_tautology**: the expected routes are the test's literal `ROUTES` table, not computed from the handler.
- **stable_3x**: three green runs, with no clock or sleep.
- **runs_in_gate**: a module-level `test_` function in `api/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree aa1cb7fd at e47b74861 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
