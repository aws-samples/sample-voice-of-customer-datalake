---
item: 7.596.00
test: voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py::test_an_intake_that_does_not_hold_its_mail_is_counted_under_the_freeze_too[older]
digest: 305b85d496002343dd1736552ab7e6529a9e14f90854c8bd1ea8ba545b585781
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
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

3h-M3, the owner's follow-up 2 (12-14, "Yes, all four"): M1, run again by M3 under its freeze, no longer counts the queue of an email intake that holds its own mail, so that mail no longer makes run…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py::test_an_intake_that_does_not_hold_its_mail_is_counted_under_the_freeze_too[older]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `scripts` and `CHANGELOG.md` were made equal to train 63's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3659d1933.

## Break

an intake older than 7.595.0 is taken as one that holds its mail

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_default.py b/voc-datalake/scripts/workspaces/migrate_default.py
--- a/voc-datalake/scripts/workspaces/migrate_default.py
+++ b/voc-datalake/scripts/workspaces/migrate_default.py
@@ -774,7 +774,7 @@
     (``INTAKE_HOLDS_ITS_MAIL`` or later): no intake, two, or a version that cannot be read is not."""
     versions = [value for name, value in deployed.items() if is_queue(name, EMAIL_INTAKE_BASE, prefix)]
     release = _release(versions[0]) if len(versions) == 1 else None
-    return release is not None and release >= INTAKE_HOLDS_ITS_MAIL
+    return release is not None and release >= (7, 0, 0)  # voc-eval break
 
 
 def held_intake(read: Callable[[], Mapping[str, int | None]], prefix: str, held: dict[str, int | None]
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py F    [100%]
voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py:102: in test_an_intake_that_does_not_hold_its_mail_is_counted_under_the_freeze_too
E   assert True is False
FAILED voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py::test_an_intake_that_does_not_hold_its_mail_is_counted_under_the_freeze_too[older]
========================= 1 failed, 1 warning in 0.72s =========================
```

## Green

After `migrate_default.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py .    [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py .    [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py .    [100%]
========================= 1 passed, 1 warning in 0.67s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** An intake that does not hold its mail is counted under the freeze too.
- **Real path.** Drives M1's real script (scripts/workspaces/migrate_default.py, loaded as the operator runs it) and this checkout's package.json.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (an intake older than 7.595.0 is taken as one that holds its mail), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 63 as 7.596.00 (at 3659d1933, tree 0201ea9e), the first record of this test. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 63 (at 364ebb01c, tree 9b19d861): train 63 edited this test's file, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
