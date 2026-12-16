---
item: 7.596.00
test: voc-datalake/lambda/email_intake/test/test_m1_trusts_this_intake.py::test_the_release_m1_trusts_is_the_one_that_brought_the_intakes_freeze_hold
digest: c835bd4a910639b15cc229c16f53ece766db25832b794f06eeb68c7155088231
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/email_intake/test/test_m1_trusts_this_intake.py::test_the_release_m1_trusts_is_the_one_that_brought_the_intakes_freeze_hold
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `scripts` and `CHANGELOG.md` were made equal to train 63's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3659d1933.

## Break

M1 trusts a release one after the one that brought the intake's freeze hold

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_default.py b/voc-datalake/scripts/workspaces/migrate_default.py
--- a/voc-datalake/scripts/workspaces/migrate_default.py
+++ b/voc-datalake/scripts/workspaces/migrate_default.py
@@ -760,7 +760,7 @@
 EMAIL_INTAKE_BASE: Final = 'voc-email-intake'
 #: The first release whose email intake decides no email while M3's freeze row stands (7.595.00,
 #: lambda/email_intake/intake.py ``deployment_context``): its waiting mail sits in its queue, in flight.
-INTAKE_HOLDS_ITS_MAIL: Final = (7, 595, 0)
+INTAKE_HOLDS_ITS_MAIL: Final = (7, 596, 0)  # voc-eval break
 
 
 def _release(value: str | None) -> tuple[int, ...] | None:
```

## Red

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_m1_trusts_this_intake.py F    [100%]
voc-datalake/lambda/email_intake/test/test_m1_trusts_this_intake.py:42: in test_the_release_m1_trusts_is_the_one_that_brought_the_intakes_freeze_hold
E   assert (7, 595) == (7, 596)
E     
E     At index 1 diff: 595 != 596
E     Use -v to get more diff
FAILED voc-datalake/lambda/email_intake/test/test_m1_trusts_this_intake.py::test_the_release_m1_trusts_is_the_one_that_brought_the_intakes_freeze_hold
========================= 1 failed, 1 warning in 0.22s =========================
```

## Green

After `migrate_default.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_m1_trusts_this_intake.py .    [100%]
========================= 1 passed, 1 warning in 0.19s =========================
```

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_m1_trusts_this_intake.py .    [100%]
========================= 1 passed, 1 warning in 0.19s =========================
```

```
collected 1 item
voc-datalake/lambda/email_intake/test/test_m1_trusts_this_intake.py .    [100%]
========================= 1 passed, 1 warning in 0.19s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The release m1 trusts is the one that brought the intakes freeze hold.
- **Real path.** Drives M1's real script (scripts/workspaces/migrate_default.py, loaded as the operator runs it) and this checkout's package.json.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (m1 trusts a release one after the one that brought the intake's freeze hold), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 63 as 7.596.00 (at 3659d1933, tree 0201ea9e), the first record of this test. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 63 (at a58e37060, tree 7f82ff69): train 63 edited this test's file, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
