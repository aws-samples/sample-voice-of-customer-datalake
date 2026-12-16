---
item: 7.606.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py::test_run_apply_hold_needs_no_acknowledgement_of_the_erasure_panels_gap
digest: 2909e3fa4e745366d6140291493ac11af823127fd8d31e92c2403fc54490a758
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g
sha: 83655e7cd
tree: 177d05f2612069a3c25e6179e7b70aaeb76dba69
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
@@ -1405,6 +1405,8 @@
         return run_apply_without_hold_refused(m1.utc_now)
     if options.step in (RUN, RESUME) and options.apply and not region:
         return m2.Reporter(options.step, True, m1.utc_now)(m1.REFUSED, reason=REGION_UNKNOWN)
+    if options.step == RUN and options.apply:  # voc-eval break
+        return m2.Reporter(options.step, True, m1.utc_now)(m1.REFUSED, reason='erasure_panels_gap', gap='D5')
     return None
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py F          [100%]
voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py:210: in test_run_apply_hold_needs_no_acknowledgement_of_the_erasure_panels_gap
E   AssertionError: {'status': 'refused', 'step': 'run', 'applied': True, 'checked_at': '2026-12-16T12:00:00.341177+00:00', ...}
E   assert ('refused', '...ls_gap', 'D5') == ('refused', '...efused', None)
E     
E     At index 1 diff: 'erasure_panels_gap' != 'dry_run_refused'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py::test_run_apply_hold_needs_no_acknowledgement_of_the_erasure_panels_gap
========================= 1 failed, 1 warning in 0.44s =========================
```

## Green

After `migrate_cutover.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py .          [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py .          [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py .          [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

## Reasons

- **Tests the item.** Run apply hold needs no acknowledgement of the erasure panels gap.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (run --apply --hold refuses again for the erasure panels' gap, before M1's dry run (the removed acknowledgement asked for again)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry at 83655e7cd (7.606.00, (e4) with its review follow-up). The break is the product break this test was pre-judged on in (e4)'s commit 1 or 2 (GO), placed in today's file.
