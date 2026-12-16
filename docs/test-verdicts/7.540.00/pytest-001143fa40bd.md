---
item: 7.540.00
test: voc-datalake/lambda/shared/test/test_migrate_hold_alarm_runs.py::test_the_dry_run_says_the_hold_it_would_take
digest: dc6121a258fc7ade49fc130581f69deca5c37e8fd5a73a7e818e06b1d29566a7
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: a6d0f373d
tree: a760b4aa18a9285824a69b6e20a335b9908f3938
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_hold_alarm_runs.py::test_the_dry_run_says_the_hold_it_would_take
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 41's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e95dcaafd.

## Break

The held dry run says the default hold length instead of the one the command line asked for.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -1378,7 +1378,7 @@
 def held_dry_run(answer: Mapping[str, Any], *, hold: bool, hold_max_seconds: int) -> dict[str, Any]:
     """``run``'s dry run, saying the hold it would take with ``--hold`` (7.540.00): ``hold`` and
     ``hold_max_seconds`` beside the run's own answer."""
-    return {**answer, 'hold': True, 'hold_max_seconds': hold_max_seconds} if hold else dict(answer)
+    return {**answer, 'hold': True, 'hold_max_seconds': HOLD_MAX_DEFAULT_SECONDS} if hold else dict(answer)  # voc-eval break
 
 
 def parse_args(argv: list[str] | None) -> argparse.Namespace:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_hold_alarm_runs.py F        [100%]
voc-datalake/lambda/shared/test/test_migrate_hold_alarm_runs.py:129: in test_the_dry_run_says_the_hold_it_would_take
E   AssertionError: assert {'status': 'r...econds': 3600} == {'status': 'r...econds': 1800}
E     
E     Omitting 3 identical items, use -vv to show
E     Differing items:
E     {'hold_max_seconds': 3600} != {'hold_max_seconds': 1800}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_hold_alarm_runs.py::test_the_dry_run_says_the_hold_it_would_take
========================= 1 failed, 1 warning in 0.42s =========================
```

## Green

After `migrate_cutover.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_hold_alarm_runs.py .        [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_hold_alarm_runs.py .        [100%]
========================= 1 passed, 1 warning in 0.38s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_hold_alarm_runs.py .        [100%]
========================= 1 passed, 1 warning in 0.38s =========================
```

## Reasons

- **Tests the item.** The dry run says the hold it would take.
- **Real path.** The real hold code (lambda/shared/migration_freeze.py, lambda/jobs/retention/migration_hold.py and scripts/workspaces/migrate_cutover.py) against moto's tables or its own store fakes, as the test says; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the held dry run says the default hold length instead of the one the command line asked for), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 41 as 7.540.00 (at e95dcaafd, tree 4034907d), the first record of this test. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.540.00, taken for voc-eval (voc-lead's 02:00 split of the audit's picks (seed 3103afb7)): a later carry edited this test's file or its chain, which moved its digest.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.540.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 48 (at 6e6183324) as 7.540.00: train 48 (7.558.00, 7.561.00 or voc-lead's landing fix) edited this test's file or a module it imports, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now: a scratch tree equal to 6e6183324 with voc-lead's landing fixes copied in (the `tree` above is voc-mp-work's staged tree; the unstaged voice-overflow fix touches CDK files only). The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 51 (at 724b6aa1f) as 7.540.00: 7.567.00 (9b39c653f, 724b6aa1f) edited this test's file or a test module it imports (test_migrate_hold_alarm_runs.py), which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change, with only the context that places it once in today's file (the lines around it moved); the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at a6d0f373d, tree a760b4aa): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
