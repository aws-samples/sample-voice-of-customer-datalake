---
item: 7.337.00
test: voc-datalake/lambda/jobs/retention/test/test_radar_workspace_erasure.py::test_a_workspaces_job_reaches_its_own_radar_review_only[email-jane@example.com]
digest: d75eb9d0a6806c343445178a91bbddfb3c7054f272b24b1be99f837d48869dc8
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-h/author
sha: 4876bdbff
tree: baa4f181afd385e9101c7b935c30beb9b0f2d54b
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

(Refitted to the code as it is now, the same rule: a job that names a workspace walks no Radar phase.) A job that names a workspace walks no Radar phase (its own reviews left). (Refitted at train 30 by voc-eval2, from voc-eval's draft: The same line lost *radar_phase as before; 7.475.00 added *raw_phase to the workspace job's return (now split over two lines), so the old line no longer matched.)

```diff
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -1289,1 +1289,1 @@
-        return [*phases, *radar_phase, *boards_phase, *projects_phase, *memory_phase, *ballots_phase, *raw_phase,
+        return [*phases, *boards_phase, *projects_phase, *memory_phase, *ballots_phase, *raw_phase,  # voc-eval2 break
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
============================== 1 failed in 0.52s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_radar_workspace_erasure.py::test_a_workspaces_job_reaches_its_own_radar_review_only[email-jane@example.com]
============================== 1 passed in 0.54s ===============================
```

```
============================== 1 passed in 0.52s ===============================
```

```
============================== 1 passed in 0.52s ===============================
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
- **Re-recorded** by voc-eval2/1 on voc-lead's train 30 (at 5a86bab0d) as 7.337.00, taken for voc-eval (its 20:4x ask; the break refitted from its draft): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e), taken for voc-eval2 (voc-lead's 13:0x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); the test unchanged, its Break refitted by hand to the same rule on the code as it is now, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Refitted** by voc-eval2/1 at 4876bdbff: the Break above is the earlier one's rule on train 65's code (The workspace job's return in _phases moved (its second line now ends *workspace_lineage, *engineering_phase); its first line drops *radar_phase as before); the earlier diff no longer placed.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's 09:11 split of train 65's records.
