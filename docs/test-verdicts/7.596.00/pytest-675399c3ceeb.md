---
item: 7.596.00
test: voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py::test_the_intake_dlq_is_counted_under_the_freeze_whatever_its_intake
digest: 3c0b827f1952e3fc6ae074ef5d8c3ee2f4c511678ddca390ebb5da411721be84
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 3659d1933
tree: 0201ea9e46c1cc3c243802e1cf5e74e928fb92a2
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
@@ -782,7 +782,7 @@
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
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py F    [100%]
voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py:105: in test_the_intake_dlq_is_counted_under_the_freeze_whatever_its_intake
E   assert True is False
FAILED voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py::test_the_intake_dlq_is_counted_under_the_freeze_whatever_its_intake
========================= 1 failed, 1 warning in 0.65s =========================
```

## Green

After `migrate_default.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py .    [100%]
========================= 1 passed, 1 warning in 0.63s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py .    [100%]
========================= 1 passed, 1 warning in 0.62s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py .    [100%]
========================= 1 passed, 1 warning in 0.64s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The intake dlq is counted under the freeze whatever its intake.
- **Real path.** Drives M1's real script (scripts/workspaces/migrate_default.py, loaded as the operator runs it) and this checkout's package.json.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the intake's DLQ is held with its queue under the freeze), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 63 as 7.596.00 (at 3659d1933, tree 0201ea9e), the first record of this test. The Break, Red and Green above are this run's.
