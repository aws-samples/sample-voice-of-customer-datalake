---
item: 7.551.00
test: voc-datalake/lambda/api/test/test_freeze_forms.py::test_under_the_freeze_a_workspaces_form_takes_its_submission[no-mark]
digest: e460406eee1f72a0519170b4b933c50bc80e4c5b09bc3e07c9855030e64f1603
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 0016572fe
tree: 10a609b63fa153e73ed4d3721965ff7a1d40c5fb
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_freeze_forms.py::test_under_the_freeze_a_workspaces_form_takes_its_submission[no-mark]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 47's frozen tip, with voc-lead's landing fix (knip) overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 0016572fe.

## Break

a public form submission is always refused as the deployment's, even when its lookup row names another workspace

```diff
diff --git a/voc-datalake/lambda/api/feedback_form_handler.py b/voc-datalake/lambda/api/feedback_form_handler.py
--- a/voc-datalake/lambda/api/feedback_form_handler.py
+++ b/voc-datalake/lambda/api/feedback_form_handler.py
@@ -435,7 +435,7 @@
     cut-over's mark or the ``default`` slug's guard names (its lookup row); any other workspace's form goes on. The
     widget keeps the answers in the open page and offers Try again (docs/multi-workspace.md, "The public intake
     during the freeze")."""
-    deployment_freeze.refuse_while_frozen(None if routed is None else routed.ws)
+    deployment_freeze.refuse_while_frozen(None)  # voc-eval break
 
 
 # ============================================
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_forms.py F                      [100%]
voc-datalake/lambda/api/test/test_freeze_forms.py:61: in test_under_the_freeze_a_workspaces_form_takes_its_submission
E   AssertionError: {'success': False, 'error': 'This deployment is moving into its workspace; please try again shortly.', 'code': 'deployment_moving', 'retry_after': 60}
E   assert 503 == 200
FAILED voc-datalake/lambda/api/test/test_freeze_forms.py::test_under_the_freeze_a_workspaces_form_takes_its_submission[no-mark]
========================= 1 failed, 1 warning in 0.76s =========================
```

## Green

After `feedback_form_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_forms.py .                      [100%]
========================= 1 passed, 1 warning in 0.72s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_forms.py .                      [100%]
========================= 1 passed, 1 warning in 0.74s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_forms.py .                      [100%]
========================= 1 passed, 1 warning in 0.70s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Under the freeze a workspaces form takes its submission.
- **Real path.** The real API middleware (lambda/shared/api.py, deployment_freeze_routes.py) and the feedback form handler called as API Gateway calls them, the freeze row on moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a public form submission is always refused as the deployment's, even when its lookup row names another workspace), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 47 as 7.551.00 (at 0016572fe, tree 10a609b6), the first record of this test. The Break, Red and Green above are this run's.
