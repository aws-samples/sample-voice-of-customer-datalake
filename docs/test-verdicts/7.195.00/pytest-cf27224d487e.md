---
item: 7.195.00
test: voc-datalake/lambda/api/test/test_assists_workspace.py::test_every_threaded_assist_route_has_its_isolation_case
digest: 31e286f4b2e3a9ead50f030af87198bb57797d85957d4847be78e157fc36e3d6
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: b25731f33
tree: 1a5bc75d93f88480f8af3c73408bcd8aa81487ab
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

The document brief taken out of the threaded assist routes, in the scratch tree:

```diff
--- a/voc-datalake/lambda/api/projects_handler.py
+++ b/voc-datalake/lambda/api/projects_handler.py
@@ -345,4 +345,4 @@
 ASSIST_ROUTES: Final = frozenset({
-    ('POST', f'{_P}/prfaq-autofill'), ('POST', f'{_P}/documents/suggest-brief'),
+    ('POST', f'{_P}/prfaq-autofill'),
     ('POST', f'{_P}/research/suggest-questions'),
 })
```

## Red

```
___________ test_every_threaded_assist_route_has_its_isolation_case ____________
<scratch>/voc-datalake/lambda/api/test/test_assists_workspace.py:121: in test_every_threaded_assist_route_has_its_isolation_case
    assert {(method, template) for method, template, *_ in ROUTES.values()} == projects_handler.ASSIST_ROUTES
E   AssertionError: assert {('POST', '/p...t-questions')} == frozenset({('...-questions')})
E     
E     Extra items in the left set:
E     ('POST', '/projects/<project_id>/documents/suggest-brief')
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_assists_workspace.py::test_every_threaded_assist_route_has_its_isolation_case
============================== 1 failed in 0.57s ===============================
```

## Green

Restored from a byte copy (`cmp` equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_assists_workspace.py::test_every_threaded_assist_route_has_its_isolation_case
============================== 1 passed in 0.55s ===============================
```

```
============================== 1 passed in 0.53s ===============================
```

```
============================== 1 passed in 0.54s ===============================
```

## Reasons

- **tests_item**: the routes the file's isolation cases call are exactly `ASSIST_ROUTES`. All of them are threaded, and
  none is still refused by name. No assist is threaded without its isolation case, and none is dropped silently.
- **real_path**: the handler's own route sets, as the request middleware reads them.
- **fails_on_break**: with the brief out of `ASSIST_ROUTES`, the set comparison is red at its own assertion.
- **not_tautology**: the expected routes are the test's literal `ROUTES` table, not computed from the handler.
- **stable_3x**: three green runs, with no clock or sleep.
- **runs_in_gate**: a module-level `test_` function in `api/test/` under the testpaths, with no skip mark.
