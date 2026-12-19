---
item: 7.476.00
test: voc-datalake/lambda/shared/test/test_migrate_mark_writer.py::test_a_cancellation_for_another_cause_is_named_and_wrote_nothing
digest: 74230a377f0def05073218733d2492b36467ff7ccbbd0b8c61859c852344bc1b
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: e25cf6149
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

3h-M3, the cut-over, M3-4 part 2: the mark's writer (docs/multi-workspace.md, "The cut-over mark", step 4).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_mark_writer.py::test_a_cancellation_for_another_cause_is_named_and_wrote_nothing
```

## Break

(Refitted to the code as it is now, the same rule: a cancellation for another cause answered as written.) In `voc-datalake/scripts/workspaces/migrate_mark.py`, `return MARK_CANCELLED   # cancelled for another cause (contention, throttling): nothing was written` became `return None   # voc-eval3 break; cancelled for another cause (contention, throttling): nothing was written`. In my scratch tree at train 31's frozen sha (698db5706) with the landing fixes staged (tree 25b4f4f7, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_mark.py b/voc-datalake/scripts/workspaces/migrate_mark.py
--- a/voc-datalake/scripts/workspaces/migrate_mark.py
+++ b/voc-datalake/scripts/workspaces/migrate_mark.py
@@ -160,7 +160,7 @@
         if refusal is not None:
             return refusal
         if error.response.get('Error', {}).get('Code') == TRANSACTION_CANCELED:
-            return cancelled
+            return None  # voc-eval3 break
         raise
     return None
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_mark_writer.py F            [100%]
voc-datalake/lambda/shared/test/test_migrate_mark_writer.py:99: in test_a_cancellation_for_another_cause_is_named_and_wrote_nothing
E   AssertionError: assert None == 'mark_cancelled'
E    +  where None = <function write_mark at 0xe4892d135d20>(<function test_a_cancellation_for_another_cause_is_named_and_wrote_nothing.<locals>.conflicted at 0xe4892caf17a0>, [], 'migration-m3-run777')
E    +    where <function write_mark at 0xe4892d135d20> = <module 'migrate_mark' from 'voc-datalake/scripts/workspaces/migrate_mark.py'>.write_mark
FAILED voc-datalake/lambda/shared/test/test_migrate_mark_writer.py::test_a_cancellation_for_another_cause_is_named_and_wrote_nothing
========================= 1 failed, 1 warning in 0.47s =========================
```

## Green

After `migrate_mark.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_mark_writer.py .            [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_mark_writer.py .            [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_mark_writer.py .            [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

## Reasons

`test_a_cancellation_for_another_cause_is_named_and_wrote_nothing`: as its name says. Real path: the mark's one transaction (scripts/workspaces/migrate_mark.py ``mark_items``, ``write_mark``) on moto's voc-workspaces and voc-aggregates; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); the test unchanged, its Break refitted by hand to the same rule on the code as it is now, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval3: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
