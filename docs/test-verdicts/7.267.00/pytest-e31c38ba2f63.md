---
item: 7.267.00
test: voc-datalake/lambda/shared/test/test_project_workspace_keyword.py::test_every_call_passes_its_workspace
digest: 4b185ed8ae7d3eb9383a197483818eb11cd56be476c46c946a2a34f385b1ff1e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
sha: 243444ff4c3751aeb0bdd501a5eb4e780fb693d0
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Radar's stores, its scan job (the handler and a brand's scan) and the category gate's configuration reads join the keyword guard (3h S1c-c, the guard part): each takes `workspace` keyword-only with no default, every caller names its scope (the deployment's `workspace=None`, the default it took before), and the ratchet of literal Nones counts each one. No behaviour changes.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_project_workspace_keyword.py::test_every_call_passes_its_workspace
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 13c9b42a2, the carry's base.

## Break

The Radar review route's `stored_review` call names no `workspace`.

```diff
diff --git a/voc-datalake/lambda/api/radar_handler.py b/voc-datalake/lambda/api/radar_handler.py
--- a/voc-datalake/lambda/api/radar_handler.py
+++ b/voc-datalake/lambda/api/radar_handler.py
@@ -411,7 +411,7 @@
     """One review of the brand, with its enrichment (the review modal); 404 when absent or out of scope."""
     scope = _scope()
     brand = _brand(scope, brand_key)
-    item = stored_review(get_radar_table(), brand.key, feedback_id, workspace=_workspace())
+    item = stored_review(get_radar_table(), brand.key, feedback_id)
     if item is None or not category_access.admits_item(scope, item):
         raise NotFoundError('Radar review not found')
     return {'brand': {'key': brand.key, 'label': brand.label}, 'review': review_detail_view(item)}
```

## Red

```
_____________________ test_every_call_passes_its_workspace _____________________
<scratch>/voc-datalake/lambda/shared/test/test_project_workspace_keyword.py:788: in test_every_call_passes_its_workspace
    assert not findings, ('a project store is called without its scope: pass `workspace=` (None for the '
E   AssertionError: a project store is called without its scope: pass `workspace=` (None for the deployment, the resolved scope in a workspace): 1 calls
E     lambda/api/radar_handler.py:414: shared.radar_reviews.stored_review is called without workspace=
E   assert not ['lambda/api/radar_handler.py:414: shared.radar_reviews.stored_review is called without workspace=']
FAILED <scratch>/voc-datalake/lambda/shared/test/test_project_workspace_keyword.py::test_every_call_passes_its_workspace
============================== 1 failed in 9.88s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_project_workspace_keyword.py::test_every_call_passes_its_workspace
============================== 1 passed in 9.92s ===============================
```

```
============================== 1 passed in 10.53s ==============================
```

```
============================== 1 passed in 11.02s ==============================
```

## Reasons

- **Tests the item.** Every call into a guarded store names its `workspace`.
- **Real path.** The guard's real scan of the repository's own source (its AST over GUARDED's modules and their callers).
- **Not a tautology.** The expected answer is the scan's over the real code; the ratchet's counts are the test's literals.
- **Fails on the break.** With the break (the Radar review route's `stored_review` call names no `workspace`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/180 on voc-lead's carry of voc-mp-c's 935a93f0e as 7.267.00 (tree fdadbe2a, at 13c9b42a2), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/182 on voc-lead's carry of 3h-S9 (c969adb98 + 07107b78f) as 7.268.00 (tree 468f3c61, at e9a8a54db): the guard's file changed (S9's `mcp_workspace_pin.py` joins the ratchet and the consent routes' entry goes), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/194 on voc-lead's carry of the email probes as 7.276.00 (tree 74215924, at 33fa45225): its file or one it imports changed (the participants routes' non-administrator answers, and the guard's ratchet for participants_routes.py 25 -> 26), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/208 on voc-lead's carry of voc-mp-e's ask cancel, delete and dry run as 7.287.00 (tree 98e55fcb, at 8c628a660): its file or one it imports changed (the asks' new routes and the guard's ratchets), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/217 on voc-lead's carry of voc-mp-e's list ownership as 7.292.00 (tree fdd2f844, at 8d7e16989): voc-lead's landing fix moved the link's and the person's create list check into `participants_access.own_lists` and its keyword-ratchet count, which moved its file or the code under it. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/222 on voc-lead's carry of voc-mp-h's voice and Validate slices (7.295.00, 7.296.00; tree 1b1d6f80, at 5ab4a9878): its file changed (the ratchet's counts for the voice and Validate modules), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/224 on voc-lead's carry of voc-mp-g's 3h-S7 slices (7.297.00-7.299.00; tree 7074298d, at dd26f0997): its file changed (the prototypes' pins, store and delete take their workspace; the ratchets' counts), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/225 on voc-lead's carry of voc-mp-g's 3h-S7 slices (7.297.00-7.299.00; tree 65319a22, at dd26f0997): its file changed (the prototypes' pins, store and delete take their workspace; the ratchets' counts), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/226 on voc-lead's carry of voc-mp-d's M1b-2 and M1b-3 (7.306.00, 7.307.00; at 1af767042): its file grew with the migration's new readers and their tests, which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/245 on voc-lead's train 16 (at 43aa2230c) as 7.267.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.267.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 19 (at c9289346d) as 7.267.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.267.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 28 (at f8fa1920e) as 7.267.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 29 (at e1b8b3850) as 7.267.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 31 (at 698db5706) as 7.267.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 36 (at ec9a1890a) as 7.267.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 39 (at b00a9ee68) as 7.267.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 41 (at e95dcaafd) as 7.267.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.267.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree bdd6e0f8 at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
