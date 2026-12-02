---
item: 7.227.00
test: voc-datalake/lambda/shared/test/test_persona_feedback_preview.py::TestAWorkspacesCount::test_the_estimate_in_a_workspace_scans_nothing_and_waits_for_the_exact_count
digest: f72fc0ed0ceebac98c09b9133e94e2839eb84817481dbe3cf1632465014619c0
verdict: ACCEPT
evaluator: voc-eval/135
author: voc-mp-e/author
sha: 29b53bc5b
tree: fe1b71ecf7928d4223583c067d212d924cfc32a8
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_persona_feedback_preview.py::TestAWorkspacesCount::test_the_estimate_in_a_workspace_scans_nothing_and_waits_for_the_exact_count
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 29b53bc5b, the carry's base.

## Break

A workspace's estimate samples the deployment-wide index like the deployment's.

```diff
diff --git a/voc-datalake/lambda/shared/persona_feedback_preview.py b/voc-datalake/lambda/shared/persona_feedback_preview.py
--- a/voc-datalake/lambda/shared/persona_feedback_preview.py
+++ b/voc-datalake/lambda/shared/persona_feedback_preview.py
@@ -184,8 +184,6 @@
     request = context_request(feedback_table, filters, workspace=workspace)
     if request is None:
         return _answer(0, lower_bound=False, estimated=False)
-    if workspace is not None:
-        return _answer(None, lower_bound=False, estimated=True)
     sample, complete = _scan_sample(feedback_table, pages)
     # A workspace's item is in the index too (its gsi4pk is `WS#{ws}#FEEDBACK#…`) but never in this deployment-wide
     # count: it is left out of the floor's days and of `matched`, while `len(sample)` keeps it, so the sample's share
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_persona_feedback_preview.py F       [100%]
voc-datalake/lambda/shared/test/test_persona_feedback_preview.py:216: in test_the_estimate_in_a_workspace_scans_nothing_and_waits_for_the_exact_count
E   AssertionError: assert {'matched': 4...imated': True} == {'matched': N...imated': True}
E     
E     Omitting 2 identical items, use -vv to show
E     Differing items:
E     {'matched': 4000} != {'matched': None}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_persona_feedback_preview.py::TestAWorkspacesCount::test_the_estimate_in_a_workspace_scans_nothing_and_waits_for_the_exact_count
========================= 1 failed, 1 warning in 0.33s =========================
```

## Green

After `persona_feedback_preview.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_persona_feedback_preview.py .       [100%]
========================= 1 passed, 1 warning in 0.30s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_persona_feedback_preview.py .       [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_persona_feedback_preview.py .       [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The estimate in a workspace scans nothing and waits for the exact count.
- **Real path.** The real Projects API handler and the real persona importer, merger, document generator and preview over the suite's moto world and request scopes; only the model and the image call are recorded stubs.
- **Not a tautology.** The expected rows, counts, answers and calls are the test's literals and seeded rows, not values computed.
- **Fails on the break.** With the break (a workspace's estimate samples the deployment-wide index like the deployment's), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/135 on voc-lead's carry of voc-mp-e's d7ba9cf58 as 7.227.00 (tree fe1b71ec, at 29b53bc5b), the first record of this test: the Break, Red and Green above are this run's.
