---
item: 7.551.00
test: voc-datalake/lambda/api/test/test_freeze_workspace_scoped_routes.py::test_under_the_freeze_in_the_marked_workspace_each_is_refused_before_it_runs[PUT-radar-settings-exa-key]
digest: 336b5249070b537f1b97586cff153f3834f0e17eb09cc3b769ab878b64fde1f3
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 6e6183324
tree: 789524e2c5e9696aa921bf2064c0fa79ab2568e9
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3-2: the cut-over mark's step 1, and step 4's read-only default (docs/multi-workspace.md, "The cut-over mark").

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_freeze_workspace_scoped_routes.py::test_under_the_freeze_in_the_marked_workspace_each_is_refused_before_it_runs[PUT-radar-settings-exa-key]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 47's frozen tip, with voc-lead's landing fix (knip) overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 0016572fe.

## Break

under the freeze only the guard's workspace is refused, so a write in the workspace the cut-over's mark names goes on

```diff
diff --git a/voc-datalake/lambda/shared/deployment_freeze.py b/voc-datalake/lambda/shared/deployment_freeze.py
--- a/voc-datalake/lambda/shared/deployment_freeze.py
+++ b/voc-datalake/lambda/shared/deployment_freeze.py
@@ -137,7 +137,7 @@
     def refuses(self, workspace: str | None) -> bool:
         """Whether a write in ``workspace`` (its id; None for the deployment's scope) is refused by this answer: under
         the freeze, the deployment's and default's (the mark's or the guard's workspace)."""
-        return self.frozen and (workspace is None or workspace in (self.marked, self.guarded))
+        return self.frozen and (workspace is None or workspace == self.guarded)  # voc-eval break
 
 
 _NOT_FROZEN: Final = FreezeState(frozen=False)
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_workspace_scoped_routes.py F    [100%]
voc-datalake/lambda/api/test/test_freeze_workspace_scoped_routes.py:133: in test_under_the_freeze_in_the_marked_workspace_each_is_refused_before_it_runs
voc-datalake/lambda/api/test/test_freeze_workspace_scoped_routes.py:106: in _refused_before_it_runs
E   AssertionError: assert (404, {'succe...scope'}, None) == (503, {'succe...: 60}, ['60'])
E     
E     At index 0 diff: 404 != 503
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_freeze_workspace_scoped_routes.py::test_under_the_freeze_in_the_marked_workspace_each_is_refused_before_it_runs[PUT-radar-settings-exa-key]
========================= 1 failed, 1 warning in 0.58s =========================
```

## Green

After `deployment_freeze.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_workspace_scoped_routes.py .    [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_workspace_scoped_routes.py .    [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_workspace_scoped_routes.py .    [100%]
========================= 1 passed, 1 warning in 0.53s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Under the freeze in the marked workspace each is refused before it runs.
- **Real path.** The real API middleware and handlers (lambda/shared/api.py, deployment_freeze.py, deployment_freeze_routes.py and the handlers they guard) called as API Gateway calls them, the freeze, mark and guard rows on moto or the module's own store; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (under the freeze only the guard's workspace is refused, so a write in the workspace the cut-over's mark names goes on), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 47 as 7.551.00 (at 0016572fe, tree 10a609b6), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 48 (at 6e6183324) as 7.551.00: 7.560.00 (75e92aa4a, the freeze fix and the REJECT rewrites) edited this test's file (test_freeze_workspace_scoped_routes.py), which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
