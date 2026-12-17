---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_rollback_apply_with_no_region_is_refused_before_any_read
digest: 563faa10aace1ea2f83370a859b477a51fe30425a9526fa010a98affd407c148
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: 0d356a131
tree: cef37354e41af05cd238c97505969e12e18e2d15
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_rollback_apply_with_no_region_is_refused_before_any_read
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

Rollback --apply with no region (None) is no longer refused before any read, so main reads the stacks (never() raises, caught by run_and_report as an error report). In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_rollback.py b/voc-datalake/scripts/workspaces/migrate_rollback.py
--- a/voc-datalake/scripts/workspaces/migrate_rollback.py
+++ b/voc-datalake/scripts/workspaces/migrate_rollback.py
@@ -515,7 +515,7 @@
     context: dict[str, Any] = {'region': options.region, 'stacks': m1.deployment_stacks(options.prefix)}
 
     def run(aws: Any) -> dict[str, Any]:
-        if options.apply and not aws.region_name:   # by name, before any read (the cut-over's rule)
+        if options.apply and aws.region_name == '':  # voc-eval2 break
             return m2.Reporter(ROLLBACK, True, m1.utc_now)(m1.REFUSED, reason=cutover.REGION_UNKNOWN)
         deployment = m1.read_deployment(aws, options.prefix)
         steps = rollback_steps_for(aws, deployment, max_pages=options.max_pages)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_rollback.py F               [100%]
voc-datalake/lambda/shared/test/test_migrate_rollback.py:729: in test_rollback_apply_with_no_region_is_refused_before_any_read
E   AssertionError: {'status': 'error', 'checked_at': '2026-12-17T12:00:00.380266+00:00', 'region': None, 'stacks': ['VocCoreStack', 'VocIngestionStack', 'VocProcessingStack', 'VocApiStack'], ...}
E   assert ('error', None) == ('refused', 'region_unknown')
E     
E     At index 0 diff: 'error' != 'refused'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_rollback.py::test_rollback_apply_with_no_region_is_refused_before_any_read
========================= 1 failed, 1 warning in 0.49s =========================
```

## Green

After `migrate_rollback.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_rollback.py .               [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_rollback.py .               [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_rollback.py .               [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (rollback --apply with no region (None) is no longer refused before any read, so main reads the stacks (never() raises, caught by run_and_report as an error report).).
- **real_path**: it drives the product's own code (migrate_rollback.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert (report.get('status'), report.get('reason')) == ('refused', 'region_unknown'), report  (in the test function)
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.610.00's carry (at 46489e50f, tree 2f0adac5), for its own evaluator, voc-eval2: train 7.610.00's carry edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.610.00's carry (at 0d356a131, tree cef37354): train 7.610.00's carry edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
