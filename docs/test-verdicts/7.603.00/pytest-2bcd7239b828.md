---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_a_verify_that_stops_names_its_part_in_the_report_and_the_record
digest: 0069ccfd66ee03b2493721c5e87995e0a94ca5e0ee5a8f475e09263d2505fe3a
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_a_verify_that_stops_names_its_part_in_the_report_and_the_record
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

A verify that stops no longer names its part in the run's report (so neither in the record). In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -696,9 +696,7 @@
         verified = verify(held, holder, str(shown['workspace_id']))  # step 3: READY with the summary, else a stop
         if verified.get('status') != m1.READY:
             status, reason = _stopped(verified, VERIFY_REFUSED)
-            return report(status, reason=reason, verify_reason=_why(verified), delta_steps=list(runs),
-                          **({'verify_step': step} if (step := _code(verified.get('verify_step'))) else {}),
-                          **shown)
+            return report(status, reason=reason, verify_reason=_why(verified), delta_steps=list(runs), **shown)  # voc-eval2 break
         marked = mark_held(store, report, holder, {**shown, 'delta_steps': list(runs)},
                            verified.get('summary') or {}, now, marking=marking)
         if marked.get('outcome') != MARK_WRITTEN or opening is None:   # opening is never None here (refused at
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py F           [100%]
voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py:223: in test_a_verify_that_stops_names_its_part_in_the_report_and_the_record
E   AssertionError: assert ('lock_lost', None, None) == ('lock_lost',...s', 'members')
E     
E     At index 1 diff: None != 'members'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_a_verify_that_stops_names_its_part_in_the_report_and_the_record
========================= 1 failed, 1 warning in 0.46s =========================
```

## Green

After `migrate_cutover.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py .           [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py .           [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py .           [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (a verify that stops no longer names its part in the run's report (so neither in the record).).
- **real_path**: it drives the product's own code (migrate_cutover.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert (report.get('verify_reason'), report.get('verify_step'), row.get('verify_step')) == ('lock_lost', 'members', 'members')
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.610.00's carry (at 46489e50f, tree 2f0adac5), for its own evaluator, voc-eval2: train 7.610.00's carry edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
