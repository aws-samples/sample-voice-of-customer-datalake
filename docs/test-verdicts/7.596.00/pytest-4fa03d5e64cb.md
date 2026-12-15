---
item: 7.596.00
test: voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py::test_before_the_freeze_the_intake_queue_is_counted_as_before
digest: ed55a65e263d16168cca9272fa31ebeda5c1b07fdf09785a2ec8333d0ea8107b
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 364ebb01c
tree: 9b19d861a2d440684f1edb91f1787a4d626e3904
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the owner's follow-up 2 (12-14, "Yes, all four"): M1, run again by M3 under its freeze, no longer counts the queue of an email intake that holds its own mail, so that mail no longer makes run…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py::test_before_the_freeze_the_intake_queue_is_counted_as_before
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `scripts` and `CHANGELOG.md` were made equal to train 63's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3659d1933.

## Break

shown_queue masks the account as '<acct>' instead of '<account>'.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_default.py b/voc-datalake/scripts/workspaces/migrate_default.py
--- a/voc-datalake/scripts/workspaces/migrate_default.py
+++ b/voc-datalake/scripts/workspaces/migrate_default.py
@@ -747,7 +747,7 @@
 
 def shown_queue(name: str) -> str:
     """A queue's name as the report shows it: its account id replaced (the report never holds an account)."""
-    return re.sub(r'-\d{12}-', '-<account>-', name)
+    return re.sub(r'-\d{12}-', '-<acct>-', name)  # voc-eval break
 
 
 def is_queue(name: str, base: str, prefix: str = '') -> bool:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py F    [100%]
voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py:96: in test_before_the_freeze_the_intake_queue_is_counted_as_before
E   AssertionError: assert 'voc-email-intake-<account>' in 'messages waiting (one sample; any scope: M1 cannot tell whose; approximate): voc-email-intake-<acct>-eu-west-1: 3 (work in flight)'
FAILED voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py::test_before_the_freeze_the_intake_queue_is_counted_as_before
========================= 1 failed, 1 warning in 0.60s =========================
```

## Green

After `migrate_default.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py .    [100%]
========================= 1 passed, 1 warning in 0.56s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py .    [100%]
========================= 1 passed, 1 warning in 0.56s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py .    [100%]
========================= 1 passed, 1 warning in 0.55s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Before the freeze the intake queue is counted as before.
- **Real path.** Drives M1's real script (scripts/workspaces/migrate_default.py, loaded as the operator runs it) and this checkout's package.json.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (shown_queue masks the account as '<acct>' instead of '<account>'), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 63 as 7.596.00 (at 3659d1933, tree 0201ea9e), the first record of this test. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 63 (at 364ebb01c, tree 9b19d861): train 63 edited this test's file, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
