---
item: 7.219.00
test: voc-datalake/lambda/shared/test/test_project_workspace_keyword.py::test_every_call_passes_its_workspace
digest: d8a0844d6cf037f0f36d1d3937e51074fb0ec4b35fd14ca84e8959b211e3e8c5
verdict: ACCEPT
evaluator: voc-eval/127
author: voc-mp-c/author
sha: 24f3a1e74
tree: 88ca6bd6fd8b90ed3bd4ccc25ff4fc5c67532477
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The participants' stores (their keys, people, lists, asks, intake and erasure) and the Documents Library's keys join the keyword guard (S1c-a): each takes `workspace` keyword-only with no default, every caller names its scope (the deployment's routes `workspace=None`, the default they took before), and the ratchet of literal Nones counts each one, so a call that names no scope, or a workspace call spelled as the deployment's, fails the guard instead of reading or writing the deployment's rows.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_project_workspace_keyword.py::test_every_call_passes_its_workspace
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 24f3a1e74, the carry's base.

## Break

The lists route's `all_lists(_table())` names no scope (its `workspace=None` dropped).

```diff
diff --git a/voc-datalake/lambda/shared/participants_routes.py b/voc-datalake/lambda/shared/participants_routes.py
--- a/voc-datalake/lambda/shared/participants_routes.py
+++ b/voc-datalake/lambda/shared/participants_routes.py
@@ -129,7 +129,7 @@
 @app.get('/participants/lists')
 @tracer.capture_method
 def get_all_lists():
-    return {'lists': [list_view(item) for item in all_lists(_table(), workspace=None)]}
+    return {'lists': [list_view(item) for item in all_lists(_table())]}
 
 
 @app.post('/participants/lists')
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_workspace_keyword.py F      [100%]
voc-datalake/lambda/shared/test/test_project_workspace_keyword.py:639: in test_every_call_passes_its_workspace
E   AssertionError: a project store is called without its scope: pass `workspace=` (None for the deployment, the resolved scope in a workspace): 1 calls
E     lambda/shared/participants_routes.py:132: shared.participants_lists.all_lists is called without workspace=
E   assert not ['lambda/shared/participants_routes.py:132: shared.participants_lists.all_lists is called without workspace=']
FAILED voc-datalake/lambda/shared/test/test_project_workspace_keyword.py::test_every_call_passes_its_workspace
========================= 1 failed, 1 warning in 7.95s =========================
```

## Green

After `participants_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_workspace_keyword.py .      [100%]
========================= 1 passed, 1 warning in 7.85s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_workspace_keyword.py .      [100%]
========================= 1 passed, 1 warning in 7.96s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_workspace_keyword.py .      [100%]
========================= 1 passed, 1 warning in 7.81s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Every call into a guarded store names its `workspace`.
- **Real path.** The guard's real scan of the repository's own source (its AST over GUARDED's modules and their callers): the test reads the product files themselves, nothing mocked.
- **Not a tautology.** The expected answer is the scan's finding over the real files; the ratchet's counts are the test file's literals.
- **Fails on the break.** With the break (the lists route's `all_lists(_table())` names no scope (its `workspace=None` dropped)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/125 on voc-lead's carry of voc-mp-c's 27aef2922 as 7.219.00 (tree 27b6773b, at f3f39985c), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/127 on voc-lead's carry of voc-mp-e's c81839e23 as 7.220.00 (tree 88ca6bd6, at 24f3a1e74): its file or one it imports changed (S8-4's suites and fixtures), which moved its digest. The Break, Red and Green above are this run's.
