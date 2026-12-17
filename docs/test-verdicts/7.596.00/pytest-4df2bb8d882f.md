---
item: 7.596.00
test: voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py::test_an_intake_that_does_not_hold_its_mail_is_counted_under_the_freeze_too[older]
digest: 4b79496b0c531b458fc69d064cdff6521e19217be719167b58bfafa299c5b515
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 4eb4d7caf18563639092f51a545aad77e6f5cd79
tree: a3f426734f65a15a44601bb0b34ac19cccb45081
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
@@ -807,7 +807,7 @@
     (``INTAKE_HOLDS_ITS_MAIL`` or later): no intake, two, or a version that cannot be read is not."""
     versions = [value for name, value in deployed.items() if is_queue(name, EMAIL_INTAKE_BASE, prefix)]
     release = _release(versions[0]) if len(versions) == 1 else None
-    return release is not None and release >= INTAKE_HOLDS_ITS_MAIL
+    return release is not None and release >= (7, 0, 0)  # voc-eval break
 
 
 def held_intake(read: Callable[[], Mapping[str, int | None]], prefix: str, held: dict[str, int | None]
```

## Red

```
_ test_an_intake_that_does_not_hold_its_mail_is_counted_under_the_freeze_too[older] _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py:96: in test_an_intake_that_does_not_hold_its_mail_is_counted_under_the_freeze_too
    assert passed is False
E   assert True is False
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py::test_an_intake_that_does_not_hold_its_mail_is_counted_under_the_freeze_too[older]
============================== 1 failed in 2.10s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py::test_an_intake_that_does_not_hold_its_mail_is_counted_under_the_freeze_too[older]
============================== 1 passed in 2.06s ===============================
```

```
============================== 1 passed in 2.07s ===============================
```

```
============================== 1 passed in 2.03s ===============================
```

## Reasons

- **Tests the item.** An intake that does not hold its mail is counted under the freeze too.
- **Real path.** Drives M1's real script (scripts/workspaces/migrate_default.py, loaded as the operator runs it) and this checkout's package.json.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (an intake older than 7.595.0 is taken as one that holds its mail), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 63 as 7.596.00 (at 3659d1933, tree 0201ea9e), the first record of this test. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a3f42673 at 4eb4d7caf18563639092f51a545aad77e6f5cd79 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 22:48 split of 7.610.00's records.
