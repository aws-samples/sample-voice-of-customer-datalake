---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py::test_resume_apply_reaches_its_own_checks
digest: 480ecc6d1e79656fe80854ff259d06aa129d3e07e86c5312c3e55a01912675e7
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: 46489e50f
tree: 2f0adac58e26357d6b5ea53988a193ba3ce8f14c
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3's code (train 62, the owner's yes of 12-14 20:25; voc-lead's 20:26): the pieces run --apply --hold and resume --apply need before their refusal is lifted.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py::test_resume_apply_reaches_its_own_checks
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The command line's before-any-read refusal of an apply without --hold is widened to resume --apply, so resume --apply is refused again (run_apply_needs_hold) and never reaches its own not_marked check. In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -1462,7 +1462,7 @@
         return freeze_apply_refused(m1.utc_now)
     if options.step == RUN and options.hold and not hold_max_valid(options.hold_max):
         return m2.Reporter(options.step, options.apply, m1.utc_now)(m1.REFUSED, reason=HOLD_MAX_TOO_LONG)
-    if options.step == RUN and options.apply and not options.hold:
+    if options.step in (RUN, RESUME) and options.apply and not options.hold:  # voc-eval2 break
         return run_apply_without_hold_refused(m1.utc_now)
     if options.step in (RUN, RESUME) and options.apply and not region:
         return m2.Reporter(options.step, True, m1.utc_now)(m1.REFUSED, reason=REGION_UNKNOWN)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py F          [100%]
voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py:190: in test_resume_apply_reaches_its_own_checks
E   AssertionError: assert ('refused', '..._hold', 'run') == ('refused', '...ed', 'resume')
E     
E     At index 1 diff: 'run_apply_needs_hold' != 'not_marked'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py::test_resume_apply_reaches_its_own_checks
========================= 1 failed, 1 warning in 0.47s =========================
```

## Green

After `migrate_cutover.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py .          [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py .          [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py .          [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the command line's before-any-read refusal of an apply without --hold is widened to resume --apply, so resume --apply is refused again (run_apply_needs_hold) and never reaches its own not_marked check.).
- **real_path**: it drives the product's own code (migrate_cutover.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert (report.get('status'), report.get('reason'), report.get('step')) == ('refused', 'not_marked', 'resume')  (in the test function)
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a3204a8a at f2bcc5d58 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.610.00's carry (at 46489e50f, tree 2f0adac5), for its own evaluator, voc-eval2: train 7.610.00's carry edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
