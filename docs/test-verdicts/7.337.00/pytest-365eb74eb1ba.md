---
item: 7.337.00
test: voc-datalake/lambda/jobs/retention/test/test_radar_workspace_erasure.py::test_a_workspaces_job_reaches_its_own_radar_review_only[email-jane@example.com]
digest: cd4e8537f3e8b8942d22cc98bdab28a0541d1b08d4dfb728bd300eb40fcc4b63
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h/author
sha: 5a86bab0d
tree: ad970e4a9c0aa941b0adb3156d5503f27019bde1
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Radar's brand claims R2: voc-retention reaches a workspace's Radar reviews (a deployment's erasure by email and a window every scope's; a job that names a workspace its own only, by its owner list, never a Scan), each workspace's own Radar version bumped; the processor's switch on.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/jobs/retention/test/test_radar_workspace_erasure.py::test_a_workspaces_job_reaches_its_own_radar_review_only[email-jane@example.com]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to the train's landing-fixes commit (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3a35cad73, the train with its landing fixes.

## Break

A job that names a workspace walks no Radar phase (its own reviews left). (Refitted at train 30 by voc-eval2, from voc-eval's draft: The same line lost *radar_phase as before; 7.475.00 added *raw_phase to the workspace job's return (now split over two lines), so the old line no longer matched.)

```diff
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -1183,1 +1183,1 @@
-        return [*phases, *radar_phase, *projects_phase, *ballots_phase, *raw_phase, *exports_phase,
+        return [*phases, *projects_phase, *ballots_phase, *raw_phase, *exports_phase,
```

## Red

```
_ test_a_workspaces_job_reaches_its_own_radar_review_only[email-jane@example.com] _
<scratch>/voc-datalake/lambda/jobs/retention/test/test_radar_workspace_erasure.py:202: in test_a_workspaces_job_reaches_its_own_radar_review_only
    assert (result['status'], result['deleted_radar_items']) == ('completed', 1)
E   AssertionError: assert ('completed', 0) == ('completed', 1)
E     
E     At index 1 diff: 0 != 1
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_radar_workspace_erasure.py::test_a_workspaces_job_reaches_its_own_radar_review_only[email-jane@example.com]
============================== 1 failed in 0.72s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_radar_workspace_erasure.py::test_a_workspaces_job_reaches_its_own_radar_review_only[email-jane@example.com]
============================== 1 passed in 0.57s ===============================
```

```
============================== 1 passed in 0.56s ===============================
```

```
============================== 1 passed in 0.66s ===============================
```

## Reasons

- **Tests the item.** A workspaces job reaches its own radar review only.
- **Real path.** The real retention worker (`jobs/retention`: its handler, Radar walk and copies) over moto tables and S3; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (a job that names a workspace walks no Radar phase (its own reviews left)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/231 on voc-lead's train as 7.337.00 (at 3a35cad73, tree 6d50bd37), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/232 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at dcf96b117): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval/233 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 4346cfeed): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval/234 on voc-lead's train (7.320.00 to 7.337.01 and its landing fixes, at 9b4c9ecb6): a file it reads changed on the train, which moved its digest. The Break, Red and Green above are this run's, the break the earlier verdict's own, applied to the file as it is now.
- **Re-recorded** by voc-eval/244 on voc-lead's train 15 (at de1b9b9d9) as 7.337.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree ad970e4a at 5a86bab0d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 30 (at 5a86bab0d) as 7.337.00, taken for voc-eval (its 20:4x ask; the break refitted from its draft): a later carry edited this test's file or its chain, which moved its digest.
