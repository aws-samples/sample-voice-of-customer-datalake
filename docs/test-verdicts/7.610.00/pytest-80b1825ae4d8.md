---
item: 7.610.00
test: voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_the_rollbacks_run_record_keeps_the_ttl_warning
digest: 563faa10aace1ea2f83370a859b477a51fe30425a9526fa010a98affd407c148
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: d07d4817f
tree: ce091766a6d89fbce1887c5d370395e3648e6927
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
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_rollback.py F               [100%]
voc-datalake/lambda/shared/test/test_migrate_rollback.py:858: in test_the_rollbacks_run_record_keeps_the_ttl_warning
E   AssertionError: assert (None, 'DISABLED', False) == ('projects_tt...ABLED', False)
E     
E     At index 0 diff: None != 'projects_ttl_on'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_the_rollbacks_run_record_keeps_the_ttl_warning
========================= 1 failed, 1 warning in 0.46s =========================
```

## Green

After `migrate_cutover.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_rollback.py .               [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_rollback.py .               [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_rollback.py .               [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

## Reasons

- **Tests the item.** The rollbacks run record keeps the ttl warning.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (rUN_FIELDS no longer keeps ttl_warning), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of voc-mp-d's rework at d07d4817f (7.610.00). The break is one I pre-judged a0fcf17b9 on (GO), placed in today's file.
