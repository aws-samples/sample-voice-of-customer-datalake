---
item: 7.429.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_board.py::test_a_row_form_the_board_does_not_have_refuses_the_step_before_any_write[True-OTHER-unknown_board_row]
digest: f9ee56fe66866e9f10791c5b63674dda7d71ed671915c3009c3a021c4d36997b
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
sha: 688a5a0a4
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

3h-M2's copy of the deployment's prioritization board into default: its rows, ballots, scoring setup and legacy scores.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_board.py::test_a_row_form_the_board_does_not_have_refuses_the_step_before_any_write[True-OTHER-unknown_board_row]'
```

## Break

In `voc-datalake/scripts/workspaces/migration_board.py`, `raise Refused(UNKNOWN_BOARD_ROW)` became `return item  # voc-eval3 break`. In my scratch tree at train 25's frozen sha (f260f3b6c, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_board.py b/voc-datalake/scripts/workspaces/migration_board.py
--- a/voc-datalake/scripts/workspaces/migration_board.py
+++ b/voc-datalake/scripts/workspaces/migration_board.py
@@ -82,7 +82,7 @@
                 or parsed[1] in REVIEWER_KINDS):
             raise Refused(MALFORMED_BALLOT)
         return item
-    raise Refused(UNKNOWN_BOARD_ROW)
+    return item  # voc-eval3 break
 
 
 def projects_held(claim_of: Callable[[str], str | None], ws: str,
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_board.py F             [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_board.py:130: in test_a_row_form_the_board_does_not_have_refuses_the_step_before_any_write
E   AssertionError: {'status': 'ready', 'step': 'board', 'applied': True, 'checked_at': '2026-12-11T12:00:00.867613+00:00', ...}
E   assert ('ready', None, None) == ('refused', '...row', 'board')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_board.py::test_a_row_form_the_board_does_not_have_refuses_the_step_before_any_write[True-OTHER-unknown_board_row]
========================= 1 failed, 1 warning in 0.97s =========================
```

## Green

After `migration_board.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_board.py .             [100%]
========================= 1 passed, 1 warning in 0.96s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_board.py .             [100%]
========================= 1 passed, 1 warning in 0.90s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_board.py .             [100%]
========================= 1 passed, 1 warning in 0.89s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

`test_a_row_form_the_board_does_not_have_refuses_the_step_before_any_write`: as its name says. This case: `True-OTHER-unknown_board_row`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's own commits (voc-eval3's 20:47 and 21:52 lines in voc-lead.md, 12-07) and run again here.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9): the entry moved with the train's edits to the copy engine, M1's families and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.429.00, for its own evaluator, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
