---
item: 7.540.00
test: voc-datalake/lambda/shared/test/test_migration_freeze_hold.py::test_the_holds_end_is_its_hold_until_capped_at_its_start_plus_four_hours
digest: 257192ea27e9b04839d0ac729c1b68550d8582e37f8a112f3ded21d6cdf18f95
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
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

3h-M3, the hold's follow-ups (the review of 7.533.00 and 7.534.00 at their carry), and one line for M3-2's route split.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_freeze_hold.py::test_the_holds_end_is_its_hold_until_capped_at_its_start_plus_four_hours
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 41's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e95dcaafd.

## Break

the hold's end takes the later of its recorded end and its start plus four hours, so a short hold reads as four hours

```diff
diff --git a/voc-datalake/lambda/shared/migration_freeze.py b/voc-datalake/lambda/shared/migration_freeze.py
--- a/voc-datalake/lambda/shared/migration_freeze.py
+++ b/voc-datalake/lambda/shared/migration_freeze.py
@@ -98,7 +98,7 @@
     until, held_at = aware_time(row.get(HOLD_UNTIL)), aware_time(row.get(HELD_AT))
     if until is None or held_at is None:
         return None
-    return min(until, held_at + timedelta(seconds=HOLD_CAP_SECONDS))
+    return max(until, held_at + timedelta(seconds=HOLD_CAP_SECONDS))  # voc-eval break
 
 
 def hold_row(workspaces: Any) -> dict[str, Any] | None:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_freeze_hold.py F          [100%]
voc-datalake/lambda/shared/test/test_migration_freeze_hold.py:57: in test_the_holds_end_is_its_hold_until_capped_at_its_start_plus_four_hours
E   AssertionError: assert datetime.datetime(2026, 12, 7, 23, 0, tzinfo=datetime.timezone.utc) == datetime.datetime(2026, 12, 7, 20, 0, tzinfo=datetime.timezone.utc)
E    +  where datetime.datetime(2026, 12, 7, 23, 0, tzinfo=datetime.timezone.utc) = <function hold_end at 0xfde1af7c4b40>({'held_at': '2026-12-07T19:00:00+00:00', 'hold_until': '2026-12-07T20:00:00+00:00'})
E    +  and   datetime.datetime(2026, 12, 7, 20, 0, tzinfo=datetime.timezone.utc) = datetime(2026, 12, 7, 20, tzinfo=datetime.timezone.utc)
FAILED voc-datalake/lambda/shared/test/test_migration_freeze_hold.py::test_the_holds_end_is_its_hold_until_capped_at_its_start_plus_four_hours
========================= 1 failed, 1 warning in 0.37s =========================
```

## Green

After `migration_freeze.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_freeze_hold.py .          [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_freeze_hold.py .          [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_freeze_hold.py .          [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The holds end is its hold until capped at its start plus four hours.
- **Real path.** The real hold code (lambda/shared/migration_freeze.py, lambda/jobs/retention/migration_hold.py and scripts/workspaces/migrate_cutover.py) against moto's tables or its own store fakes, as the test says; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the hold's end takes the later of its recorded end and its start plus four hours, so a short hold reads as four hours), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 41 as 7.540.00 (at e95dcaafd, tree 4034907d), the first record of this test. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.540.00, taken for voc-eval (voc-lead's 02:00 split of the audit's picks (seed 3103afb7)): a later carry edited this test's file or its chain, which moved its digest.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.540.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
