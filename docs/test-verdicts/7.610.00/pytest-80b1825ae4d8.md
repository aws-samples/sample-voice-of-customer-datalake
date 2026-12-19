---
item: 7.610.00
test: voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_the_rollbacks_run_record_keeps_the_ttl_warning
digest: f57ffe0426d5605a88d9cefa1f028b55560ad030492299f4653497f07f370588
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3 on b- and the owner's follow-ups: M3's applied run no longer refuses under its own freeze, and a failed retention run names its error; M1 refuses while voc-projects' TTL is off, without ever closi…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_the_rollbacks_run_record_keeps_the_ttl_warning
```



## Break

RUN_FIELDS no longer keeps ttl_warning.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -223,7 +223,7 @@
                      'verify_step',
                      'marked_at', 'freeze_kept', 'opening_reason', 'opening_stopped_at', 'opening_freeze_state',
                      'opening_step_reason', 'opening_step_part', 'opening_held', HOLD_UNTIL, 'opening_begun',
-                     'hold_alarm_left', 'freeze_check_left', 'ttl_warning', 'ttl_status')
+                     'hold_alarm_left', 'freeze_check_left', 'ttl_status')  # voc-eval break
 
 
 @dataclass(frozen=True)
```

## Red

```
_____________ test_the_rollbacks_run_record_keeps_the_ttl_warning ______________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py:861: in test_the_rollbacks_run_record_keeps_the_ttl_warning
    assert (row.get('ttl_warning'), row.get('ttl_status'), 'ttl_detail' in row) == ('projects_ttl_on', 'DISABLED',
E   AssertionError: assert (None, 'DISABLED', False) == ('projects_tt...ABLED', False)
E     
E     At index 0 diff: None != 'projects_ttl_on'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_the_rollbacks_run_record_keeps_the_ttl_warning
============================== 1 failed in 1.90s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_the_rollbacks_run_record_keeps_the_ttl_warning
============================== 1 passed in 1.71s ===============================
```

```
============================== 1 passed in 1.71s ===============================
```

```
============================== 1 passed in 1.73s ===============================
```

## Reasons

- **Tests the item.** The rollbacks run record keeps the ttl warning.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (rUN_FIELDS no longer keeps ttl_warning), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of voc-mp-d's rework at d07d4817f (7.610.00). The break is one I pre-judged a0fcf17b9 on (GO), placed in today's file.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
