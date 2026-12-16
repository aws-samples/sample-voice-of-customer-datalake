---
item: 7.533.00
test: voc-datalake/lambda/shared/test/test_migrate_hold_report.py::test_a_malformed_hold_end_is_refused_unreadable
digest: 5aac660da9500b0bc0032ce9b702959f36d9e8ed873bf603889516b703f6fd9e
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: a6d0f373d
tree: a760b4aa18a9285824a69b6e20a335b9908f3938
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the cut-over, slice M3-5: the hold, the design's step 6 (an operator's script; `run --apply` and `resume --apply` stay refused from the command line until M3-3b's verify and its read-back and M2's counters' rebuild land). The hold is a stopped run: `run --hold` ends after step 5's routes with the freeze and the mark standing, and `resume` takes step 7 in a new run, within `--hold-max`, or M4's rollback takes the way back. A stopped run frees the migration lock, so the erasure and the retention window now read the hold and wait while it stands (TENETS.md D5's row).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_hold_report.py::test_a_malformed_hold_end_is_refused_unreadable
```

## Break

In `voc-datalake/scripts/workspaces/migrate_cutover.py`, `return {'status': m1.REFUSED, 'reason': HOLD_UNREADABLE, **shown}` became `return {'status': m1.REFUSED, 'reason': NOT_HELD, **shown}  # voc-eval3 break`. In my scratch tree at train 39's freeze (b00a9ee68) with voc-lead's landing fix staged (tree 529f652d), overlaid and checked byte for byte; restored and checked after.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -998,7 +998,7 @@
         return {'status': m1.REFUSED, 'reason': NOT_HELD, **shown}
     end = migration_freeze.aware_time(until)
     if end is None:   # a naive or malformed end, never compared (round 1's S-3)
-        return {'status': m1.REFUSED, 'reason': HOLD_UNREADABLE, **shown}
+        return {'status': m1.REFUSED, 'reason': NOT_HELD, **shown}  # voc-eval3 break
     if now() > end:
         return {'status': m1.REFUSED, 'reason': HOLD_PAST_MAX, HOLD_UNTIL: until, **shown}
     return {**shown, HOLD_UNTIL: until}
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_hold_report.py F            [100%]
voc-datalake/lambda/shared/test/test_migrate_hold_report.py:71: in test_a_malformed_hold_end_is_refused_unreadable
E   AssertionError: assert 'not_held' == 'hold_unreadable'
E     
E     - hold_unreadable
E     + not_held
FAILED voc-datalake/lambda/shared/test/test_migrate_hold_report.py::test_a_malformed_hold_end_is_refused_unreadable
========================= 1 failed, 1 warning in 0.44s =========================
```

## Green

After `migrate_cutover.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_hold_report.py .            [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_hold_report.py .            [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_hold_report.py .            [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

## Reasons

`test_a_malformed_hold_end_is_refused_unreadable`: as its name says. Real path: M3's hold and resume (scripts/workspaces/migrate_cutover.py, migrate_opening.py), the freeze row's hold reader (shared/migration_freeze.py) and voc-retention's take (jobs/retention/migration_hold.py) over moto's tables, or over the test's recording stores where it says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by me on its commit (voc-mp-e's 401f94716, voc-lead.md 04:0x), its breaks run again here on the freeze.
- **Re-recorded** by voc-eval/248 on voc-lead's train 41 (at e95dcaafd) as 7.533.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 41 (at e95dcaafd) as 7.533.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.533.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.533.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 48 (at 6e6183324) as 7.533.00: train 48 (7.558.00, 7.561.00 or voc-lead's landing fix) edited this test's file or a module it imports, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now: a scratch tree equal to 6e6183324 with voc-lead's landing fixes copied in (the `tree` above is voc-mp-work's staged tree; the unstaged voice-overflow fix touches CDK files only). The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 51 (at 724b6aa1f) as 7.533.00: 7.567.00 (9b39c653f, 724b6aa1f) edited this test's file or a test module it imports (test_migrate_hold_report.py), which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 51 (at 724b6aa1f) as 7.533.00, on voc-lead's 23:10 ask: its record's judged `deployment_freeze.py` (read from voc-mp-work when it was accepted) matched no commit's content, so it is judged again and accepted while voc-mp-work's file is 724b6aa1f's. The Break is the earlier verdict's own, applied in a scratch tree equal to 724b6aa1f with voc-lead's landing fix copied in (the `tree` above is voc-mp-work's staged tree), every file under test checked equal to voc-mp-work's. The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at a6d0f373d, tree a760b4aa): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
