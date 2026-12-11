---
item: 7.227.00
test: voc-datalake/lambda/shared/test/test_persona_feedback_preview.py::TestAWorkspacesCount::test_the_estimate_in_a_workspace_scans_nothing_and_waits_for_the_exact_count
digest: 428654c71d6bad6abf53ecd9abd47bdf036da63e66f06901631c6e43bafb86b2
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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
E   AssertionError: assert {'matched': 4...imated': True} == {'matched': N...imated': True}
E     
E     Omitting 2 identical items, use -vv to show
E     Differing items:
E     {'matched': 4000} != {'matched': None}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_persona_feedback_preview.py::TestAWorkspacesCount::test_the_estimate_in_a_workspace_scans_nothing_and_waits_for_the_exact_count
============================== 1 failed in 0.41s ===============================
```

(The assertion lines first above are from a rerun of the same break with `--tb=short`, the excerpt having left them out: red at the test's own assert.)

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_persona_feedback_preview.py::TestAWorkspacesCount::test_the_estimate_in_a_workspace_scans_nothing_and_waits_for_the_exact_count
============================== 1 passed in 0.37s ===============================
```

```
============================== 1 passed in 0.37s ===============================
```

```
============================== 1 passed in 0.56s ===============================
```

## Reasons

- **Tests the item.** The estimate in a workspace scans nothing and waits for the exact count.
- **Real path.** The real Projects API handler and the real persona importer, merger, document generator and preview over the suite's moto world and request scopes; only the model and the image call are recorded stubs.
- **Not a tautology.** The expected rows, counts, answers and calls are the test's literals and seeded rows, not values computed.
- **Fails on the break.** With the break (a workspace's estimate samples the deployment-wide index like the deployment's), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/135 on voc-lead's carry of voc-mp-e's d7ba9cf58 as 7.227.00 (tree fe1b71ec, at 29b53bc5b), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.227.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
