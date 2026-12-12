---
item: 7.408.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_the_claims_naming_the_migrations_own_default_are_left_out_and_every_other_counted
digest: f343915022e99592efccd2bf3dda62defc4e72deae34e3e562f4357afdb2c1fa
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
sha: 0cee5f603
tree: 2dbe9b42f5ba5ab2a27cd0eecf40c5d7b059cf1b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2's copy of the projects (the voc-projects wave, P1): each project's rows, its document versions, its comment threads and the two registries into default, and a project's links in voc-participant…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_the_claims_naming_the_migrations_own_default_are_left_out_and_every_other_counted
```

## Break

In `voc-datalake/scripts/workspaces/migrate_default.py`, `others = {} if own_default is None else {` became `others = {} if own_default is None or True else {`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_default.py b/voc-datalake/scripts/workspaces/migrate_default.py
index ffc5445eb..3f67e529b 100644
--- a/voc-datalake/scripts/workspaces/migrate_default.py
+++ b/voc-datalake/scripts/workspaces/migrate_default.py
@@ -1016,7 +1016,7 @@
     default, when given), and the first ``FIRST_IDS`` ids; raises RuntimeError past ``max_pages`` (never a partial
     count)."""
     found, first, start = 0, [], None
-    others = {} if own_default is None else {
+    others = {} if own_default is None or True else {
         'FilterExpression': 'begins_with(pk, :claim) AND (attribute_not_exists(#ws) OR #ws <> :own)',
         'ExpressionAttributeNames': {'#ws': 'workspace_id'},
         'ExpressionAttributeValues': {':claim': PROJECT_CLAIM_PREFIX, ':own': own_default}}
```

## Red

```
_ test_the_claims_naming_the_migrations_own_default_are_left_out_and_every_other_counted _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py:1224: in test_the_claims_naming_the_migrations_own_default_are_left_out_and_every_other_counted
    assert (found, sorted(first)) == (2, ['proj_nobody', 'proj_theirs'])
E   AssertionError: assert (3, ['proj_no...proj_theirs']) == (2, ['proj_no...proj_theirs'])
E     
E     At index 0 diff: 3 != 2
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_the_claims_naming_the_migrations_own_default_are_left_out_and_every_other_counted
============================== 1 failed in 0.70s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_the_claims_naming_the_migrations_own_default_are_left_out_and_every_other_counted
============================== 1 passed in 0.63s ===============================
```

```
============================== 1 passed in 0.64s ===============================
```

```
============================== 1 passed in 0.61s ===============================
```

## Reasons

M2's projects step claims each deployment project id for default (P1); M1 run again after it counts every claim but those: another workspace's, and one naming no workspace. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
- **Re-recorded** by voc-eval3/1: train 19's frozen sha (c9289346d): the entry moved with 7.418.01's or 7.419.00's edits to its test file; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 24's frozen sha (78db8383a): the entry moved with 7.425.00's or 7.426.00's edits to the files it reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 25's frozen sha (f260f3b6c): the entry moved with the M2 steps' edits to the copy engine and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9): the entry moved with the train's edits to the copy engine, M1's families and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 27's frozen sha (a38210c7d): the entry moved with the train's edits to the copy engine, M1's families and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 28's frozen sha (f8fa1920e) with voc-lead's four landing fixes staged (tree b769940a): the entry moved with the train's edits to the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 29's frozen sha (e1b8b3850): the entry moved with r2a and r2b's edits to the agents' files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 29's frozen sha (e1b8b3850) with voc-lead's landing fix staged (tree 43c81783), taken for voc-eval (the Mac's 16:06 split, voc-eval's t29_part2.json): the entry moved with the train's edits to the files its test reads; the verdict's own Break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 31's frozen sha (698db5706) with voc-lead's landing fixes staged (tree 25b4f4f7): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 36's frozen sha (ec9a1890a, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38's test changes (7.520.00's among them) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 2dbe9b42 at 0cee5f603 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 at 0cee5f603 as 7.408.00, taken for voc-eval3/1 (voc-lead's 20:24 and the 20:27 split, which gave voc-eval2 the moved entries of 7.577.00's test files): a later carry edited this test's file or its chain, which moved its digest.
