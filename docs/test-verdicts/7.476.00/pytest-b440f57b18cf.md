---
item: 7.476.00
test: voc-datalake/lambda/shared/test/test_migrate_mark_writer.py::test_a_cancellation_for_another_cause_is_named_and_wrote_nothing
digest: 82c888550a8fa2ab7125f2a1953f0ff819d2b91d0b4f3d1365cc240d9dced787
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/m3
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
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

3h-M3, the cut-over, M3-4 part 2: the mark's writer (docs/multi-workspace.md, "The cut-over mark", step 4).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_mark_writer.py::test_a_cancellation_for_another_cause_is_named_and_wrote_nothing
```

## Break

(Refitted to the code as it is now, the same rule: a cancellation for another cause answered as written.) In `voc-datalake/scripts/workspaces/migrate_mark.py`, `return MARK_CANCELLED   # cancelled for another cause (contention, throttling): nothing was written` became `return None   # voc-eval3 break; cancelled for another cause (contention, throttling): nothing was written`. In my scratch tree at train 31's frozen sha (698db5706) with the landing fixes staged (tree 25b4f4f7, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_mark.py b/voc-datalake/scripts/workspaces/migrate_mark.py
index 925009bcb..9721a1f79 100644
--- a/voc-datalake/scripts/workspaces/migrate_mark.py
+++ b/voc-datalake/scripts/workspaces/migrate_mark.py
@@ -160,7 +160,7 @@ def send(transact: Callable[..., Any], items: list[dict[str, Any]], token: str,
         if refusal is not None:
             return refusal
         if error.response.get('Error', {}).get('Code') == TRANSACTION_CANCELED:
-            return cancelled
+            return None  # voc-eval3 break
         raise
     return None
 
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_______ test_a_cancellation_for_another_cause_is_named_and_wrote_nothing _______
voc-datalake/lambda/shared/test/test_migrate_mark_writer.py:99: in test_a_cancellation_for_another_cause_is_named_and_wrote_nothing
    assert writer.write_mark(conflicted, [], HOLDER) == 'mark_cancelled'
E   AssertionError: assert None == 'mark_cancelled'
E    +  where None = <function write_mark at 0xe45e2fd82350>(<function test_a_cancellation_for_another_cause_is_named_and_wrote_nothing.<locals>.conflicted at 0xe45e2f6559b0>, [], 'migration-m3-run777')
E    +    where <function write_mark at 0xe45e2fd82350> = <module 'migrate_mark' from '<scratch>/voc-datalake/scripts/workspaces/migrate_mark.py'>.write_mark
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_mark_writer.py::test_a_cancellation_for_another_cause_is_named_and_wrote_nothing
============================== 1 failed in 0.43s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_mark_writer.py .            [100%]

============================== 1 passed in 0.39s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_mark_writer.py .            [100%]

============================== 1 passed in 0.39s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_mark_writer.py .            [100%]

============================== 1 passed in 0.39s ===============================
```

## Reasons

`test_a_cancellation_for_another_cause_is_named_and_wrote_nothing`: as its name says. Real path: the mark's one transaction (scripts/workspaces/migrate_mark.py ``mark_items``, ``write_mark``) on moto's voc-workspaces and voc-aggregates; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); the test unchanged, its Break refitted by hand to the same rule on the code as it is now, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
