---
item: 7.383.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py::test_a_fault_part_way_through_plugins_reports_what_was_already_written
digest: 3966d9805b946de186a5f8d7d03a0b161b916f7f29d746436d8ce4b9adcb097d
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-k/author
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2, the plugins and design-tools steps held at their edges (the review notes of 7.366.00 and 7.367.00): neither writes into a default that was opened or deleted after its opening checks, an AWS fa…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py::test_a_fault_part_way_through_plugins_reports_what_was_already_written
```

## Break

In `scripts/workspaces/migrate_copy.py`, `return stop(m1.ERROR, error_code=m1.s0.error_code(error))` made `return stop(m1.ERROR, error_code=type(error).__module__ and 'unknown')`. In my scratch tree at train 13's frozen sha (93eddc019, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -720,7 +720,7 @@
     except NotFoundError:  # default stopped being the migration's migrating workspace
         return stop(m1.REFUSED, reason=DEFAULT_NOT_MIGRATING)
     except (ClientError, BotoCoreError) as error:
-        return stop(m1.ERROR, error_code=m1.s0.error_code(error))
+        return stop(m1.ERROR, error_code=type(error).__module__ and 'unknown')
     return None
 
 
```

## Red

```
____ test_a_fault_part_way_through_plugins_reports_what_was_already_written ____
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py:197: in test_a_fault_part_way_through_plugins_reports_what_was_already_written
    assert (report['status'], report['error_code'], report['plugins']['copied'], report['plugins']['enabled']) == (
E   AssertionError: assert ('error', 'unknown', 1, 0) == ('error', 'Th...eption', 1, 0)
E     
E     At index 1 diff: 'unknown' != 'ThrottlingException'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py::test_a_fault_part_way_through_plugins_reports_what_was_already_written
============================== 1 failed in 0.57s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_step_guards.py::test_a_fault_part_way_through_plugins_reports_what_was_already_written
============================== 1 passed in 0.75s ===============================
```

```
============================== 1 passed in 0.49s ===============================
```

```
============================== 1 passed in 0.69s ===============================
```

## Reasons

What it asserts: The settings were copied, then the first enable faulted: the report says so, by count and the fault's code. Through the step's own code with its stores stubbed at their edge (an operator script), its expected reports and writes the test's own literals. Red on this break, at its own assertion: In `scripts/workspaces/migrate_copy.py`, `return stop(m1.ERROR, error_code=m1.s0.error_code(error))` made `return stop(m1.ERROR, error_code=type(error).__module__ and 'unknown')`. (Full evaluation, kind feature: each registered case red on a break of its own; voc-eval3's pre-judge in voc-lead.md, run again here.)
- **Re-recorded** by voc-eval3/1: Re-recorded at train 14's frozen 98abe1c11 (voc-mp-d's M2g1 fix moved the shared migration test helpers, so this test's digest moved): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.383.00, for its own evaluator (voc-eval3), at our second split of its moved entries: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.383.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.383.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.383.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
