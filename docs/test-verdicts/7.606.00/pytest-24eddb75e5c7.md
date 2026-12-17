---
item: 7.606.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py::test_run_apply_hold_needs_no_acknowledgement_of_the_erasure_panels_gap
digest: 480ecc6d1e79656fe80854ff259d06aa129d3e07e86c5312c3e55a01912675e7
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g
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

The route split's (e4) follow-up (TENETS D5): once the deployment has moved into default, Administration's "Delete all data from a source" still sent the erasure as the deployment's, which the server…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py::test_run_apply_hold_needs_no_acknowledgement_of_the_erasure_panels_gap
```



## Break

Run --apply --hold refuses again for the erasure panels' gap, before M1's dry run (the removed acknowledgement asked for again).

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -1466,4 +1466,6 @@
         return run_apply_without_hold_refused(m1.utc_now)
     if options.step in (RUN, RESUME) and options.apply and not region:
         return m2.Reporter(options.step, True, m1.utc_now)(m1.REFUSED, reason=REGION_UNKNOWN)
+    if options.step == RUN and options.apply:  # voc-eval break
+        return m2.Reporter(options.step, True, m1.utc_now)(m1.REFUSED, reason='erasure_panels_gap', gap='D5')
     return None
```

## Red

```
____ test_run_apply_hold_needs_no_acknowledgement_of_the_erasure_panels_gap ____
<scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py:211: in test_run_apply_hold_needs_no_acknowledgement_of_the_erasure_panels_gap
    assert (report.get('status'), report.get('reason'), report.get('gap')) == ('refused', 'dry_run_refused', None), report
E   AssertionError: {'status': 'refused', 'step': 'run', 'applied': True, 'checked_at': '2026-12-17T12:00:01.342297+00:00', ...}
E   assert ('refused', '...ls_gap', 'D5') == ('refused', '...efused', None)
E     
E     At index 1 diff: 'erasure_panels_gap' != 'dry_run_refused'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py::test_run_apply_hold_needs_no_acknowledgement_of_the_erasure_panels_gap
============================== 1 failed in 1.75s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py::test_run_apply_hold_needs_no_acknowledgement_of_the_erasure_panels_gap
============================== 1 passed in 1.83s ===============================
```

```
============================== 1 passed in 1.85s ===============================
```

```
============================== 1 passed in 1.82s ===============================
```

## Reasons

- **Tests the item.** Run apply hold needs no acknowledgement of the erasure panels gap.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (run --apply --hold refuses again for the erasure panels' gap, before M1's dry run (the removed acknowledgement asked for again)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry at 83655e7cd (7.606.00, (e4) with its review follow-up). The break is the product break this test was pre-judged on in (e4)'s commit 1 or 2 (GO), placed in today's file.
- **Judged again** by voc-eval2/1 on tree a3f42673 at 4eb4d7caf18563639092f51a545aad77e6f5cd79 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 22:48 split of 7.610.00's records.
