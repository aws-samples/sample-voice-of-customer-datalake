---
item: 7.596.00
test: voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py::test_the_intake_dlq_is_counted_under_the_freeze_whatever_its_intake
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py::test_the_intake_dlq_is_counted_under_the_freeze_whatever_its_intake
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `scripts` and `CHANGELOG.md` were made equal to train 63's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3659d1933.

## Break

the intake's DLQ is held with its queue under the freeze

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_default.py b/voc-datalake/scripts/workspaces/migrate_default.py
--- a/voc-datalake/scripts/workspaces/migrate_default.py
+++ b/voc-datalake/scripts/workspaces/migrate_default.py
@@ -821,7 +821,7 @@
         held.clear()
         kept: dict[str, int | None] = {}
         for name, count in read().items():
-            if count is not None and is_queue(name, EMAIL_INTAKE_BASE, prefix):
+            if count is not None and EMAIL_INTAKE_BASE in name:  # voc-eval break
                 held[name] = count
             else:
                 kept[name] = count
```

## Red

```
_____ test_the_intake_dlq_is_counted_under_the_freeze_whatever_its_intake ______
<scratch>/voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py:127: in test_the_intake_dlq_is_counted_under_the_freeze_whatever_its_intake
    assert passed is False
E   assert True is False
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py::test_the_intake_dlq_is_counted_under_the_freeze_whatever_its_intake
============================== 1 failed in 2.10s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py::test_the_intake_dlq_is_counted_under_the_freeze_whatever_its_intake
============================== 1 passed in 2.06s ===============================
```

```
============================== 1 passed in 2.02s ===============================
```

```
============================== 1 passed in 2.00s ===============================
```

## Reasons

- **Tests the item.** The intake dlq is counted under the freeze whatever its intake.
- **Real path.** Drives M1's real script (scripts/workspaces/migrate_default.py, loaded as the operator runs it) and this checkout's package.json.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the intake's DLQ is held with its queue under the freeze), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 63 as 7.596.00 (at 3659d1933, tree 0201ea9e), the first record of this test. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a3f42673 at 4eb4d7caf18563639092f51a545aad77e6f5cd79 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 22:48 split of 7.610.00's records.
